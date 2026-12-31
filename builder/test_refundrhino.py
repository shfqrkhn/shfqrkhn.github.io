"""RefundRhino: the source page served as is (CSP included). Synthetic data."""
import datetime
import functools
import http.server
import json
import shutil
import tempfile
import threading
import unittest
from pathlib import Path

from playwright.sync_api import sync_playwright

SOURCE = Path(__file__).resolve().parents[1] / "sources/apps/APPS-APPS-RefundRhino-v0.1.0.html"
STORE = "omn.apps.refundrhino.v1"


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class RefundRhino(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        shutil.copy(SOURCE, Path(tmp.name) / "index.html")
        server = http.server.ThreadingHTTPServer(
            ("127.0.0.1", 0), functools.partial(Quiet, directory=tmp.name))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.server_close)
        cls.addClassCleanup(server.shutdown)
        cls.url = "http://127.0.0.1:%d/" % server.server_address[1]
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        cls.browser = pw.chromium.launch()
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        self.context = self.browser.new_context(viewport={"width": 390, "height": 800}, accept_downloads=True)
        self.addCleanup(self.context.close)
        self.page = self.context.new_page()
        self.page.set_default_timeout(5000)
        self.errors, self.requests = [], []
        self.page.on("console", lambda m: m.type == "error" and self.errors.append(m.text))
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.on("request", lambda r: self.requests.append(r.url))
        self.page.on("dialog", lambda d: d.accept())
        self.page.clock.set_fixed_time(datetime.datetime(2028, 2, 27, 12, 0))
        self.page.goto(self.url)
        self.addCleanup(lambda: self.assertEqual(self.errors, []))

    def fill(self, form, **values):
        for name, value in values.items():
            field = self.page.locator("#%s [name=%s]" % (form, name))
            if name == "unit":
                field.select_option(value)
            else:
                field.fill(value)
        self.page.locator("#%s button[type=submit]" % form).click()

    def pack(self, name, price, size, unit, count="1"):
        self.fill("pack-form", name=name, price=price, count=count, size=size, unit=unit)

    def buy(self, item, bought, ret, adj="", shop="Corner shop"):
        self.fill("buy-form", shop=shop, item=item, bought=bought, ret=ret, adj=adj)

    def price(self, item, price, size, unit, date, shop="Shop A"):
        self.fill("price-form", item=item, price=price, count="1", size=size, unit=unit, date=date, shop=shop)

    def text(self, selector):
        return self.page.locator(selector).inner_text()

    def saved(self):
        return json.loads(self.page.evaluate("localStorage.getItem('%s')" % STORE) or "null")

    def save(self, selector):
        with self.page.expect_download() as d:
            self.page.locator(selector).click()
        return d.value.suggested_filename, d.value.path().read_bytes().decode("utf8")

    def restore(self, data):
        body = data if isinstance(data, str) else json.dumps(data)
        self.page.locator("#restore").set_input_files(
            {"name": "copy.json", "mimeType": "application/json", "buffer": body.encode("utf8")})

    def test_book_progress_counts_each_list(self):
        self.assertEqual(self.text("#bookProgress"), "0 packs, 0 purchases, 0 prices logged.")
        self.pack("Small bag", "2", "500", "g")
        self.assertEqual(self.text("#bookProgress"), "1 pack, 0 purchases, 0 prices logged.")
        self.buy("Kettle", "2028-02-20", "30")
        self.assertEqual(self.text("#bookProgress"), "1 pack, 1 purchase, 0 prices logged.")

    def test_resume_restores_scroll_after_reload(self):
        self.page.set_viewport_size({"width": 390, "height": 400})
        self.page.evaluate("()=>window.scrollTo(0, 1000000000)")
        self.page.wait_for_timeout(450)
        before = self.page.evaluate("()=>window.scrollY")
        self.assertGreater(before, 100)
        saved = self.page.evaluate("()=>JSON.parse(localStorage.getItem('omn.resume.refundrhino.v1')||'null')")
        self.assertIsNotNone(saved)
        self.assertEqual(saved["schemaVersion"], 1)
        self.assertAlmostEqual(saved["y"], before, delta=60)
        self.page.reload()
        self.page.wait_for_timeout(400)
        restored = self.page.evaluate("()=>({y: window.scrollY, max: document.documentElement.scrollHeight - innerHeight})")
        self.assertGreater(restored["y"], 100)
        self.assertAlmostEqual(restored["y"], min(before, restored["max"]), delta=60)

    def test_no_money_owed_checklist_is_offered(self):
        self.assertEqual(self.page.locator("#owed").count(), 0)

    def test_unit_maths_and_incompatible_units(self):
        self.pack("Small bag", "2", "500", "g")
        self.pack("Big bag", "3", "1", "kg")
        self.pack("Bottle", "4", "2", "L")
        self.pack("Cans", "3", "330", "ml", count="6")
        self.pack("Pound", "5", "1", "lb")
        self.pack("Ounces", "1", "16", "oz")
        self.pack("Eggs", "3", "12", "each")
        out = self.text("#pack-results")
        groups = self.page.locator("#pack-results ol").all_inner_texts()
        self.assertEqual(len(groups), 3)
        weight, volume, each = groups
        self.assertLess(weight.index("Ounces"), weight.index("Big bag"))
        self.assertLess(weight.index("Big bag"), weight.index("Small bag"))
        self.assertIn("0.220 per 100 g", weight)          # 1 / (16 oz = 453.59 g)
        self.assertIn("0.300 per 100 g", weight)
        self.assertIn("1.10 per 100 g", weight)           # 5 / 453.59 g
        self.assertNotIn("Bottle", weight)
        self.assertIn("0.152 per 100 ml", volume)         # 3 / 1980 ml
        self.assertIn("0.200 per 100 ml", volume)
        self.assertIn("0.250 each", each)
        self.assertIn("Add another to compare", out)
        self.assertEqual(out.count("Cheapest"), 2)

    def test_bad_input_is_refused(self):
        self.pack("Nothing", "2", "0", "g")
        self.buy("Lamp", "2028-02-01", "-1")
        self.assertIsNone(self.saved())
        self.assertIn("Check", self.text("#say"))

    def test_date_maths_sorting_and_leap_day(self):
        self.buy("Toaster", "2027-12-30", "90")           # 2028-03-29
        self.buy("Kettle", "2028-02-20", "9", "14")       # 2028-02-29 and 2028-03-05
        self.buy("Chair", "2027-12-15", "30")             # 2028-01-14, gone
        rows = self.page.locator("#deadlines li").all_inner_texts()
        self.assertEqual([r.split("\n")[0] for r in rows],
                         ["Kettle: return", "Kettle: price adjustment", "Toaster: return", "Chair: return"])
        self.assertIn("2028-02-29", rows[0])
        self.assertIn("2 days left", rows[0])
        self.assertIn("2028-03-05", rows[1])
        self.assertIn("7 days left", rows[1])
        self.assertIn("2028-03-29", rows[2])
        self.assertIn("31 days left", rows[2])
        self.assertIn("Ended 44 days ago", rows[3])

    def test_today_and_year_boundary(self):
        self.buy("Scarf", "2028-02-27", "0", "309")
        rows = self.page.locator("#deadlines li").all_inner_texts()
        self.assertEqual(len(rows), 2)
        self.assertIn("Last day today", rows[0])
        self.assertIn("2029-01-01", rows[1])

    def test_ics(self):
        self.buy("Kettle; big, red", "2028-02-20", "9", shop="Shop \\ " + "é" * 60)
        name, ics = self.save("#deadlines li button.ics")
        self.assertTrue(name.endswith(".ics"))
        self.assertNotIn("\n", ics.replace("\r\n", ""))
        self.assertTrue(all(len(line.encode()) <= 75 for line in ics.split("\r\n")))
        flat = ics.replace("\r\n ", "")
        for line in ("BEGIN:VCALENDAR", "VERSION:2.0", "BEGIN:VEVENT", "DTSTART;VALUE=DATE:20280229",
                     "DTEND;VALUE=DATE:20280301", "DTSTAMP:", "UID:", "BEGIN:VALARM", "TRIGGER:-P1D",
                     "END:VCALENDAR", "Kettle\\; big\\, red", "Shop \\\\ é"):
            self.assertIn(line, flat)

    def test_price_book(self):
        self.price("Coffee", "6", "500", "g", "2028-01-05")
        self.price("coffee ", "4", "500", "g", "2028-01-20", shop="Shop B")
        self.price("Coffee", "14", "1", "kg", "2028-02-10", shop="Shop C")
        self.price("Coffee", "5", "500", "g", "2027-11-01")
        out = self.text("#book")
        self.assertEqual(self.page.locator("#book h3").count(), 1)
        self.assertIn("Lowest 0.800 per 100 g (2028-01-20, Shop B)", out)
        self.assertIn("Last 1.40 per 100 g (2028-02-10, Shop C)", out)
        self.assertIn("Typical 1.10 per 100 g", out)      # median of 0.8, 1.0, 1.2, 1.4

    def test_user_text_is_not_markup(self):
        self.pack("<img src=x onerror=alert(1)>", "2", "1", "kg")
        self.assertEqual(self.page.locator("main img").count(), 0)
        self.assertIn("<img", self.text("#pack-results"))

    def test_backup_restore_delete(self):
        self.pack("Bag", "2", "500", "g")
        self.buy("Kettle", "2028-02-20", "9")
        self.price("Coffee", "6", "500", "g", "2028-01-05")
        name, copy = self.save("#export")
        data = json.loads(copy)
        self.assertTrue(name.endswith(".json"))
        self.assertEqual([len(data[k]) for k in ("packs", "buys", "prices")], [1, 1, 1])
        self.page.locator("#wipe").click()
        self.assertIsNone(self.saved())
        self.assertEqual(self.page.locator("#deadlines li").count(), 0)
        self.restore(data)
        self.page.wait_for_selector("#deadlines li")
        self.page.reload()
        self.assertIn("Kettle", self.text("#deadlines"))
        self.assertIn("Coffee", self.text("#book"))
        self.assertIn("Bag", self.text("#pack-results"))
        before = self.saved()
        bad = json.loads(copy)
        bad["buys"][0]["bought"] = "2027-02-29"
        for broken in ("not json", {"schema": 1}, bad, dict(data, app="other"),
                       dict(data, prices=[dict(data["prices"][0], price="6")])):
            self.page.evaluate("document.getElementById('say').textContent = ''")
            self.restore(broken)
            self.page.wait_for_function("() => document.getElementById('say').textContent")
            self.assertIn("Not restored", self.text("#say"))
            self.assertEqual(self.saved(), before)

    def test_delete_one_entry(self):
        self.pack("Bag", "2", "500", "g")
        self.page.locator("#pack-results li button").click()
        self.assertEqual(self.saved()["packs"], [])

    def test_layout_looks_and_no_network(self):
        long = "W" * 80
        self.pack(long, "2", "500", "g")
        self.buy(long, "2028-02-20", "9", "14", shop=long)
        self.price(long, "6", "500", "g", "2028-01-05", shop=long)
        self.page.eval_on_selector_all("details", "els=>els.forEach(e=>e.open=true)")
        for _ in range(2):
            self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390)
            small = self.page.eval_on_selector_all(
                "button,input,select,summary,a.ib",
                "els=>els.map(e=>e.getBoundingClientRect()).filter(r=>r.height&&(r.height<44||r.width<44)).length")
            self.assertEqual(small, 0)
            unlabelled = self.page.eval_on_selector_all(
                "input,select", "els=>els.filter(e=>!e.labels.length).length")
            self.assertEqual(unlabelled, 0)
            self.page.locator("#look").click()
        self.assertEqual([u for u in self.requests if u.startswith("http") and u != self.url], [])
        self.assertEqual(SOURCE.read_text("utf8").count('href="../"'), 1)

    def put(self, raw):
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, raw])
        self.page.reload()

    def unread(self):
        return self.page.evaluate("localStorage.getItem('%s.unread')" % STORE)

    def test_unreadable_data_is_kept_and_told(self):
        bad_record = json.dumps({"app": "refundrhino", "schema": 1, "packs": [{}], "buys": [], "prices": []})
        for raw in ("{not json", bad_record):
            self.put(raw)
            self.assertIn("could not be read", self.text("#say"))
            self.pack("Bag", "2", "500", "g")
            self.assertEqual(self.unread(), raw)
        self.page.locator("#wipe").click()
        self.assertIsNone(self.unread())

    def test_load_cap_is_enforced_when_adding(self):
        self.page.set_default_timeout(30000)
        row = {"name": "", "price": 1, "count": 1, "size": 1, "unit": "g"}
        self.put(json.dumps({"app": "refundrhino", "schema": 1, "packs": [row] * 5000, "buys": [], "prices": []}))
        self.pack("One more", "2", "500", "g")
        self.assertIn("full", self.text("#say"))
        self.assertEqual(len(self.saved()["packs"]), 5000)

    def test_message_is_scrolled_into_view(self):
        self.page.set_viewport_size({"width": 390, "height": 500})
        self.price("", "1", "1", "kg", "2028-01-05")
        self.assertTrue(self.page.evaluate(
            "(r => r.top >= 0 && r.bottom <= innerHeight)(document.getElementById('say').getBoundingClientRect())"))


if __name__ == "__main__":
    unittest.main()
