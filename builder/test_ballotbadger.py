"""BallotBadger source page, served as is over a local port, so its own CSP applies. Synthetic data."""
import base64
import functools
import hashlib
import json
import re
import shutil
import tempfile
import threading
import unittest
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

SOURCE = Path(__file__).resolve().parents[1] / "sources/apps/APPS-APPS-BallotBadger-v0.1.0.html"
STORE = "omn.apps.ballotbadger.v1"
METHODS = ("fptp", "tworound", "irv", "borda", "condorcet", "approval")


def election(names, groups):
    """groups: (voters, ranking as letters A.., approved count)"""
    return {"app": "ballotbadger", "schema": 1, "options": list(names),
            "groups": [{"count": c, "rank": [ord(x) - 65 for x in r], "approve": a} for c, r, a in groups]}


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class BallotBadger(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        shutil.copy(SOURCE, Path(temp.name) / "index.html")
        server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=temp.name))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.server_close)
        cls.addClassCleanup(server.shutdown)
        cls.url = "http://127.0.0.1:%d/" % server.server_address[1]
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        cls.browser = pw.chromium.launch()
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        ctx = self.browser.new_context(viewport={"width": 360, "height": 800}, accept_downloads=True)
        self.addCleanup(ctx.close)
        self.ctx = ctx
        self.errors = []
        self.page = page = ctx.new_page()
        page.set_default_timeout(4000)
        page.on("console", lambda m: m.type == "error" and self.errors.append(m.text))
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.on("request", lambda r: r.url.startswith((self.url, "data:", "blob:"))
                or self.errors.append("request " + r.url))
        page.on("dialog", lambda d: d.accept())
        page.goto(self.url)

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def click(self, name):
        self.page.get_by_role("button", name=name, exact=True).click()

    def saved(self):
        raw = self.page.evaluate("k => localStorage.getItem(k)", STORE)
        return None if raw is None else json.loads(raw)

    def put(self, data):
        raw = data if isinstance(data, str) else json.dumps(data)
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, raw])
        self.page.reload()

    def unread(self):
        return self.page.evaluate("k => localStorage.getItem(k + '.unread')", STORE)

    def msg(self):
        return self.page.locator("#msg").inner_text()

    def win(self, method):
        return self.page.locator("[data-method=%s] .win" % method).inner_text()

    def wins(self):
        return tuple(self.win(m) for m in METHODS)

    def steps(self, method):
        return self.page.locator("[data-method=%s] .how" % method).inner_text()

    def names(self):
        return self.page.eval_on_selector_all("#options input", "els => els.map(e => e.value)")

    def focused(self):
        return self.page.evaluate(
            "document.activeElement.getAttribute('aria-label') || document.activeElement.id")

    def test_home_link_and_policy(self):
        text = SOURCE.read_text("utf8")
        self.assertEqual(text.count('href="../"'), 1)
        self.assertIn("default-src 'none'", text)
        self.assertNotIn("innerHTML", text.split("<script>")[1])
        for tag in ("script", "style"):
            body = re.search("<%s>(.*?)</%s>" % (tag, tag), text, re.S).group(1)
            digest = base64.b64encode(hashlib.sha256(body.encode()).digest()).decode()
            self.assertIn("%s-src 'sha256-%s'" % (tag, digest), text)
        self.assertEqual(self.page.title(), "BallotBadger")

    def test_an_out_of_range_number_is_clamped_and_said(self):
        for field, typed, want, key in (("#count-0", "1500", "1000", "count"), ("#approve-0", "10", "5", "approve")):
            with self.subTest(field):
                self.page.locator(field).press_sequentially("", delay=0)
                self.page.locator(field).select_text()
                self.page.locator(field).press_sequentially(typed)
                self.page.locator(field).press("Tab")
                self.assertEqual(self.page.input_value(field), want)
                self.assertEqual(self.saved()["groups"][0][key], int(want))
                self.assertIn(want, self.msg())

    def test_example_methods_disagree(self):
        # 55 voters. First choices 18 12 10 9 6. Borda: Apples 72, Bagels 101, Crackers 107, Dates 136, Eclairs 134. Eclairs beats every other.
        self.assertEqual(self.wins(), ("Winner: Apples", "Winner: Bagels", "Winner: Crackers",
                                       "Winner: Dates", "Winner: Eclairs", "Winner: Dates"))
        for part in ("Apples 72", "Bagels 101", "Crackers 107", "Dates 136", "Eclairs 134"):
            self.assertIn(part, self.steps("borda"))
        self.assertIn("Apples 18, Bagels 37", self.steps("tworound"))
        self.assertIn("Apples 18, Bagels 16, Crackers 21", self.steps("irv"))
        self.assertIn("Eclairs 28, Dates 27", self.steps("condorcet"))
        self.assertIn("Dates 27", self.steps("approval"))
        self.assertIsNone(self.saved(), "looking at the example saves nothing")

    def test_cycle_is_told_as_ties_and_no_condorcet_winner(self):
        self.put(election("XYZ", [(1, "ABC", 1), (1, "BCA", 1), (1, "CAB", 1)]))
        tie = "Tie: X, Y, Z"
        self.assertEqual(self.wins(), (tie, tie, tie, tie, "No Condorcet winner", tie))

    def test_ties_on_the_way_are_followed_not_broken(self):
        # 4 ABC, 3 BCA, 3 CBA: second place and last place are tied between Y and Z.
        self.put(election("XYZ", [(4, "ABC", 1), (3, "BCA", 1), (3, "CBA", 2)]))
        self.assertEqual(self.wins(), ("Winner: X", "Tie: Y, Z", "Tie: Y, Z", "Winner: Y", "Winner: Y", "Winner: Y"))
        self.assertIn("tie", self.steps("tworound").lower())
        self.assertIn("tie", self.steps("irv").lower())

    def test_tie_that_does_not_change_the_winner(self):
        # 8 AB.., 3 BA.., 3 CA..: X has 8 of 14, a majority in round one.
        self.put(election("XYZ", [(8, "ABC", 3), (3, "BAC", 0), (3, "CAB", 0)]))
        self.assertEqual(self.wins()[:3], ("Winner: X",) * 3)
        self.assertEqual(self.win("approval"), "Tie: X, Y, Z")
        # 4 XYZW, 2 YXZW, 2 ZXYW, 1 WXYZ: Y and Z tie for second; X beats either.
        self.put(election("XYZW", [(4, "ABCD", 1), (2, "BACD", 1), (2, "CABD", 1), (1, "DABC", 1)]))
        self.assertEqual(self.win("tworound"), "Winner: X")
        self.assertEqual(self.win("irv"), "Winner: X")

    def test_two_way_dead_heat_and_nobody_approving(self):
        self.put(election("XY", [(2, "AB", 0), (2, "BA", 0)]))
        tie = "Tie: X, Y"
        self.assertEqual(self.wins(), (tie, tie, tie, tie, "No Condorcet winner", "Nobody approved any option"))

    def test_no_voters(self):
        self.put(election("XY", []))
        self.assertEqual(self.wins(), ("Add a group of voters",) * 6)

    def test_editing_saves_and_keeps_focus(self):
        self.put(election("XY", [(2, "AB", 1)]))
        self.page.fill("#options input >> nth=0", "<b>Tea</b>")
        self.assertEqual(self.win("fptp"), "Winner: <b>Tea</b>")
        self.click("Add option")
        self.assertEqual(self.focused(), "Option 3")
        self.page.keyboard.type("Cake")
        self.click("Add group")
        self.page.get_by_label("Voters in group 2").fill("5")
        self.page.get_by_role("button", name="Move Cake up in group 2").click()
        self.assertEqual(self.focused(), "Move Cake up in group 2")
        self.page.keyboard.press("Enter")
        self.assertEqual(self.focused(), "Move Cake down in group 2")
        self.page.get_by_label("Approves top choices, group 2").fill("2")
        self.assertEqual(self.win("fptp"), "Winner: Cake")
        want = election(["<b>Tea</b>", "Y", "Cake"], [(2, "ABC", 1), (5, "CAB", 2)])
        self.assertEqual(self.saved(), want)
        self.page.reload()
        self.assertEqual(self.names(), ["<b>Tea</b>", "Y", "Cake"])
        self.click("Remove option 1")
        self.assertEqual(self.saved(), election(["Y", "Cake"], [(2, "AB", 1), (5, "BA", 2)]))
        self.assertNotEqual(self.focused(), "")
        self.click("Remove group 1")
        self.assertEqual(len(self.saved()["groups"]), 1)
        self.assertNotEqual(self.focused(), "")

    def test_loaded_data_is_clamped(self):
        self.put({"app": "ballotbadger", "schema": 1, "options": ["a" * 90],
                  "groups": [{"count": 1e9, "rank": [7, 0, 0], "approve": 99}, {"count": -3}, None]})
        self.assertEqual(self.names(), ["a" * 40, "Option 2"])
        self.assertEqual(self.page.get_by_label("Voters in group 1").input_value(), "1000")
        self.assertEqual(self.page.get_by_label("Approves top choices, group 1").input_value(), "2")
        self.assertEqual(self.page.get_by_label("Voters in group 2").input_value(), "1")
        self.assertEqual(self.page.locator("#groups > li").count(), 2)
        self.assertIsNone(self.unread())

    def test_unreadable_data_keeps_the_first_copy(self):
        self.put("{not json")
        self.assertIn("could not be read", self.msg())
        self.assertEqual(self.unread(), "{not json")
        self.put("{not json")
        self.click("Add option")
        self.assertEqual(len(self.saved()["options"]), 6)
        self.put("[other]")
        self.click("Add option")
        self.assertIn("Could not save", self.msg())
        self.assertEqual(self.unread(), "{not json")
        self.assertEqual(self.page.evaluate("k => localStorage.getItem(k)", STORE), "[other]")
        self.click("Delete all")
        self.assertIsNone(self.unread())
        self.click("Add option")
        self.assertEqual(len(self.saved()["options"]), 6)

    def test_refused_save_warns_and_screen_matches(self):
        self.page.evaluate("() => { Storage.prototype.setItem = () => { throw new Error('full'); }; }")
        self.click("Add option")
        self.assertIn("Could not save", self.msg())
        self.assertEqual(len(self.names()), 6)
        self.assertIn("Option 6 0", self.steps("fptp"))

    def test_changes_from_another_tab_are_not_overwritten(self):
        theirs = election(["P", "Q"], [(1, "AB", 1)])
        # written behind this page's back, so no storage event reaches it
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, json.dumps(theirs)])
        self.click("Add option")
        self.assertIn("another tab", self.msg())
        self.assertEqual(self.saved(), theirs)
        self.assertEqual(self.names(), ["P", "Q"])
        other = self.ctx.new_page()
        other.goto(self.url)
        other.fill("#options input >> nth=0", "Renamed")
        self.page.wait_for_function("() => document.querySelector('#options input').value === 'Renamed'")

    def test_estimates(self):
        self.click("Estimates")
        self.click("Check my ranges")
        self.assertIn("at least one", self.page.locator("#score").inner_text())

        def give(key, low, high):
            self.page.fill("#low-" + key, low)
            self.page.fill("#high-" + key, high)

        give("week", "10000", "10100")     # 10080: inside
        give("day", "86400", "86400")      # edge counts
        give("sum", "1", "100")            # 5050: outside
        give("year", "9000", "8000")       # low above high: not counted
        self.click("Check my ranges")
        score = self.page.locator("#score").inner_text()
        self.assertIn("2 of 3", score)
        self.assertIn("67%", score)
        self.assertIn("5050", self.page.locator("#res-sum").inner_text())
        self.assertIn("above", self.page.locator("#res-year").inner_text())

    def test_nation_numbat_shows_bundled_figures_with_year_and_credit(self):
        self.click("Countries")
        table = self.page.locator("#facts")
        first = self.page.get_by_label("Country", exact=True)
        self.assertEqual(first.input_value(), "Canada")
        self.assertGreater(first.locator("option").count(), 200)
        text = table.inner_text().replace("\n", " ")
        for part in ("41,651,653 (2025)", "82.1 (2024)", "US$55,728 (2025)", "94.4% (2024)", "82.9% (2025)"):
            self.assertIn(part, text)
        self.page.get_by_label("Compare with").select_option("Kenya")
        text = table.inner_text().replace("\n", " ")
        self.assertIn("57,532,493 (2025)", text)
        self.assertIn("41,651,653 (2025)", text)
        first.select_option("American Samoa")   # its internet figure is from 1990, too old to show
        self.assertIn("No recent figure", table.inner_text())
        self.assertNotIn("(1990)", table.inner_text())
        provinces = self.page.locator("#provinces").inner_text()
        for part in ("41,859,936", "Ontario", "16,283,081", "Nunavut", "43,233"):
            self.assertIn(part, provinces)
        credit = self.page.locator("#tab-facts").inner_text()
        for part in ("World Bank", "CC BY 4.0", "data.worldbank.org", "Statistics Canada", "17-10-0009-01",
                     "1 October 2026"):
            self.assertIn(part, credit)
        self.assertIsNone(self.saved(), "reading figures saves nothing")

    def test_backup_restore(self):
        self.click("Add option")
        with self.page.expect_download() as download:
            self.page.locator("#export").click()
        copy = json.loads(Path(download.value.path()).read_text("utf8"))
        self.assertEqual(copy, self.saved())
        self.click("Delete all")
        self.assertEqual(len(self.names()), 5)

        def restore(raw):
            self.page.locator("#restore").set_input_files(
                {"name": "synthetic.json", "mimeType": "application/json", "buffer": raw.encode()})

        restore(json.dumps(copy))
        self.page.wait_for_function("() => document.querySelectorAll('#options input').length === 6")
        self.assertEqual(self.saved(), copy)
        restore("not json")
        self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('not restored')")
        self.assertEqual(self.saved(), copy)

    def test_fits_narrow_screen_in_light_and_dark(self):
        for dark in (False, True):
            if dark:
                self.page.locator("#look").click()
            self.page.fill("#options input >> nth=0", "W" * 40)
            for name in ("Voting", "Estimates", "Countries"):
                self.click(name)
                self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 360, name)
                small = self.page.evaluate("""() => [...document.querySelectorAll('button,select,input,summary,a.ib')]
                    .filter(e => e.type !== 'file' && e.offsetParent)
                    .filter(e => e.getBoundingClientRect().height < 43.5 || e.getBoundingClientRect().width < 43.5)
                    .map(e => e.outerHTML.slice(0, 80))""")
                self.assertEqual(small, [], name)
                unnamed = self.page.evaluate("""() => [...document.querySelectorAll('input,select')]
                    .filter(e => !e.labels.length && !e.getAttribute('aria-label')).map(e => e.outerHTML)""")
                self.assertEqual(unnamed, [], name)
            self.click("Voting")


    def test_hansardhedgehog_explains_law_making_and_the_record(self):
        self.page.set_viewport_size({"width": 390, "height": 800})
        self.click("Laws")
        shown = self.page.locator("#tab-law").inner_text()
        self.assertIn("HansardHedgehog", shown)
        for part in ("First reading", "Committee", "Second chamber", "Hansard", "Congressional Record",
                     "official record"):
            self.assertIn(part.lower(), shown.lower(), part)
        self.assertGreaterEqual(self.page.locator("#tab-law ol li").count(), 7)
        self.assertNotRegex(shown, r"(?i)conservative|liberal|labour|republican|democrat|party")
        self.assertFalse(self.page.locator("#tab-vote").is_visible())
        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390)
        self.assertEqual(self.page.evaluate("""() => [...document.querySelectorAll('button,a,input,select,summary')]
            .filter(e => e.offsetParent && !e.classList.contains('skip') && !e.closest('p'))
            .filter(e => e.getBoundingClientRect().height < 43.5 || e.getBoundingClientRect().width < 43.5)
            .map(e => e.outerHTML.slice(0, 80))"""), [])

    def test_mayor_muddle_runs_eight_years(self):
        self.click("Mayor")
        for _ in range(8):
            self.page.locator("#mayorChoices button").first.click()
        self.assertIn("Term over", self.page.locator("#mayorText").inner_text())
        self.assertEqual(self.page.locator("#mayorChoices button").count(), 0)
        self.click("New term")
        self.assertIn("Year 1", self.page.locator("#mayorState").inner_text())
        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 360)

    def test_boundary_bandit_changes_the_winner_with_the_same_votes(self):
        self.click("Districts")
        self.assertIn("Circles 10", self.page.locator("#mapResult").inner_text())
        self.click("Show rows")
        rows = self.page.locator("#mapResult").inner_text()
        self.assertIn("Circles win 2 districts, Triangles win 3", rows)
        self.click("Show a squeeze")
        squeeze = self.page.locator("#mapResult").inner_text()
        self.assertIn("Circles win 3 districts, Triangles win 2", squeeze)
        self.assertNotIn("not joined", squeeze)
        self.click("District 1")
        self.page.locator("#grid button").nth(24).click()
        self.assertIn("needs exactly 5", self.page.locator("#mapResult").inner_text())
        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 360)

    def test_vote_vulture_links_to_recorded_votes(self):
        self.click("Laws")
        link = self.page.locator("#tab-law a[href='https://openparliament.ca/votes/']")
        self.assertEqual(link.count(), 1)
        self.assertIn("not a government site", self.page.locator("#tab-law").inner_text().lower())


if __name__ == "__main__":
    unittest.main()
