"""DitherDodo, served from a temp folder: ranking, ranges, seating, minutes, backup. Synthetic data."""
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

SOURCE = Path(__file__).resolve().parents[1] / "sources/apps/APPS-APPS-DitherDodo-v0.1.0.html"
STORE = "omn.apps.ditherdodo.v1"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class DitherDodo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        shutil.copy(SOURCE, Path(cls.folder.name) / "index.html")
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=cls.folder.name))
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.url = "http://127.0.0.1:%d/index.html" % cls.server.server_address[1]
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.server.shutdown()
        cls.server.server_close()
        cls.folder.cleanup()

    def setUp(self):
        context = self.browser.new_context(accept_downloads=True, viewport={"width": 390, "height": 800})
        self.addCleanup(context.close)
        self.page = p = context.new_page()
        p.set_default_timeout(5000)
        self.errors = []
        p.on("console", lambda m: m.type in ("error", "warning") and self.errors.append(m.text))
        p.on("pageerror", lambda e: self.errors.append(str(e)))
        p.on("dialog", lambda d: d.accept())
        p.goto(self.url)

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def add(self, field, button, value):
        self.page.fill(field, value)
        self.page.click(button)

    def saved(self):
        return json.loads(self.page.evaluate("k => localStorage.getItem(k)", STORE) or "null")

    def download(self, selector):
        with self.page.expect_download() as got:
            self.page.click(selector)
        return got.value.path().read_text("utf-8")

    def rank(self, order):
        """Answer every question by the true order; return how many were asked."""
        asked = 0
        while self.page.is_visible("#ask"):
            a, b = self.page.inner_text("#pick-a"), self.page.inner_text("#pick-b")
            self.page.click("#pick-a" if order.index(a) < order.index(b) else "#pick-b")
            asked += 1
            self.assertLess(asked, 40)
        return asked

    def options(self, names):
        for name in names:
            self.add("#opt-in", "#opt-add", name)

    def ranking(self):
        return self.page.locator("#rank li").all_inner_texts()

    def test_csp_and_home_link(self):
        text = SOURCE.read_text("utf-8").replace("\r\n", "\n")
        self.assertEqual(text.count('href="../"'), 1)
        for tag, kind in (("script", "script-src"), ("style", "style-src")):
            body = re.search("<%s>(.*?)</%s>" % (tag, tag), text, re.S).group(1)
            digest = base64.b64encode(hashlib.sha256(body.encode()).digest()).decode()
            self.assertIn("%s 'sha256-%s'" % (kind, digest), text)
        self.assertIn("default-src 'none'", text)
        self.assertNotIn("innerHTML =", text)

    def test_ranking_asks_few_pairs_and_undo(self):
        order = ["Alpha", "Bravo", "Charlie", "Delta", "Echo"]
        self.options(["Charlie", "Alpha", "Echo", "Bravo", "Delta"])
        self.page.click("#pick-a")
        self.page.click("#undo")
        self.assertEqual(self.saved()["pairs"]["answers"], [])
        self.assertLessEqual(self.rank(order), 8)
        self.assertEqual(self.ranking(), order)
        self.page.reload()
        self.assertEqual(self.ranking(), order)

    def test_ties_skips_and_removal(self):
        self.options(["One", "Two"])
        self.page.click("#pick-tie")
        self.assertEqual(self.ranking(), ["One = Two"])
        self.page.click("#undo")
        self.page.click("#pick-skip")
        self.assertTrue(self.page.is_hidden("#ask"))
        self.assertIn("unsure", self.page.inner_text("#pair-status"))
        self.page.click("#undo")
        self.page.click("#pick-a")
        self.options(["Six"])
        self.rank(["Two", "One", "Six"])
        self.page.click("[aria-label='Remove One']")
        self.assertTrue(self.page.is_hidden("#ask"), "Two over Six is already implied")
        self.assertEqual(self.ranking(), ["Two", "Six"])

    def ranges(self, rows):
        self.page.click("#tab-ranges")
        for name, low, high in rows:
            self.page.fill("#rg-name", name)
            self.page.fill("#rg-low", low)
            self.add("#rg-high", "#rg-add", high)

    def test_range_maths_with_seed(self):
        self.ranges([("Part", "10", "20"), ("Other", "30", "40")])
        self.page.click("#rg-run")
        first = self.page.inner_text("#rg-out")
        median, low, high = [float(n) for n in re.findall(r"(?<![\d%])\d+(?:\.\d+)?(?![\d%])", first.replace("90%", ""))]
        self.assertAlmostEqual(median, 50, delta=0.3)
        self.assertAlmostEqual(low, 43.16, delta=0.4)
        self.assertAlmostEqual(high, 56.84, delta=0.4)
        self.page.click("#rg-run")
        self.assertEqual(self.page.inner_text("#rg-out"), first)
        self.page.fill("#rg-seed", "7")
        self.page.click("#rg-run")
        self.assertNotEqual(self.page.inner_text("#rg-out"), first)
        self.page.select_option("#rg-op", "multiply")
        self.page.click("#rg-run")
        median = float(re.search(r"Median: (\d+(?:\.\d+)?)", self.page.inner_text("#rg-out")).group(1))
        self.assertAlmostEqual(median, 522, delta=12)

    def test_range_rejects_low_above_high(self):
        self.ranges([("Bad", "5", "1")])
        self.assertIn("Low", self.page.inner_text("#rg-msg"))
        self.assertEqual(self.saved(), None)

    def seats(self, tables, guests, rules):
        p = self.page
        p.click("#tab-seats")
        for name, size in tables:
            p.fill("#tb-name", name)
            self.add("#tb-seats", "#tb-add", size)
        for name in guests:
            self.add("#gs-name", "#gs-add", name)
        for a, kind, b in rules:
            p.select_option("#rl-a", label=a)
            p.select_option("#rl-type", kind)
            p.select_option("#rl-b", label=b)
            p.click("#rl-add")

    def placed(self):
        data = self.saved()["seats"]
        tables = {t["id"]: t["name"] for t in data["tables"]}
        return {g["name"]: tables.get(g["table"]) for g in data["guests"]}

    def test_seating_meets_rules_and_manual_move(self):
        self.seats([("Red", "3"), ("Blue", "2")], ["G1", "G2", "G3", "G4"],
                   [("G1", "together", "G3"), ("G2", "apart", "G4")])
        self.page.click("#arrange")
        at = self.placed()
        self.assertEqual(at["G1"], at["G3"])
        self.assertNotEqual(at["G2"], at["G4"])
        self.assertIn("All rules are met", self.page.inner_text("#report"))
        self.page.click(".guest:text-is('G1')")
        self.page.click("[aria-label='Move to Not seated']")
        self.assertIsNone(self.placed()["G1"])
        self.assertIn("G1", self.page.inner_text("#report"))
        self.page.click(".guest:text-is('G1')")
        self.page.click("[aria-label='Move to %s']" % at["G3"])
        self.assertEqual(self.placed()["G1"], at["G3"])
        self.page.drag_and_drop(".guest:text-is('G1')", "[data-table='Not seated']")
        self.assertIsNone(self.placed()["G1"])

    def test_seating_reports_rules_that_cannot_be_met(self):
        self.seats([("Red", "2"), ("Blue", "2")], ["G1", "G2", "G3"],
                   [("G1", "together", "G2"), ("G2", "together", "G3"), ("G1", "apart", "G2")])
        self.page.click("#arrange")
        report = self.page.inner_text("#report")
        self.assertIn("Not met", report)
        self.assertNotIn("All rules are met", report)
        self.assertNotIn(None, self.placed().values())

    def meeting(self):
        p = self.page
        p.click("#tab-club")
        p.fill("#mt-title", "Garden club")
        p.fill("#mt-date", "2030-01-02")
        p.fill("#mt-present", "8")
        self.add("#mo-text", "#mo-add", "Buy <b>seeds</b>")
        motion = p.locator(".motion").first
        for label, value in (("For", "5"), ("Against", "2"), ("Abstain", "1")):
            motion.get_by_label(label, exact=True).fill(value)
        p.fill("#mt-notes", "Next time: soil.")

    def test_minutes_text(self):
        self.meeting()
        self.assertIn("Carried", self.page.inner_text(".motion"))
        self.assertEqual(self.download("#minutes").replace("\r\n", "\n"),
                         "Minutes: Garden club\nDate: 2030-01-02\nPresent: 8\n\nMotions\n"
                         "1. Buy <b>seeds</b>\n   For 5, against 2, abstain 1. Result: Carried.\n\n"
                         "Notes\nNext time: soil.\n")
        self.page.locator(".motion").get_by_label("Against", exact=True).fill("5")
        self.assertIn("Tied, not carried", self.page.inner_text(".motion"))

    def restore(self, text):
        self.page.set_input_files("#restore", {"name": "copy.json", "mimeType": "application/json",
                                               "buffer": text.encode()})

    def test_backup_restore_delete(self):
        self.options(["Keep", "Also"])
        self.meeting()
        copy = self.download("#export")
        before = self.saved()
        self.page.click("#wipe")
        self.assertIsNone(self.saved())
        self.assertEqual(self.page.input_value("#mt-title"), "")
        for bad in ("nonsense", "{}", '{"app":"ditherdodo","schema":1,"pairs":5}'):
            self.restore(bad)
            self.page.wait_for_selector("#data-msg:has-text('not')")
            self.assertIsNone(self.saved())
        self.restore(copy)
        self.page.wait_for_selector("#data-msg:has-text('Restored')")
        self.assertEqual(self.saved(), before)
        self.assertEqual(self.page.input_value("#mt-title"), "Garden club")

    def test_narrow_width_targets_and_looks(self):
        long = "W" * 60
        self.options([long, long + "x"])
        self.ranges([(long, "1", "1000000000")])
        self.page.click("#rg-run")
        self.seats([(long, "4")], [long, "Bee"], [(long, "apart", "Bee")])
        self.page.click("#arrange")
        self.meeting()
        for _ in range(2):
            for tab in ("pairs", "ranges", "seats", "club"):
                self.page.click("#tab-" + tab)
                self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390, tab)
                small = self.page.evaluate(
                    "[...document.querySelectorAll('button,input,select,textarea')]"
                    ".filter(e => e.offsetParent && e.getBoundingClientRect().height < 44).map(e => e.outerHTML)")
                self.assertEqual(small, [], tab)
                unlabelled = self.page.evaluate(
                    "[...document.querySelectorAll('input,select,textarea')]"
                    ".filter(e => !e.labels.length && !e.getAttribute('aria-label')).map(e => e.id)")
                self.assertEqual(unlabelled, [])
            self.page.click("#look")

    def stored(self, key):
        return self.page.evaluate("k => localStorage.getItem(k)", key)

    def seed(self, text):
        self.page.evaluate("a => localStorage.setItem(a[0], a[1])", [STORE, text])
        self.page.reload()

    def sample(self):
        return {"schema": 1, "pairs": {"options": [], "answers": []}, "ranges": {"items": [], "op": "add", "seed": 1},
                "seats": {"tables": [], "guests": [], "rules": []},
                "club": {"title": "Kept", "date": "", "present": "", "notes": "", "motions": []}}

    def in_view(self, selector):
        return self.page.evaluate("s => { const r = document.querySelector(s).getBoundingClientRect();"
                                  " return r.height > 0 && r.top >= -1 && r.bottom <= innerHeight + 1; }", selector)

    def test_bad_date_blanks_only_the_date(self):
        data = self.sample()
        data["club"]["date"] = "10120-02-12"
        self.seed(json.dumps(data))
        self.page.click("#tab-club")
        self.assertEqual(self.page.input_value("#mt-title"), "Kept")
        self.assertEqual(self.page.input_value("#mt-date"), "")
        self.page.evaluate("const e = document.getElementById('mt-date'); e.type = 'text';"
                           " e.value = '10120-02-12'; e.dispatchEvent(new Event('input'))")
        self.assertEqual(self.saved()["club"]["date"], "")

    def test_unreadable_data_is_kept_and_deleted_by_delete_all(self):
        for raw in ("{broken", '{"schema":1}'):
            self.seed(raw)
            self.assertEqual(self.stored(STORE + ".unread"), raw)
            self.assertIn("could not be read", self.page.inner_text("#data-msg"))
            self.assertTrue(self.in_view("#data-msg"))
        self.options(["New"])
        self.assertEqual(self.stored(STORE + ".unread"), '{"schema":1}')
        self.page.click("#wipe")
        self.assertIsNone(self.stored(STORE + ".unread"))

    def test_load_caps_hold_when_adding(self):
        data = self.sample()
        data["seats"]["guests"] = [{"id": "g%d" % i, "name": "G%d" % i, "table": None} for i in range(70)]
        data["seats"]["rules"] = [{"a": "g%d" % a, "b": "g%d" % b, "type": "apart"}
                                  for a in range(1, 70) for b in range(a + 1, 70)][:2000]
        self.seed(json.dumps(data))
        self.page.click("#tab-seats")
        self.page.select_option("#rl-a", "g0")
        self.page.select_option("#rl-b", "g1")
        self.page.click("#rl-add")
        self.assertIn("most", self.page.inner_text("#seat-msg"))
        self.assertEqual(len(self.saved()["seats"]["rules"]), 2000)
        self.page.click("#tab-club")
        self.page.evaluate("const e = document.getElementById('mt-title'); e.value = 'x'.repeat(200);"
                           " e.dispatchEvent(new Event('input'))")
        self.assertEqual(len(self.saved()["club"]["title"]), 120)

    def test_message_scrolls_into_view(self):
        self.page.set_viewport_size({"width": 390, "height": 300})
        self.options(["Same"])
        self.page.fill("#opt-in", "Same")
        self.page.evaluate("document.getElementById('opt-form').requestSubmit(); ")
        self.assertTrue(self.in_view("#opt-msg"))
        self.page.evaluate("scrollTo(0, document.body.scrollHeight); document.getElementById('opt-form').requestSubmit()")
        self.assertTrue(self.in_view("#opt-msg"))

    def test_counts_accept_only_digits(self):
        self.meeting()
        motion = self.page.locator(".motion").first
        for bad in ("1.5", "-5"):
            motion.get_by_label("For", exact=True).fill(bad)
            self.assertEqual(self.saved()["club"]["motions"][0]["yes"], "")
            self.assertIn("digits", motion.inner_text())
            self.page.fill("#mt-present", bad)
            self.assertEqual(self.saved()["club"]["present"], "")
            self.assertIn("digits", self.page.inner_text("#mt-msg"))
        motion.get_by_label("For", exact=True).fill("3")
        self.page.fill("#mt-present", "9")
        self.assertNotIn("digits", motion.inner_text())
        self.assertEqual(self.page.inner_text("#mt-msg"), "")
        data = self.saved()
        data["club"]["present"] = "1.5"
        data["club"]["motions"][0]["yes"] = "-5"
        self.seed(json.dumps(data))
        self.assertEqual(self.download("#export").count('"Garden club"'), 1)
        copy = json.loads(self.download("#export"))["club"]
        self.assertEqual((copy["present"], copy["motions"][0]["yes"]), ("", ""))

    def test_object_key_option_ids(self):
        for bad in ("constructor", "__proto__"):
            data = self.sample()
            data["pairs"] = {"options": [{"id": bad, "name": "A"}, {"id": "b", "name": "B"}],
                             "answers": [{"a": bad, "b": "b", "r": "a"}]}
            self.page.evaluate("localStorage.clear()")
            self.page.reload()
            self.restore(json.dumps(data))
            self.page.wait_for_selector("#data-msg:not(:empty)")
            self.page.reload()
            self.options(["C", "D"])
            self.assertTrue(self.page.is_visible("#ask"))

    def test_predictable_pigeon_learns_a_pattern(self):
        self.page.click("#tab-odds")
        for n in range(40):
            self.page.click("#odds-left" if n % 2 else "#odds-right")
        said = self.page.inner_text("#odds-score")
        self.assertIn("40 taps", said)
        self.assertGreaterEqual(int(said.split("guessed ")[1].split()[0]), 30)
        self.page.click("#odds-reset")
        self.assertIn("0 taps", self.page.inner_text("#odds-score"))
        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390)


if __name__ == "__main__":
    unittest.main()
