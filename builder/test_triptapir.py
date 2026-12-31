"""TripTapir source page, served as is over a local port, so its own CSP applies. Synthetic data."""
import functools
import json
import sys
import tempfile
import threading
import unittest
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vendor_inline import expand_source  # noqa: E402  the shared stylesheet is put in by the build

SOURCE = Path(__file__).resolve().parents[1] / "sources/apps/APPS-APPS-TripTapir-v0.1.0.html"
STORE = "omn.apps.triptapir.v1"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class TripTapir(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        (Path(temp.name) / "index.html").write_text(expand_source(str(SOURCE)), "utf8", newline="")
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
        ctx = self.browser.new_context(viewport={"width": 390, "height": 800}, accept_downloads=True)
        self.addCleanup(ctx.close)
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

    def tab(self, name):
        self.page.get_by_role("button", name=name, exact=True).click()

    def click(self, name):
        self.page.get_by_role("button", name=name, exact=True).click()

    def values(self, selector):
        return self.page.eval_on_selector_all(selector, "els => els.map(e => e.value)")

    def saved(self):
        return json.loads(self.page.evaluate("k => localStorage.getItem(k)", STORE))

    def backup(self):
        with self.page.expect_download() as download:
            self.page.locator("#export").click()
        return json.loads(Path(download.value.path()).read_text("utf8"))

    def restore(self, data):
        raw = data if isinstance(data, str) else json.dumps(data)
        self.page.locator("#restore").set_input_files(
            {"name": "synthetic.json", "mimeType": "application/json", "buffer": raw.encode()})

    def make_list(self, kind="camping", nights="3", weather="wet"):
        self.page.select_option("#type", kind)
        self.page.fill("#nights", nights)
        self.page.select_option("#weather", weather)
        self.click("Make list")

    def test_home_link_and_policy(self):
        text = SOURCE.read_text("utf8")
        self.assertEqual(text.count('href="../"'), 1)
        self.assertIn("default-src 'none'", text)
        self.assertNotIn("innerHTML", text.split("<script>")[1])
        self.assertEqual(self.page.title(), "TripTapir")

    def test_parts_offered(self):
        self.assertEqual(self.page.locator("[data-tab]").all_inner_texts(), ["Pack", "Steps", "Food", "Long weekends"])

    def test_campsite_data_saved_earlier_is_carried_unchanged(self):
        site = {"w": 12, "h": 9, "fireGap": 2.5, "extra": "kept", "items": [{"kind": "tent", "x": 1, "y": 2, "w": 2, "h": 1.5}]}
        self.make_list()
        self.assertNotIn("site", self.saved())  # nothing new is made up for a new user
        self.put(json.dumps({**self.saved(), "site": site}))
        self.make_list("city", "1", "hot")
        self.assertEqual(self.saved()["site"], site)
        copy = self.backup()
        self.assertEqual(copy["site"], site)
        self.click("Delete all")
        self.restore(copy)
        self.page.wait_for_selector("#packItems input[type=text]")
        self.assertEqual(self.saved()["site"], site)

    def test_packing_list(self):
        self.make_list()
        items = self.values("#packItems input[type=text]")
        self.assertIn("Tent, poles and pegs", items)
        self.assertIn("Waterproof jacket", items)
        self.assertIn("Socks x 4", items)
        self.page.locator("#packItems input[type=checkbox]").first.check()
        self.page.locator("#packItems input[type=text]").first.fill("<b>My thing</b>")
        self.page.fill("#packNew", "Kite")
        self.click("Add item")
        self.page.fill("#packName", "Weekend")
        self.click("Save list")
        self.page.reload()
        self.assertEqual(self.values("#packItems input[type=text]")[0], "<b>My thing</b>")
        self.assertTrue(self.page.locator("#packItems input[type=checkbox]").first.is_checked())
        self.make_list("city", "1", "hot")
        self.assertNotIn("Kite", self.values("#packItems input[type=text]"))
        self.page.select_option("#packSaved", "Weekend")
        self.click("Use list")
        self.assertIn("Kite", self.values("#packItems input[type=text]"))
        self.assertFalse(self.page.locator("#packItems input[type=checkbox]:checked").count())

    def test_packing_progress(self):
        self.make_list()
        total = len(self.values("#packItems input[type=text]"))
        self.assertGreater(total, 1)
        self.assertEqual(self.page.inner_text("#packProgress"), "0 of %d packed." % total)
        self.page.locator("#packItems input[type=checkbox]").first.check()
        self.assertEqual(self.page.inner_text("#packProgress"), "1 of %d packed." % total)

    def test_resume_restores_scroll_after_reload(self):
        self.page.evaluate("()=>window.scrollTo(0, 1000000000)")
        self.page.wait_for_timeout(450)
        before = self.page.evaluate("()=>window.scrollY")
        self.assertGreater(before, 100)
        saved = self.page.evaluate("()=>JSON.parse(localStorage.getItem('omn.resume.triptapir.v1')||'null')")
        self.assertIsNotNone(saved)
        self.assertEqual(saved["schemaVersion"], 1)
        self.assertAlmostEqual(saved["y"], before, delta=60)
        self.page.reload()
        self.page.wait_for_timeout(400)
        after = self.page.evaluate("()=>window.scrollY")
        self.assertGreater(after, 100)
        self.assertAlmostEqual(after, before, delta=60)

    def test_steps(self):
        self.tab("Steps")
        self.page.select_option("#template", "Plan a trip")
        self.click("Use steps")
        first = self.values("#stepItems input[type=text]")
        self.assertGreater(len(first), 3)
        self.page.locator("#stepItems input[type=text]").first.fill("Ring a friend")
        self.page.locator("#stepItems input[type=checkbox]").first.check()
        self.page.fill("#stepNew", "Last thing")
        self.click("Add step")
        self.page.fill("#tplName", "Mine")
        self.click("Save as template")
        self.page.reload()
        self.tab("Steps")
        self.page.select_option("#template", "Mine")
        self.click("Use steps")
        again = self.values("#stepItems input[type=text]")
        self.assertEqual((again[0], again[-1], len(again)), ("Ring a friend", "Last thing", len(first) + 1))
        self.assertEqual(self.page.locator("#stepItems input[type=checkbox]:checked").count(), 0)

    def test_food_sums(self):
        self.tab("Food")
        self.page.fill("#people", "3")
        self.page.fill("#days", "2")
        water = self.page.locator("#food [data-food=water]")
        self.assertIn("18 litres", water.inner_text())
        self.assertIn("Rough guide", water.inner_text())
        water.locator("input").fill("4.5")
        self.assertIn("27 litres", water.inner_text())
        self.page.reload()
        self.tab("Food")
        self.assertIn("27 litres", water.inner_text())

    def test_backup_restore_delete(self):
        self.make_list()
        copy = self.backup()
        self.assertEqual(copy, self.saved())
        self.click("Delete all")
        self.assertIsNone(self.page.evaluate("k => localStorage.getItem(k)", STORE))
        self.assertEqual(self.values("#packItems input[type=text]"), [])
        self.restore(copy)
        self.page.wait_for_selector("#packItems input[type=text]")
        self.assertEqual(self.saved(), copy)
        for bad in ("not json", {"app": "other"}, {**copy, "food": None},
                    {**copy, "pack": {**copy["pack"], "items": [{"t": 5, "done": False}]}}):
            self.page.evaluate("() => document.getElementById('msg').textContent = ''")
            self.restore(bad)
            self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('not restored')")
            self.assertEqual(self.saved(), copy)

    def test_fits_narrow_screen_in_light_and_dark(self):
        self.make_list()
        for dark in (False, True):
            if dark:
                self.page.locator("#look").click()
            for name in ("Pack", "Steps", "Food", "Long weekends"):
                self.tab(name)
                self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390, name)
                small = self.page.evaluate("""() => [...document.querySelectorAll('button,select,input,.tick,.file')]
                    .filter(e => e.type !== 'checkbox' && e.type !== 'file' && e.offsetParent)
                    .filter(e => e.getBoundingClientRect().height < 43.5 || e.getBoundingClientRect().width < 43.5)
                    .map(e => e.outerHTML.slice(0, 80))""")
                self.assertEqual(small, [], name)
                unnamed = self.page.evaluate("""() => [...document.querySelectorAll('input,select')]
                    .filter(e => !e.labels.length && !e.getAttribute('aria-label')).map(e => e.outerHTML)""")
                self.assertEqual(unnamed, [], name)

    def put(self, raw):
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, raw])
        self.page.reload()

    def unread(self):
        return self.page.evaluate("k => localStorage.getItem(k + '.unread')", STORE)

    def test_unreadable_data_is_kept_and_told(self):
        self.make_list()
        bad_record = json.dumps({**self.saved(), "templates": [{}]})
        for raw in ("{not json", bad_record):
            self.put(raw)
            self.assertIn("could not be read", self.page.locator("#msg").inner_text())
            self.make_list()
            self.assertEqual(self.unread(), raw)
        self.click("Delete all")
        self.assertIsNone(self.unread())

    def test_a_refused_save_is_not_called_saved(self):
        self.make_list()
        self.page.evaluate("() => { Storage.prototype.setItem = () => { throw new Error('full'); }; }")
        self.page.fill("#packName", "mine")
        self.click("Save list")
        self.assertIn("Could not save", self.page.locator("#msg").inner_text())

    def test_load_caps_are_enforced_when_adding(self):
        self.make_list()
        full = self.saved()
        full["pack"]["items"] = [{"t": "x", "done": False}] * 500
        full["task"]["steps"] = [{"t": "x", "done": False}]
        full["packs"] = [{"name": "p%d" % n, "items": []} for n in range(500)]
        full["templates"] = [{"name": "t%d" % n, "steps": []} for n in range(500)]
        self.put(json.dumps(full))
        msg = self.page.locator("#msg")
        self.page.fill("#packNew", "Kite")
        self.click("Add item")
        self.assertIn("full", msg.inner_text())
        self.page.fill("#packName", "Extra")
        self.click("Save list")
        self.assertIn("full", msg.inner_text())
        self.tab("Steps")
        self.page.fill("#tplName", "Extra")
        self.click("Save as template")
        self.assertIn("full", msg.inner_text())
        self.assertEqual(self.saved(), full)

    def test_message_is_scrolled_into_view(self):
        self.page.set_viewport_size({"width": 390, "height": 500})
        self.click("Delete all")
        self.assertTrue(self.page.evaluate(
            "(r => r.top >= 0 && r.bottom <= innerHeight)(document.getElementById('msg').getBoundingClientRect())"))


    def holidays(self, year, area, take="1"):
        self.tab("Long weekends")
        self.page.fill("#bYear", year)
        self.page.select_option("#bArea", area)
        self.page.select_option("#bTake", take)
        return (self.page.locator("#bHolidays li").all_inner_texts(),
                self.page.locator("#bIdeas li").all_inner_texts())

    def test_bridge_day_holiday_table(self):
        # 2026 federal dates as listed by the Canada Revenue Agency public-holiday page
        days, _ = self.holidays("2026", "fed")
        self.assertEqual([d.split(" (")[0] for d in days], [
            "Thu 1 Jan: New Year's Day", "Fri 3 Apr: Good Friday", "Mon 18 May: Victoria Day",
            "Wed 1 Jul: Canada Day", "Mon 7 Sep: Labour Day",
            "Wed 30 Sep: National Day for Truth and Reconciliation", "Mon 12 Oct: Thanksgiving Day",
            "Wed 11 Nov: Remembrance Day", "Fri 25 Dec: Christmas Day", "Sat 26 Dec: Boxing Day"])
        self.assertIn("weekend; day off assumed Mon 28 Dec", days[-1])
        days, _ = self.holidays("2027", "on")
        self.assertEqual(len(days), 9)
        self.assertEqual(days[1], "Mon 15 Feb: Family Day")
        self.assertEqual(days[2], "Fri 26 Mar: Good Friday")
        self.assertEqual(days[3], "Mon 24 May: Victoria Day")
        self.assertIn("Tue 28 Dec", days[-1])  # Christmas Saturday and Boxing Sunday take Monday and Tuesday
        self.assertIn("Mon 27 Dec", days[-2])

    def test_bridge_day_ideas(self):
        _, ideas = self.holidays("2026", "on")
        self.assertIn("Take Fri 2 Jan off: 4 days off, Thu 1 Jan to Sun 4 Jan", ideas)
        self.assertFalse([i for i in ideas if "Jun" in i])
        _, ideas = self.holidays("2026", "on", "2")
        self.assertIn("Take Mon 29 Jun and Tue 30 Jun off: 5 days off, Sat 27 Jun to Wed 1 Jul", ideas)
        self.page.fill("#bYear", "12")
        self.assertIn("1900", self.page.locator("#bSay").inner_text())
        self.assertEqual(self.page.locator("#bIdeas li").count(), 0)

if __name__ == "__main__":
    unittest.main()
