"""DiceDigest source page with its shared markers expanded as the build does, served over a local port. Synthetic data."""
import base64
import functools
import hashlib
import json
import re
import sys
import tempfile
import threading
import unittest
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

OM = Path(__file__).resolve().parent
sys.path.insert(0, str(OM))
from vendor_inline import inline_vendor  # noqa: E402

SOURCE = next((OM.parent / "sources/apps").glob("APPS-GUID-DiceDigest-v*.html"))
PUZZLES = "omn.games.slysolve-puzzle-parlour.v1"
PADS = "dicedigest.scorepad.v1"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class DiceDigest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.html = inline_vendor(SOURCE.read_bytes().replace(b"\r\n", b"\n"), str(SOURCE))
        (Path(temp.name) / "index.html").write_bytes(cls.html)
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
        self.errors = []
        self.accept = True
        self.asked = []
        self.page = self.phone()

    def phone(self):
        """A separate browser context: its own storage, like another person's phone."""
        ctx = self.browser.new_context(viewport={"width": 390, "height": 800}, accept_downloads=True)
        self.addCleanup(ctx.close)
        page = ctx.new_page()
        page.set_default_timeout(5000)
        page.on("console", lambda m: m.type == "error" and self.errors.append(m.text))
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.on("request", lambda r: r.url.startswith((self.url, "data:", "blob:")) or self.errors.append("request " + r.url))
        page.on("dialog", lambda d: (self.asked.append(d.message), d.accept() if self.accept else d.dismiss()))
        return page

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def click(self, name, page=None):
        (page or self.page).get_by_role("button", name=name, exact=True).click()

    def stored(self, key, page=None):
        return json.loads((page or self.page).evaluate("k => localStorage.getItem(k)", key) or "null")

    def fits(self, page, inside):
        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 390)
        small = page.evaluate("""s => [...document.querySelectorAll(s + ' button,' + s + ' input,' + s + ' textarea,' + s + ' summary')]
            .filter(e => e.type !== 'file' && e.getClientRects().length && e.checkVisibility())
            .filter(e => e.getBoundingClientRect().height < 43.5).map(e => e.outerHTML.slice(0, 80))""", inside)
        self.assertEqual(small, [])

    def test_source_script_pins_match_its_scripts(self):
        pins = re.search(rb"script-src([^;]*);", self.html).group(1)
        for body in re.findall(rb"<script>(.*?)</script[^>]*>", self.html, re.S | re.I):
            self.assertIn(base64.b64encode(hashlib.sha256(body).digest()), pins, body[:60])

    # ----- Tally Telegram: a score pad moves between phones as a copied code -----
    def pad(self, page, game="azul"):
        page.goto(self.url + "#game/" + game + "/score")
        page.wait_for_selector(".pad")
        page.locator(".tally summary").click()
        return page

    def test_tally_telegram_carries_a_pad_to_another_phone(self):
        mine = self.pad(self.page)
        mine.get_by_label("Name of player 1").fill("Ana")
        mine.get_by_label("Round 1, Ana").fill("12")
        self.click("Show score code", mine)
        code = mine.locator("#tallyOut").input_value()
        self.assertTrue(code.startswith("TALLY1:"), code)
        theirs = self.pad(self.phone())
        theirs.locator("#tallyIn").fill(code)
        self.click("Load these scores", theirs)
        self.assertEqual(theirs.get_by_label("Round 1, Ana").input_value(), "12")
        self.assertEqual(self.stored(PADS, theirs), self.stored(PADS))
        # replacing typed scores is asked about, and No keeps them
        theirs.get_by_label("Round 1, Ana").fill("99")
        self.accept = False
        theirs.locator("#tallyIn").fill(code)
        self.click("Load these scores", theirs)
        self.assertEqual(theirs.get_by_label("Round 1, Ana").input_value(), "99")
        self.assertEqual(len(self.asked), 1)
        self.fits(theirs, ".pad")

    def test_tally_telegram_refuses_bad_and_other_game_codes(self):
        page = self.pad(self.page)
        page.get_by_label("Round 1, Player 1").fill("7")
        before = self.stored(PADS)
        (gid,) = before.keys()
        ok = {"g": gid, "names": ["A"], "rows": [{"label": "R", "v": [1]}]}
        bad = ["hello", "TALLY1:", "TALLY1:{", "TALLY1:null", "TALLY1:[]",
               "TALLY1:" + json.dumps(dict(ok, names=[])), "TALLY1:" + json.dumps(dict(ok, names=[1])),
               "TALLY1:" + json.dumps(dict(ok, rows=[])), "TALLY1:" + json.dumps(dict(ok, names=["A"] * 11)),
               "TALLY1:" + json.dumps(dict(ok, rows=[{"label": "R", "v": ["<b>"]}])),
               "TALLY1:" + json.dumps(dict(ok, names=["x" * 30000]))]
        for text in bad:
            page.locator("#tallyIn").fill(text)
            self.click("Load these scores")
            self.assertIn("not a Tally Telegram code", page.locator("#tallyMsg").inner_text(), text[:60])
        page.locator("#tallyIn").fill("TALLY1:" + json.dumps(dict(ok, g=gid + "-other")))
        self.click("Load these scores")
        self.assertIn("another game", page.locator("#tallyMsg").inner_text())
        self.assertEqual((self.stored(PADS), self.asked), (before, []))

    # ----- Puzzle Posse: friends swap Daily results by code and keep a league on each phone -----
    def puzzles(self, page):
        page.goto(self.url + "#puzzles")
        page.wait_for_selector("#board button")
        page.locator("#posse summary").click()
        return page

    def solve_daily(self, page):
        self.click("Daily 5 by 5", page)
        for _ in range(60):
            if "Solved" in page.inner_text("#msg") and "par" in page.inner_text("#msg"):
                return
            self.click("Hint", page)
            page.locator("#board .hint").click()
        self.fail("daily not solved: " + page.inner_text("#msg"))

    def rows(self, page, table):
        return [r.split("\t") for r in page.locator(table + " tbody tr").all_inner_texts()]

    def test_puzzle_posse_swaps_daily_results_between_two_phones(self):
        mine = self.puzzles(self.page)
        mine.get_by_label("Your posse name").fill("Ana")
        self.click("Show my result code", mine)
        self.assertIn("Solve today's Daily", mine.inner_text("#posseMsg"))
        self.solve_daily(mine)
        self.click("Show my result code", mine)
        code = mine.locator("#posseOut").input_value()
        self.assertRegex(code, r"^POSSE1:\d{4}-\d\d-\d\d:lights:5:\d+:Ana$")
        _, day, family, size, moves, _ = code.split(":")
        worse = "POSSE1:%s:%s:%s:%d:Bo <b>x</b>" % (day, family, size, int(moves) + 3)
        for text in (worse, worse):   # pasting twice counts once
            mine.locator("#posseIn").fill(text)
            self.click("Add their result", mine)
        self.assertEqual([r[0] for r in self.rows(mine, "#posseStand")], ["Ana", "Bo <b>x</b>"])
        self.assertEqual([r[1:] for r in self.rows(mine, "#posseStand")], [["1", "1"], ["1", "0"]])
        self.assertEqual([[r[0], r[2], r[3]] for r in self.rows(mine, "#posseDays")],
                         [[day, "Ana", moves], [day, "Bo <b>x</b>", str(int(moves) + 3)]])
        self.assertEqual(len(self.stored(PUZZLES)["posse"]), 2)
        mine.reload()
        mine.wait_for_selector("#board button")
        mine.locator("#posse summary").click()
        self.assertEqual(len(self.rows(mine, "#posseDays")), 2)
        self.assertEqual(mine.get_by_label("Your posse name").input_value(), "Ana")
        self.fits(mine, "#posse")

        # the backup carries the league, and restore checks it
        with mine.expect_download() as got:
            self.click("Back up", mine)
        backup = json.loads(Path(got.value.path()).read_text(encoding="utf-8"))
        self.assertEqual((len(backup["posse"]), backup["posseName"]), (2, "Ana"))
        backup["posse"] += [{"n": "a:b", "d": day, "f": "lights", "s": 5, "m": 1}, {"n": "Cy", "d": day, "f": "nope", "s": 5, "m": 1},
                            {"n": "Cy", "d": "today", "f": "lights", "s": 5, "m": 1}, {"n": "Cy", "d": day, "f": "lights", "s": 5, "m": -1}, None]
        other = self.puzzles(self.phone())
        self.restore(other, backup)
        self.assertEqual(len(self.rows(other, "#posseDays")), 2)
        # a backup from before the league leaves it alone
        del backup["posse"], backup["posseName"]
        self.restore(other, backup)
        self.assertEqual(len(self.rows(other, "#posseDays")), 2)

        # clearing the league is asked about, then removes it and keeps the puzzle records
        self.accept = False
        self.click("Clear league", mine)
        self.assertEqual(len(self.stored(PUZZLES)["posse"]), 2)
        self.accept = True
        self.click("Clear league", mine)
        self.assertEqual((self.stored(PUZZLES)["posse"], len(self.stored(PUZZLES)["solved"])), ([], 1))
        self.assertEqual(self.rows(mine, "#posseDays"), [])

    def restore(self, page, data):
        with page.expect_file_chooser() as chooser:
            self.click("Restore backup", page)
        chooser.value.set_files({"name": "b.json", "mimeType": "application/json", "buffer": json.dumps(data).encode()})
        page.locator("#msg", has_text="Backup restored.").wait_for()
        page.evaluate("() => { document.querySelector('#msg').textContent = ''; }")

    def test_puzzle_posse_refuses_bad_codes(self):
        page = self.puzzles(self.page)
        before = self.stored(PUZZLES)
        for text in ("hello", "POSSE1:2026-01-02:lights:5:4:", "POSSE1:2026-01-02:nope:5:4:Bo", "POSSE1:2026-01-02:lights:99:4:Bo",
                     "POSSE1:2026-13-02:lights:5:4:Bo", "POSSE1:2999-01-02:lights:5:4:Bo", "POSSE1:2026-01-02:lights:5:99999:Bo",
                     "POSSE1:2026-01-02:lights:5:4:" + "x" * 21, "POSSE1:2026-01-02:lights:5:4:a:b", "POSSE1:2026-01-02:__proto__:5:4:Bo"):
            page.locator("#posseIn").fill(text)
            self.click("Add their result")
            self.assertIn("not a Puzzle Posse code", page.inner_text("#posseMsg"), text)
        self.assertEqual(self.stored(PUZZLES), before)


if __name__ == "__main__":
    unittest.main()
