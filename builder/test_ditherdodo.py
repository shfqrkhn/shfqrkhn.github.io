"""The two DitherDodo tools that moved into MullMatrix (pick between two, seating plan), on the built page.

They keep DitherDodo's saved key and backup shape, so old saved data and old copies must work here. Synthetic data."""
import functools
import json
import threading
import unittest
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

SITE = Path(__file__).resolve().parents[1] / "site"
STORE = "omn.apps.ditherdodo.v1"
# what DitherDodo wrote, including the two tools that are gone: they must be carried, not shown
OLD = {"schema": 1,
       "pairs": {"options": [{"id": "a", "name": "Alpha"}, {"id": "b", "name": "Bravo"}],
                 "answers": [{"a": "a", "b": "b", "r": "b"}]},
       "ranges": {"items": [{"name": "Part", "low": 10, "high": 20}], "op": "multiply", "seed": 7},
       "seats": {"tables": [{"id": "t", "name": "Red", "seats": 3}], "guests": [{"id": "g", "name": "Gil", "table": "t"}],
                 "rules": []},
       "club": {"title": "Garden club", "date": "2030-01-02", "present": "8", "notes": "Soil.",
                "motions": [{"text": "Buy seeds", "yes": "5", "no": "2", "abstain": "1"}]}}


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class MullMatrixChoosing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(SITE)))
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.url = "http://127.0.0.1:%d/apps/tickletodo-tasks/mullmatrix/" % cls.server.server_address[1]
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        context = self.browser.new_context(accept_downloads=True, viewport={"width": 390, "height": 800},
                                           service_workers="block")
        self.addCleanup(context.close)
        self.page = p = context.new_page()
        p.set_default_timeout(8000)
        self.errors = []
        p.on("console", lambda m: m.type == "error" and self.errors.append(m.text))
        p.on("pageerror", lambda e: self.errors.append(str(e)))
        p.on("dialog", lambda d: d.accept())
        p.goto(self.url)
        self.ready()

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def ready(self):
        self.page.wait_for_selector("html[data-app-ready]")

    def reload(self):
        self.page.reload()
        self.ready()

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
        while self.page.is_visible("#pk-ask"):
            a, b = self.page.inner_text("#pk-a"), self.page.inner_text("#pk-b")
            self.page.click("#pk-a" if order.index(a) < order.index(b) else "#pk-b")
            asked += 1
            self.assertLess(asked, 40)
        return asked

    def options(self, names):
        for name in names:
            self.add("#pk-in", "#pk-add", name)

    def ranking(self):
        return self.page.locator("#pk-rank li").all_inner_texts()

    def test_ranking_asks_few_pairs_and_undo(self):
        order = ["Alpha", "Bravo", "Charlie", "Delta", "Echo"]
        self.options(["Charlie", "Alpha", "Echo", "Bravo", "Delta"])
        self.page.click("#pk-a")
        self.page.click("#pk-undo")
        self.assertEqual(self.saved()["pairs"]["answers"], [])
        self.assertLessEqual(self.rank(order), 8)
        self.assertEqual(self.ranking(), order)
        self.reload()
        self.assertEqual(self.ranking(), order)

    def test_ties_skips_and_removal(self):
        self.options(["One", "Two"])
        self.page.click("#pk-tie")
        self.assertEqual(self.ranking(), ["One = Two"])
        self.page.click("#pk-undo")
        self.page.click("#pk-skip")
        self.assertTrue(self.page.is_hidden("#pk-ask"))
        self.assertIn("unsure", self.page.inner_text("#pk-status"))
        self.page.click("#pk-undo")
        self.page.click("#pk-a")
        self.options(["Six"])
        self.rank(["Two", "One", "Six"])
        self.page.click("[aria-label='Remove One']")
        self.assertTrue(self.page.is_hidden("#pk-ask"), "Two over Six is already implied")
        self.assertEqual(self.ranking(), ["Two", "Six"])

    def seats(self, tables, guests, rules):
        p = self.page
        for name, size in tables:
            p.fill("#st-tb-name", name)
            self.add("#st-tb-seats", "#st-tb-add", size)
        for name in guests:
            self.add("#st-gs-name", "#st-gs-add", name)
        for a, kind, b in rules:
            p.select_option("#st-a", label=a)
            p.select_option("#st-type", kind)
            p.select_option("#st-b", label=b)
            p.click("#st-rl-add")

    def placed(self):
        data = self.saved()["seats"]
        tables = {t["id"]: t["name"] for t in data["tables"]}
        return {g["name"]: tables.get(g["table"]) for g in data["guests"]}

    def test_seating_meets_rules_and_manual_move(self):
        self.seats([("Red", "3"), ("Blue", "2")], ["G1", "G2", "G3", "G4"],
                   [("G1", "together", "G3"), ("G2", "apart", "G4")])
        self.page.click("#st-arrange")
        at = self.placed()
        self.assertEqual(at["G1"], at["G3"])
        self.assertNotEqual(at["G2"], at["G4"])
        self.assertIn("All rules are met", self.page.inner_text("#st-report"))
        self.page.click(".st-guest:text-is('G1')")
        self.page.click("[aria-label='Move to Not seated']")
        self.assertIsNone(self.placed()["G1"])
        self.assertIn("G1", self.page.inner_text("#st-report"))
        self.page.click(".st-guest:text-is('G1')")
        self.page.click("[aria-label='Move to %s']" % at["G3"])
        self.assertEqual(self.placed()["G1"], at["G3"])
        self.page.drag_and_drop(".st-guest:text-is('G1')", "[data-table='Not seated']")
        self.assertIsNone(self.placed()["G1"])

    def test_seating_reports_rules_that_cannot_be_met(self):
        self.seats([("Red", "2"), ("Blue", "2")], ["G1", "G2", "G3"],
                   [("G1", "together", "G2"), ("G2", "together", "G3"), ("G1", "apart", "G2")])
        self.page.click("#st-arrange")
        report = self.page.inner_text("#st-report")
        self.assertIn("Not met", report)
        self.assertNotIn("All rules are met", report)
        self.assertNotIn(None, self.placed().values())

    def restore(self, text):
        self.page.set_input_files("#dd-restore", {"name": "copy.json", "mimeType": "application/json",
                                               "buffer": text.encode()})

    def stored(self, key):
        return self.page.evaluate("k => localStorage.getItem(k)", key)

    def seed(self, text):
        self.page.evaluate("a => localStorage.setItem(a[0], a[1])", [STORE, text])
        self.reload()

    def in_view(self, selector):
        return self.page.evaluate("s => { const r = document.querySelector(s).getBoundingClientRect();"
                                  " return r.height > 0 && r.top >= -1 && r.bottom <= innerHeight + 1; }", selector)

    def test_unreadable_data_is_kept_and_deleted_by_delete_all(self):
        for raw in ("{broken", '{"schema":1}'):
            self.seed(raw)
            self.assertEqual(self.stored(STORE + ".unread"), raw)
            self.assertIn("could not be read", self.page.inner_text("#dd-msg"))
            self.assertTrue(self.in_view("#dd-msg"))
        self.options(["New"])
        self.assertEqual(self.stored(STORE + ".unread"), '{"schema":1}')
        self.page.click("#dd-wipe")
        self.assertIsNone(self.stored(STORE + ".unread"))

    def test_message_scrolls_into_view(self):
        self.page.set_viewport_size({"width": 390, "height": 300})
        self.options(["Same"])
        self.page.fill("#pk-in", "Same")
        self.page.evaluate("document.getElementById('pk-form').requestSubmit(); ")
        self.assertTrue(self.in_view("#pk-msg"))
        self.page.evaluate("scrollTo(0, document.body.scrollHeight); document.getElementById('pk-form').requestSubmit()")
        self.assertTrue(self.in_view("#pk-msg"))

    def test_object_key_option_ids(self):
        for bad in ("constructor", "__proto__"):
            data = self.sample()
            data["pairs"] = {"options": [{"id": bad, "name": "A"}, {"id": "b", "name": "B"}],
                             "answers": [{"a": bad, "b": "b", "r": "a"}]}
            self.page.evaluate("localStorage.clear()")
            self.reload()
            self.restore(json.dumps(data))
            self.page.wait_for_selector("#dd-msg:not(:empty)")
            self.reload()
            self.options(["C", "D"])
            self.assertTrue(self.page.is_visible("#pk-ask"))


    def test_saved_ditherdodo_data_shows_here_and_the_removed_parts_are_carried(self):
        self.seed(json.dumps(OLD))
        self.assertEqual(self.ranking(), ["Bravo", "Alpha"])
        self.assertEqual(self.page.locator(".st-guest").all_inner_texts(), ["Gil"])
        self.options(["Charlie"])
        self.rank(["Charlie", "Bravo", "Alpha"])
        self.add("#st-gs-name", "#st-gs-add", "Hal")
        self.reload()
        now = self.saved()
        self.assertEqual((now["ranges"], now["club"]), (OLD["ranges"], OLD["club"]))
        self.assertEqual([g["name"] for g in now["seats"]["guests"]], ["Gil", "Hal"])
        copy = json.loads(self.download("#dd-export"))
        self.assertEqual(copy, now)

    def test_an_old_backup_file_imports(self):
        self.restore(json.dumps(OLD, indent=2))
        self.page.wait_for_selector("#dd-msg:has-text('Restored')")
        self.assertEqual(self.saved(), OLD)
        self.assertEqual(self.ranking(), ["Bravo", "Alpha"])
        self.reload()
        self.assertEqual(self.saved(), OLD)

    def test_delete_clears_these_two_tools_only(self):
        self.seed(json.dumps(OLD))
        self.page.click("#dd-wipe")
        left = self.saved()
        self.assertEqual((left["ranges"], left["club"]), (OLD["ranges"], OLD["club"]))
        self.assertEqual(left["pairs"], {"options": [], "answers": []})
        self.assertEqual(left["seats"], {"tables": [], "guests": [], "rules": []})
        self.assertEqual(self.ranking(), [])
        self.page.evaluate("localStorage.clear()")
        self.reload()
        self.options(["Only"])
        self.page.click("#dd-wipe")
        self.assertIsNone(self.saved())

    def test_backup_restore_and_refused_files(self):
        self.options(["Keep", "Also"])
        copy = self.download("#dd-export")
        before = self.saved()
        self.page.click("#dd-wipe")
        self.assertIsNone(self.saved())
        for bad in ("nonsense", "{}", '{"app":"ditherdodo","schema":1,"pairs":5}'):
            self.restore(bad)
            self.page.wait_for_selector("#dd-msg:has-text('not')")
            self.assertIsNone(self.saved())
        self.restore(copy)
        self.page.wait_for_selector("#dd-msg:has-text('Restored')")
        self.assertEqual(self.saved(), before)

    def test_resetting_mullmatrix_cases_leaves_this_data(self):
        self.seed(json.dumps(OLD))
        self.page.goto(self.url + "#repair")
        with self.page.expect_download():
            self.page.click("#reset-local-btn")
            self.page.click("#reset-local-btn")
        self.page.wait_for_selector("text=Erased. Backup downloaded.")
        self.assertEqual(self.saved(), OLD)

    def test_old_address_fragment_opens_the_pick_section(self):
        self.page.goto(self.url + "#pick")
        self.page.wait_for_function("() => document.title.startsWith('Pick two')")

    def test_narrow_width_targets_and_labels(self):
        long = "W" * 60
        self.options([long, long + "x"])
        self.seats([(long, "4")], [long, "Bee"], [(long, "apart", "Bee")])
        self.page.click("#st-arrange")
        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390)
        small = self.page.evaluate(
            "[...document.querySelectorAll('#pick button, #pick input, #seating button, #seating input, #seating select')]"
            ".filter(e => e.offsetParent && e.getBoundingClientRect().height < 44).map(e => e.outerHTML)")
        self.assertEqual(small, [])
        unlabelled = self.page.evaluate(
            "[...document.querySelectorAll('#pick input, #seating input, #seating select')]"
            ".filter(e => !e.labels.length && !e.getAttribute('aria-label')).map(e => e.id)")
        self.assertEqual(unlabelled, [])

    def test_load_caps_hold_when_adding(self):
        data = json.loads(json.dumps(OLD))
        data["seats"] = {"tables": [], "guests": [{"id": "g%d" % i, "name": "G%d" % i, "table": None} for i in range(70)],
                         "rules": [{"a": "g%d" % a, "b": "g%d" % b, "type": "apart"}
                                   for a in range(1, 70) for b in range(a + 1, 70)][:2000]}
        self.seed(json.dumps(data))
        self.page.select_option("#st-a", "g0")
        self.page.select_option("#st-b", "g1")
        self.page.click("#st-rl-add")
        self.assertIn("most", self.page.inner_text("#st-msg"))
        self.assertEqual(len(self.saved()["seats"]["rules"]), 2000)

    def test_object_key_option_ids(self):
        for bad in ("constructor", "__proto__"):
            data = json.loads(json.dumps(OLD))
            data["pairs"] = {"options": [{"id": bad, "name": "A"}, {"id": "b", "name": "B"}],
                             "answers": [{"a": bad, "b": "b", "r": "a"}]}
            self.page.evaluate("localStorage.clear()")
            self.reload()
            self.restore(json.dumps(data))
            self.page.wait_for_selector("#dd-msg:not(:empty)")
            self.reload()
            self.options(["C", "D"])
            self.assertTrue(self.page.is_visible("#pk-ask"))

if __name__ == "__main__":
    unittest.main()
