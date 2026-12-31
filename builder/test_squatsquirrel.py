"""SquatSquirrel source page, served as is over a local port, so its own CSP applies. Synthetic data."""
import base64
import functools
import hashlib
import json
import re
import sys
import tempfile
import threading
import unittest
from datetime import date, timedelta
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vendor_inline import expand_source  # noqa: E402  the shared kit style is put in by the build

SOURCE = Path(__file__).resolve().parents[1] / "sources/apps/APPS-APPS-SquatSquirrel-v0.1.0.html"
STORE = "omn.apps.squatsquirrel.v1"
START = "2026-03-02"


OFF = "https://world.openfoodfacts.org/api/v2/product/"

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class SquatSquirrel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        (Path(temp.name) / "index.html").write_text(expand_source(str(SOURCE)), "utf-8", newline="")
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
        self.ctx = ctx = self.browser.new_context(
            viewport={"width": 390, "height": 800}, accept_downloads=True, timezone_id="Pacific/Auckland")
        self.addCleanup(ctx.close)
        self.errors = []
        self.asked = False
        self.page = self.open()

    def open(self):
        page = self.ctx.new_page()
        page.set_default_timeout(4000)
        page.on("console", lambda m: m.type == "error" and self.errors.append(m.text))
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        # the one outside address, and only once a test has tapped for it
        page.on("request", lambda r: r.url.startswith((self.url, "data:", "blob:"))
                or (self.asked and r.url.startswith(OFF))
                or self.errors.append("request " + r.url))
        page.on("dialog", lambda d: d.accept())
        # 12:30 UTC on 1 March is already 2 March in Auckland.
        page.clock.set_fixed_time("2026-03-01T12:30:00Z")
        page.goto(self.url)
        return page

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def click(self, name, page=None):
        (page or self.page).get_by_role("button", name=name, exact=True).click()

    def saved(self):
        return json.loads(self.raw())

    def raw(self, suffix=""):
        return self.page.evaluate("k => localStorage.getItem(k)", STORE + suffix)

    def download(self, selector):
        with self.page.expect_download() as download:
            self.page.locator(selector).click()
        return Path(download.value.path()).read_bytes().decode("utf-8-sig")

    def backup(self):
        return json.loads(self.download("#export"))

    def restore(self, data):
        raw = data if isinstance(data, str) else json.dumps(data)
        self.page.locator("#restore").set_input_files(
            {"name": "synthetic.json", "mimeType": "application/json", "buffer": raw.encode()})

    def msg(self, page=None):
        return (page or self.page).locator("#msg").inner_text()

    def plan(self, goal="5k", start=START):
        self.page.select_option("#goal", goal)
        self.page.fill("#start", start)
        self.click("Make plan")

    def meal(self, name, kcal="", protein="", page=None):
        page = page or self.page
        self.click("Food", page)
        page.fill("#mealName", name)
        page.fill("#kcal", kcal)
        page.fill("#protein", protein)
        self.click("Add meal", page)

    def entry(self, name="Weight", value="70", unit="kg", note="", day=START):
        self.click("Health")
        for key, text in (("hDate", day), ("hName", name), ("hValue", value), ("hUnit", unit), ("hNote", note)):
            self.page.fill("#" + key, text)
        self.click("Add entry")

    def test_policy_hashes_and_static_rules(self):
        text = expand_source(str(SOURCE)).replace("\r\n", "\n")
        for tag in ("style", "script"):
            body = text.split("<%s>" % tag)[1].split("</%s>" % tag)[0]
            digest = base64.b64encode(hashlib.sha256(body.encode()).digest()).decode()
            self.assertIn("%s-src 'sha256-%s'" % (tag, digest), text)
        self.assertEqual(text.count('href="../"'), 1)
        self.assertIn("default-src 'none'", text)
        script = text.split("<script>")[1]
        self.assertNotIn("innerHTML", script)
        self.assertNotIn("toISOString().slice(0, 10)", script)
        self.assertEqual([u for u in re.findall(r"https?://[^\s\"'%]+", text) if u not in ("http://www.w3.org/2000/svg", "https://world.openfoodfacts.org/product/", OFF, OFF + ";")], [])
        css = {"media", "supports", "keyframes"}
        self.assertEqual([w for w in re.findall(r"@([A-Za-z]+)", text) if w not in css], [])
        self.assertEqual(self.page.title(), "SquatSquirrel")

    def test_resume_restores_scroll_after_reload(self):
        self.page.set_viewport_size({"width": 390, "height": 400})
        self.page.evaluate("()=>window.scrollTo(0, 1000000000)")
        self.page.wait_for_timeout(450)
        before = self.page.evaluate("()=>window.scrollY")
        self.assertGreater(before, 100)
        saved = self.page.evaluate("()=>JSON.parse(localStorage.getItem('omn.resume.squatsquirrel.v1')||'null')")
        self.assertIsNotNone(saved)
        self.assertEqual(saved["schemaVersion"], 1)
        self.assertAlmostEqual(saved["y"], before, delta=60)
        self.page.reload()
        self.page.wait_for_timeout(400)
        after = self.page.evaluate("()=>window.scrollY")
        self.assertGreater(after, 100)
        self.assertAlmostEqual(after, before, delta=60)

    def test_today_is_the_local_date(self):
        self.assertEqual(self.page.input_value("#start"), START)
        self.assertEqual(self.page.input_value("#mealDate"), START)
        self.assertEqual(self.page.input_value("#hDate"), START)

    def weeks(self):
        return self.page.eval_on_selector_all("#weeks details", """els => els.map(w => ({
            kind: w.dataset.kind, total: Number(w.dataset.total), sessions: w.querySelectorAll('input').length}))""")

    def test_plans_build_cut_back_and_taper(self):
        for goal, count, taper in (("5k", 9, 1), ("10k", 10, 1), ("half", 14, 2), ("marathon", 18, 3)):
            self.plan(goal)
            weeks = self.weeks()
            self.assertEqual(len(weeks), count, goal)
            kinds = [w["kind"] for w in weeks]
            self.assertEqual(kinds[-taper:], ["taper"] * taper, goal)
            self.assertIn("easy", kinds, goal)
            peak = weeks[0]["total"]
            for before, week in zip(weeks, weeks[1:]):
                if week["kind"] == "build":
                    self.assertLessEqual(week["total"], peak * 1.12, goal)
                    peak = max(peak, week["total"])
                else:
                    self.assertLess(week["total"], peak, goal)
                if week["kind"] == "taper" and before["kind"] == "taper":
                    self.assertLess(week["total"], before["total"], goal)
        self.plan("5k")
        text = self.page.locator("#weeks").text_content()
        self.assertIn("walk", text)
        self.assertIn("Race day: 5 km", text)

    def test_ticks_stay_and_calendar_has_stable_ids(self):
        self.plan()
        self.page.locator("#weeks input").first.check()
        self.assertIn("1 of 27", self.page.locator("#progress").inner_text())
        first = self.download("#ics")
        self.assertIn("BEGIN:VCALENDAR\r\n", first)
        self.assertEqual(first.count("BEGIN:VEVENT"), 27)
        self.assertIn("DTSTART;VALUE=DATE:20260302\r\n", first)
        self.assertIn("DTEND;VALUE=DATE:20260303\r\n", first)
        self.assertTrue(all(len(line.encode()) <= 75 for line in first.split("\r\n")))
        ids = re.findall(r"UID:(.+)\r\n", first)
        self.assertEqual(len(set(ids)), 27)
        self.page.reload()
        self.assertTrue(self.page.locator("#weeks input").first.is_checked())
        self.assertEqual(re.findall(r"UID:(.+)\r\n", self.download("#ics")), ids)
        last = date(2026, 3, 2) + timedelta(weeks=8, days=5)
        self.assertIn("DTSTART;VALUE=DATE:" + last.strftime("%Y%m%d"), first)

    def test_food_totals_use_only_typed_numbers(self):
        self.meal("<b>Toast</b>", "300", "9.5")
        self.meal("Soup", "200")
        self.meal("Apple")
        totals = self.page.locator("#totals")
        self.assertIn("500 kcal", totals.inner_text())
        self.assertIn("9.5 g protein", totals.inner_text())
        self.assertIn("<b>Toast</b>", self.page.locator("#meals").inner_text())
        self.assertIsNone(self.saved()["meals"][2]["kcal"])
        self.page.fill("#mealDate", "2026-03-01")
        self.assertIn("No meals", totals.inner_text())
        self.page.fill("#mealDate", START)
        self.page.locator("#meals button").first.click()
        self.assertIn("200 kcal", totals.inner_text())
        self.meal("Bad", "-5")
        self.assertEqual(len(self.saved()["meals"]), 2)

    def test_health_log_trend_and_safe_csv(self):
        self.click("Health")
        words = self.page.locator("#tab-health").inner_text()
        for phrase in ("record only", "not medical advice", "no dosing", "unencrypted"):
            self.assertIn(phrase, words)
        self.entry(value="70", note='=HYPERLINK("x")')
        self.entry(value="-1.5", day="2026-03-03", note=' +1, "two"')
        self.entry(name="@SUM(A1)", value="5", unit="-u")
        self.page.select_option("#trendName", "Weight")
        self.assertEqual(self.page.locator("#trend circle").count(), 2)
        self.assertIn("-1.5", self.page.locator("#trend").get_attribute("aria-label"))
        csv = self.download("#csv")
        self.assertIn('"date","measure","value","unit","note"', csv)
        self.assertIn('"\'=HYPERLINK(""x"")"', csv)
        self.assertIn('"\' +1, ""two"""', csv)
        self.assertIn('"\'@SUM(A1)","5","\'-u"', csv)
        self.assertIn('"-1.5"', csv)

    def fill_all(self):
        self.plan()
        self.page.locator("#weeks input").first.check()
        self.meal("Toast", "300")
        self.entry()

    def test_backup_restore_delete(self):
        self.fill_all()
        copy = self.backup()
        self.assertEqual(copy, self.saved())
        self.click("Delete all")
        self.assertIsNone(self.raw())
        self.restore(copy)
        self.page.wait_for_function("() => document.getElementById('msg').textContent === 'Copy restored.'")
        self.assertEqual(self.saved(), copy)
        health, meal, plan = copy["health"][0], copy["meals"][0], copy["plan"]
        for bad in ("not json", {"app": "other"}, {**copy, "meals": None},
                    {**copy, "health": [{**health, "date": "2026-02-30"}]},
                    {**copy, "health": [{**health, "value": "70"}]},
                    {**copy, "health": [{**health, "name": ""}]},
                    {**copy, "meals": [{**meal, "kcal": -1}]},
                    {**copy, "meals": [{**meal, "date": "2026-13-01"}]},
                    {**copy, "plan": {**plan, "goal": "constructor"}},
                    {**copy, "plan": {**plan, "start": "2025-02-29"}},
                    {**copy, "plan": {**plan, "done": ["w99s1"]}}):
            self.page.evaluate("() => document.getElementById('msg').textContent = ''")
            self.restore(bad)
            self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('not restored')")
            self.assertEqual(self.saved(), copy)

    def put(self, raw):
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, raw])
        self.page.reload()

    def test_unreadable_data_is_kept_and_first_copy_never_replaced(self):
        self.put("{first")
        self.assertIn("could not be read", self.msg())
        self.meal("Toast")
        self.assertEqual(self.raw(".unread"), "{first")
        self.put("{second")
        self.meal("Toast")
        self.assertEqual(self.raw(".unread"), "{first")
        self.assertEqual(self.raw(), "{second")
        self.click("Delete all")
        self.assertIsNone(self.raw(".unread"))
        self.assertIsNone(self.raw())

    def test_a_failed_save_is_reported_and_screen_matches_the_copy(self):
        self.meal("Toast")
        self.page.evaluate("() => { Storage.prototype.setItem = () => { throw new Error('full'); }; }")
        self.meal("Soup")
        self.assertIn("Could not save", self.msg())
        self.assertIn("Soup", self.page.locator("#meals").inner_text())
        self.assertEqual([m["name"] for m in self.backup()["meals"]], ["Toast", "Soup"])

    def test_second_tab_does_not_overwrite_newer_data(self):
        self.meal("One")
        other = self.open()
        # Stop the first tab hearing about changes, so only the check before writing protects them.
        self.page.evaluate("() => addEventListener('storage', e => e.stopImmediatePropagation(), true)")
        self.page.reload()
        self.page.evaluate("""k => { const v = JSON.parse(localStorage.getItem(k));
            v.meals.push({date: '2026-03-02', name: 'Newer', kcal: null, protein: null});
            localStorage.setItem(k, JSON.stringify(v)); }""", STORE)
        self.meal("Stale")
        self.assertEqual([m["name"] for m in self.saved()["meals"]], ["One", "Newer"])
        self.assertIn("another tab", self.msg())
        self.assertIn("Newer", self.page.locator("#meals").inner_text())
        self.click("Add meal")  # the typed meal is still there to add again
        self.assertEqual([m["name"] for m in self.saved()["meals"]], ["One", "Newer", "Stale"])
        self.meal("From other", page=other)
        self.assertEqual(len(self.saved()["meals"]), 4)

    def test_fits_narrow_screen_in_light_and_dark(self):
        self.fill_all()
        for dark in (False, True):
            if dark:
                self.page.locator("#look").click()
            for name in ("Run", "Food", "Health"):
                self.click(name)
                self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390, name)
                small = self.page.evaluate("""() => [...document.querySelectorAll('button,select,input,summary,.tick')]
                    .filter(e => e.type !== 'checkbox' && e.type !== 'file' && e.offsetParent && e.checkVisibility())
                    .filter(e => e.getBoundingClientRect().height < 43.5 || e.getBoundingClientRect().width < 43.5)
                    .map(e => e.outerHTML.slice(0, 80))""")
                self.assertEqual(small, [], name)
                unnamed = self.page.evaluate("""() => [...document.querySelectorAll('input,select')]
                    .filter(e => !e.labels.length && !e.getAttribute('aria-label')).map(e => e.outerHTML)""")
                self.assertEqual(unnamed, [], name)

    def test_long_run_reaches_the_distance(self):
        for goal, least in (("half", 100), ("marathon", 170)):
            self.plan(goal)
            longs = [int(m) for m in re.findall(r"([0-9]+) min long easy run", self.page.locator("#weeks").text_content(), re.I)]
            self.assertGreaterEqual(max(longs or [0]), least, goal)

    def test_a_very_late_start_date_does_not_break_the_page(self):
        self.plan("marathon", "2200-12-01")
        self.page.reload()
        self.assertTrue(self.page.locator("#start").is_visible())


    def test_barcode_burrow_remembers_your_own_entries(self):
        self.click("Food")
        link = self.page.locator("#offLink")
        self.assertFalse(link.is_visible())
        self.page.fill("#barcode", "12ab")
        self.page.fill("#mealName", "Oat bar")
        self.click("Add meal")
        self.assertIn("8 to 14 digits", self.msg())
        self.page.fill("#barcode", "0000000012345")
        self.assertEqual(link.get_attribute("href"), "https://world.openfoodfacts.org/product/0000000012345")
        for part in ("noopener", "noreferrer"):
            self.assertIn(part, link.get_attribute("rel"))
        self.assertEqual(link.get_attribute("target"), "_blank")
        self.page.fill("#kcal", "190")
        self.page.fill("#protein", "4")
        self.click("Add meal")
        self.assertEqual(self.saved()["meals"][-1]["barcode"], "0000000012345")
        self.assertEqual(self.page.input_value("#barcode"), "")
        self.page.fill("#barcode", "0000000012345")
        self.assertEqual(self.page.input_value("#mealName"), "Oat bar")
        self.assertEqual(self.page.input_value("#kcal"), "190")
        self.assertEqual(self.page.input_value("#protein"), "4")
        copy = self.backup()
        self.assertEqual(copy, self.saved())
        self.restore({**copy, "meals": [{**copy["meals"][-1], "barcode": "<b>"}]})
        self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('not')")
        self.assertEqual(self.saved(), copy)

    def test_barcode_scan_only_where_the_browser_has_it(self):
        self.page.add_init_script("delete window.BarcodeDetector;")
        self.page.reload()
        self.click("Food")
        self.assertFalse(self.page.locator("#scanBox").is_visible())
        self.page.add_init_script("""window.BarcodeDetector = class {
            async detect() { return [{rawValue: window.fakeCode || ""}]; } };""")
        self.page.reload()
        self.click("Food")
        self.assertTrue(self.page.locator("#scanBox").is_visible())
        png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==")
        photo = {"name": "synthetic.png", "mimeType": "image/png", "buffer": png}
        self.page.evaluate("() => { window.fakeCode = '4000000000006'; }")
        self.page.locator("#scan").set_input_files(photo)
        self.page.wait_for_function("() => document.getElementById('barcode').value === '4000000000006'")
        self.page.evaluate("() => { window.fakeCode = ''; }")
        self.page.locator("#scan").set_input_files(photo)
        self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('No barcode')")

    def test_product_lookup_asks_open_food_facts_only_after_a_tap(self):
        seen = []
        def answer(route):
            seen.append(route.request.url)
            body = ({"status": 1, "product": {"product_name": "Oat <b> bar", "brands": "Acme",
                     "nutriments": {"energy-kcal_100g": 420.4, "proteins_100g": 9.25}}} if len(seen) == 1
                    else {"status": 0, "status_verbose": "product not found"})
            route.fulfill(json=body, headers={"access-control-allow-origin": "*"})
        self.page.route(OFF + "**", answer)
        self.page.get_by_role("button", name="Food", exact=True).click()
        button = self.page.locator("#offAsk")
        self.assertFalse(button.is_visible())
        self.page.fill("#barcode", "4000000000006")
        self.assertEqual(seen, [])
        self.assertIn("Open Food Facts", button.inner_text())
        self.asked = True
        button.click()
        out = self.page.locator("#offFound")
        out.get_by_text("Oat <b> bar").wait_for()
        self.assertEqual(seen, [OFF + "4000000000006.json?fields=product_name,brands,nutriments"])
        shown = out.inner_text()
        for part in ("Acme", "Per 100 g", "420 kcal", "9.3 g protein", "ODbL"):
            self.assertIn(part, shown)
        self.assertEqual(out.locator("b b").count(), 0)
        self.assertEqual(self.page.input_value("#mealName"), "")
        self.click("Use this name")
        self.assertEqual(self.page.input_value("#mealName"), "Oat <b> bar (Acme)")
        self.assertEqual(self.page.input_value("#kcal"), "")
        self.page.fill("#barcode", "4000000000013")
        self.assertEqual(out.inner_text(), "")
        button.click()
        out.get_by_text("no product").wait_for()


if __name__ == "__main__":
    unittest.main()
