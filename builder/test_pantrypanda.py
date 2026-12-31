"""PantryPanda source page, served as is over a local port, so its own CSP applies. Synthetic data."""
import base64
import functools
import hashlib
import json
import re
import sys
import tempfile
import threading
import unittest
from datetime import date, datetime, timedelta
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vendor_inline import expand_source  # noqa: E402  the shared kit style is put in by the build

SOURCE = Path(__file__).resolve().parents[1] / "sources/apps/APPS-APPS-PantryPanda-v0.1.0.html"
STORE = "omn.references.pantrypanda.v1"
NOW = datetime(2026, 3, 15, 12, 0)


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class PantryPanda(unittest.TestCase):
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
        self.ctx = ctx = self.browser.new_context(viewport={"width": 390, "height": 800}, accept_downloads=True)
        self.addCleanup(ctx.close)
        self.errors = []
        self.page = page = ctx.new_page()
        page.set_default_timeout(4000)
        page.on("console", lambda m: m.type == "error" and self.errors.append(m.text))
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.on("request", lambda r: r.url.startswith((self.url, "data:", "blob:"))
                or self.errors.append("request " + r.url))
        page.on("dialog", lambda d: d.accept())
        page.clock.set_fixed_time(NOW)
        page.goto(self.url)

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def tab(self, name):
        self.page.get_by_role("button", name=name, exact=True).click()

    def click(self, name):
        self.page.get_by_role("button", name=name, exact=True).click()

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

    def add(self, name, days=None, kind="useby"):
        self.page.fill("#itemName", name)
        self.page.fill("#itemDate", "" if days is None else (NOW.date() + timedelta(days)).isoformat())
        self.page.select_option("#itemKind", kind)
        self.click("Add item")

    def dish(self, name, prep, cook, rest):
        for key, value in (("Name", name), ("Prep", prep), ("Cook", cook), ("Rest", rest)):
            self.page.fill("#dish" + key, str(value))
        self.click("Add dish")

    def msg(self):
        return self.page.locator("#msg").inner_text()

    def names(self):
        return self.page.locator("#pantry b").all_inner_texts()

    def test_pantry_progress_counts_use_soon(self):
        self.page.clock.set_fixed_time(datetime(2026, 3, 15, 12, 0))
        self.assertEqual(self.page.inner_text("#pantryProgress"), "No items yet.")
        self.add("Ham", 2)
        self.assertEqual(self.page.inner_text("#pantryProgress"), "1 item, 1 use soon.")
        self.add("Rice", 30)
        self.assertEqual(self.page.inner_text("#pantryProgress"), "2 items, 1 use soon.")

    def test_resume_restores_scroll_after_reload(self):
        self.page.set_viewport_size({"width": 390, "height": 400})
        self.page.evaluate("()=>window.scrollTo(0, 1000000000)")
        self.page.wait_for_timeout(450)
        before = self.page.evaluate("()=>window.scrollY")
        self.assertGreater(before, 100)
        saved = self.page.evaluate("()=>JSON.parse(localStorage.getItem('omn.resume.pantrypanda.v1')||'null')")
        self.assertIsNotNone(saved)
        self.assertEqual(saved["schemaVersion"], 1)
        self.assertAlmostEqual(saved["y"], before, delta=60)
        self.page.reload()
        self.page.wait_for_timeout(400)
        restored = self.page.evaluate("()=>({y: window.scrollY, max: document.documentElement.scrollHeight - innerHeight})")
        self.assertGreater(restored["y"], 100)
        self.assertAlmostEqual(restored["y"], min(before, restored["max"]), delta=60)

    def test_home_link_and_policy(self):
        text = expand_source(str(SOURCE))
        self.assertNotIn("\r", text)
        self.assertEqual(text.count('href="../"'), 1)
        self.assertIn("default-src 'none'", text)
        for tag in ("script", "style"):
            body = text.split("<%s>" % tag)[1].split("</%s>" % tag)[0]
            digest = base64.b64encode(hashlib.sha256(body.encode()).digest()).decode()
            self.assertIn("%s-src 'sha256-%s'" % (tag, digest), text)
        self.assertNotIn("innerHTML", text.split("<script>")[1])
        self.assertIsNone(re.search(r"seamless|effortless|next level", text, re.I))
        self.assertEqual(self.page.title(), "PantryPanda")

    def test_pantry_soonest_first_with_flags(self):
        self.add("Rice")
        self.add("Yoghurt", 10)
        self.add("<b>Ham</b>", 2)
        self.add("Old milk", -1)
        self.add("Crackers", -5, "best")
        self.assertEqual(self.names(), ["Crackers", "Old milk", "<b>Ham</b>", "Yoghurt", "Rice"])
        rows = self.page.locator("#pantry li").all_inner_texts()
        self.assertIn("check the package", rows[0])
        self.assertIn("do not eat", rows[1])
        self.assertIn("Use soon", rows[2])
        self.assertNotIn("Use soon", rows[3])
        self.page.fill("#soon", "20")
        self.assertIn("Use soon", self.page.locator("#pantry li").nth(3).inner_text())
        self.page.reload()
        self.assertEqual(self.names()[0], "Crackers")
        self.page.get_by_role("button", name="Remove Old milk").click()
        self.assertNotIn("Old milk", self.names())
        self.assertEqual(self.page.evaluate("document.activeElement.getAttribute('aria-label')"), "Remove <b>Ham</b>")

    def test_dates_are_local(self):
        self.page.clock.set_fixed_time(datetime(2026, 3, 15, 0, 5))
        self.add("Eggs", 0)
        self.assertIn("today", self.page.locator("#pantry li").inner_text())

    def test_bad_input_is_refused_and_long_text_is_cut(self):
        self.click("Add item")
        self.assertIn("name", self.msg())
        self.page.evaluate("() => { document.getElementById('itemName').removeAttribute('maxlength'); }")
        self.add("x" * 200)
        self.page.fill("#itemName", "Far")
        self.page.fill("#itemDate", "1900-01-01")
        self.click("Add item")
        self.assertIn("2000", self.msg())
        self.page.fill("#soon", "999")
        self.page.reload()
        self.assertEqual([len(n) for n in self.names()], [60])
        self.assertEqual(self.saved()["soon"], 3)
        self.assertEqual(self.msg(), "")

    def test_shelf_life_notes(self):
        self.tab("Pantry")
        self.page.locator("#notes summary").click()
        text = self.page.locator("#notes").inner_text()
        self.assertIn("Check the package", text)
        self.assertIn("5", text)

    def test_converter(self):
        self.tab("Measures")
        result = self.page.locator("#result")
        self.page.select_option("#ingredient", "flour")
        self.page.fill("#amount", "2")
        self.page.select_option("#from", "cupus")
        self.page.select_option("#to", "g")
        self.assertIn("250 g", result.inner_text())
        self.page.select_option("#ingredient", "water")
        self.page.select_option("#from", "tbsp")
        self.page.select_option("#to", "tsp")
        self.assertIn("6 teaspoons", result.inner_text())
        self.page.fill("#amount", "-1")
        self.assertIn("Enter an amount", result.inner_text())

    def test_small_amounts_are_not_shown_as_nothing(self):
        self.tab("Measures")
        self.page.fill("#amount", "4")
        self.page.select_option("#from", "g")
        self.page.select_option("#to", "kg")
        self.assertIn("0.004 ", self.page.locator("#result").inner_text())

    def test_just_missed_serving_time_across_midnight(self):
        self.page.clock.set_fixed_time(datetime(2026, 3, 16, 0, 5))
        self.tab("Dinner")
        self.page.fill("#serve", "23:45")
        self.dish("Soup", 5, 20, 0)
        first = self.page.locator("#plan li").first.inner_text()
        self.assertIn("yesterday", first)
        self.assertNotIn("in 23 h", first)

    def test_season_by_month_and_hemisphere(self):
        self.tab("Season")
        self.assertEqual(self.page.input_value("#month"), "3")
        produce = self.page.locator("#produce")
        self.page.select_option("#month", "6")
        self.assertIn("Strawberries", produce.inner_text())
        self.page.select_option("#hemisphere", "south")
        self.assertNotIn("Strawberries", produce.inner_text())
        self.page.select_option("#month", "12")
        self.assertIn("Strawberries", produce.inner_text())
        self.page.reload()
        self.tab("Season")
        self.assertEqual(self.page.input_value("#hemisphere"), "south")

    def test_dinner_start_times_from_the_clock(self):
        self.tab("Dinner")
        self.page.fill("#serve", "18:30")
        self.dish("Rice", 5, 20, 5)
        self.dish("Roast", 15, 90, 15)
        rows = self.page.locator("#plan li").all_inner_texts()
        self.assertIn("Roast", rows[0])
        self.assertIn("start at 16:30 today", rows[0])
        self.assertIn("cook at 16:45", rows[0])
        self.assertIn("start at 18:00 today", rows[1])
        self.assertIn("in 4 h 30 min", rows[0])
        self.page.clock.set_fixed_time(datetime(2026, 3, 15, 17, 0))
        self.page.evaluate("() => document.dispatchEvent(new Event('visibilitychange'))")
        self.assertIn("should have started", self.page.locator("#plan li").first.inner_text())
        self.page.clock.set_fixed_time(datetime(2026, 3, 15, 22, 0))
        self.page.reload()
        self.tab("Dinner")
        self.assertIn("start at 16:30 tomorrow", self.page.locator("#plan li").first.inner_text())
        self.page.get_by_role("button", name="Remove Roast").click()
        self.assertEqual(self.page.locator("#plan li").count(), 1)

    def test_dinner_refuses_bad_minutes(self):
        self.tab("Dinner")
        self.dish("Soup", 5, 5000, 0)
        self.assertIn("1440", self.msg())
        self.assertEqual(self.page.locator("#dishes li").count(), 0)

    def test_labels_print_only_the_sheet(self):
        self.tab("Labels")
        self.page.fill("#labelTitle", "Plum jam")
        self.page.fill("#labelNote", "<i>Plums</i>\nSugar")
        self.page.select_option("#labelSize", "card")
        self.click("Add label")
        sheet = self.page.locator("#sheet")
        self.assertIn("Plum jam", sheet.inner_text())
        self.assertIn("<i>Plums</i>", sheet.inner_text())
        self.assertIn(date(2026, 3, 15).isoformat(), sheet.inner_text())
        self.page.evaluate("() => { window.print = () => { window.printed = true; }; }")
        self.click("Print")
        self.assertTrue(self.page.evaluate("window.printed"))
        self.page.emulate_media(media="print")
        self.assertTrue(sheet.is_visible())
        for hidden in ("#labelTitle", "#export", "#restore", ".modes", "#sheet button"):
            self.assertFalse(self.page.locator(hidden).first.is_visible(), hidden)

    def test_print_possum_label_roll_prints_one_small_page_per_label(self):
        self.tab("Labels")
        for title in ("Plum jam", "Rice"):
            self.page.fill("#labelTitle", title)
            self.click("Add label")

        def pages():
            pdf = self.page.pdf(prefer_css_page_size=True)
            return [(round(float(w)), round(float(h))) for w, h in
                    re.findall(rb"/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)", pdf)]

        sheet = pages()
        choose = self.page.get_by_label("Print Possum")
        for value, want in (("50", (142, 85)), ("40", (113, 85))):   # 50 x 30 mm and 40 x 30 mm in points
            choose.select_option(value)
            got = pages()
            self.assertEqual(len(got), 2, value)
            for w, h in got:
                self.assertAlmostEqual(w, want[0], delta=2)
                self.assertAlmostEqual(h, want[1], delta=2)
        choose.select_option("")
        self.assertEqual(pages(), sheet)

    def test_freshness_fortune_teller_shows_official_times(self):
        self.page.locator("#keeping summary").click()
        out = self.page.locator("#keep-out")
        for value, fridge, freezer in (
                ("Ground meat", "1 to 2 days", "2 to 3 months"),
                ("Opened milk", "3 days", "Do not freeze"),
                ("Frozen dinners", "Keep frozen until ready to cook", "3 to 4 months"),
                ("Tomatoes", "Do not refrigerate", "2 months")):
            self.page.select_option("#keep-food", label=value)
            self.assertIn("Fridge: " + fridge, out.inner_text(), value)
            self.assertIn("Freezer: " + freezer, out.inner_text(), value)
        text = self.page.locator("#keeping").inner_text()
        for part in ("Health Canada", "2024-04-11", "for safety", "for quality", "use the shorter"):
            self.assertIn(part, text)
        self.assertEqual(self.page.locator("#keeping a").get_attribute("href"),
                         "https://www.canada.ca/en/health-canada/services/general-food-safety-tips/safe-food-storage.html")
        self.assertIsNone(self.page.evaluate("k => localStorage.getItem(k)", STORE))

    def test_ontario_orchard_oracle_chart(self):
        self.tab("Season")
        produce = self.page.locator("#produce")
        self.page.select_option("#chart", "ontario")
        self.assertFalse(self.page.locator("#hemisphere").is_visible())
        self.page.select_option("#month", "6")
        items = produce.locator("li").all_inner_texts()
        for name in ("Asparagus", "Haskap berries", "Garlic scapes"):
            self.assertIn(name, items)
        self.assertNotIn("Peaches", items)
        self.page.select_option("#month", "3")
        items = produce.locator("li").all_inner_texts()
        self.assertIn("Rhubarb (forced)", items)
        self.assertNotIn("Asparagus", items)
        text = self.page.locator("#tab-season").inner_text()
        for part in ("Foodland Ontario", "Open Government Licence \u2013 Ontario", "2025-08-01", "not a Toronto-only"):
            self.assertIn(part, text)
        copy = self.backup()
        self.assertEqual(copy["chart"], "ontario")
        self.page.reload()
        self.tab("Season")
        self.assertEqual(self.page.input_value("#chart"), "ontario")
        self.click("Delete all")
        self.assertEqual(self.page.input_value("#chart"), "general")
        self.assertTrue(self.page.locator("#hemisphere").is_visible())
        self.restore(copy)
        self.page.wait_for_function("() => document.getElementById('chart').value === 'ontario'")
        self.page.evaluate("() => document.getElementById('msg').textContent = ''")
        self.restore({**copy, "chart": "mars"})
        self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('not restored')")
        self.page.select_option("#chart", "general")
        self.assertNotIn("chart", self.saved())

    def test_backup_restore_delete(self):
        self.add("Beans", 30, "best")
        copy = self.backup()
        self.assertEqual(copy, self.saved())
        self.click("Delete all")
        self.assertIsNone(self.page.evaluate("k => localStorage.getItem(k)", STORE))
        self.assertEqual(self.names(), [])
        self.restore(copy)
        self.page.wait_for_selector("#pantry b")
        self.assertEqual(self.saved(), copy)
        for bad in ("not json", {"app": "other"}, {**copy, "dinner": None},
                    {**copy, "items": [{**copy["items"][0], "date": "2026-02-30"}]},
                    {**copy, "items": [{**copy["items"][0], "name": 5}]}):
            self.page.evaluate("() => document.getElementById('msg').textContent = ''")
            self.restore(bad)
            self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('not restored')")
            self.assertEqual(self.saved(), copy)

    def put(self, raw):
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, raw])
        self.page.reload()

    def unread(self):
        return self.page.evaluate("k => localStorage.getItem(k + '.unread')", STORE)

    def test_first_unreadable_copy_is_kept_and_told(self):
        for raw in ("{not json", "{also not json"):
            self.put(raw)
            self.assertIn("could not be read", self.msg())
            self.add("Oats")
            self.assertEqual(self.unread(), "{not json")
        self.assertEqual(self.page.evaluate("k => localStorage.getItem(k)", STORE), "{also not json")
        self.click("Delete all")
        self.assertIsNone(self.unread())

    def test_a_refused_save_is_said_and_screen_matches_memory(self):
        self.page.evaluate("() => { Storage.prototype.setItem = () => { throw new Error('full'); }; }")
        self.add("Oats")
        self.assertIn("Could not save", self.msg())
        self.assertEqual(self.names(), ["Oats"])
        self.assertEqual([i["name"] for i in self.backup()["items"]], ["Oats"])

    def test_another_tab_is_not_overwritten(self):
        self.add("Oats")
        other = self.saved()
        other["items"][0]["name"] = "From the other tab"
        # Written by this page, so no storage event fires: the save itself must notice.
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, json.dumps(other)])
        self.add("Lentils")
        self.assertIn("another tab", self.msg())
        self.assertEqual(self.saved(), other)
        self.assertEqual(self.names(), ["From the other tab"])
        second = self.ctx.new_page()
        second.goto(self.url)
        self.page.locator("#soon").focus()
        second.fill("#itemName", "Second")
        second.get_by_role("button", name="Add item", exact=True).click()
        self.page.wait_for_function("() => document.getElementById('pantry').textContent.includes('Second')")
        self.assertEqual(self.page.evaluate("document.activeElement.id"), "soon")

    def test_fits_narrow_screen_in_light_and_dark(self):
        self.add("W" * 60, 1)
        self.tab("Dinner")
        self.dish("W" * 60, 1, 1, 1)
        self.tab("Labels")
        self.page.fill("#labelTitle", "W" * 60)
        self.click("Add label")
        for dark in (False, True):
            if dark:
                self.page.locator("#look").click()
            for name in ("Pantry", "Measures", "Season", "Dinner", "Labels"):
                self.tab(name)
                self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390, name)
                small = self.page.evaluate("""() => [...document.querySelectorAll('button,select,input,textarea,summary')]
                    .filter(e => e.type !== 'file' && e.offsetParent)
                    .filter(e => e.getBoundingClientRect().height < 43.5 || e.getBoundingClientRect().width < 43.5)
                    .map(e => e.outerHTML.slice(0, 80))""")
                self.assertEqual(small, [], name)
                unnamed = self.page.evaluate("""() => [...document.querySelectorAll('input,select,textarea')]
                    .filter(e => !e.labels.length && !e.getAttribute('aria-label')).map(e => e.outerHTML)""")
                self.assertEqual(unnamed, [], name)

    def test_allergen_anteater_catches_common_names(self):
        self.tab("Allergens")
        for box in ("gluten", "milk", "egg", "peanut", "treenut", "fish", "crustacean", "mollusc", "vegetarian", "vegan"):
            self.page.check("#diet-" + box)
        cases = {
            "mixed nuts": ["Peanuts", "Tree nuts"],
            "rolled oats, oatmeal, bulgur, farro, durum": ["Gluten"],
            "haddock": ["Fish", "Not vegetarian", "Not vegan"],
            "trout, mackerel": ["Fish"],
            "tuna": ["Fish", "Not vegetarian", "Not vegan"],
            "crab": ["Crustaceans", "Not vegetarian", "Not vegan"],
            "scampi, langoustine": ["Crustaceans"],
            "calamari": ["Molluscs", "Not vegetarian", "Not vegan"],
            "duck": ["Not vegetarian", "Not vegan"],
            "veal, worcestershire": ["Not vegetarian", "Not vegan"],
            "chestnut nougat": ["Tree nuts"],
            "buttermilk, parmesan, mozzarella, custard, lactose": ["Milk", "Not vegan"],
            "shellfish": ["Crustaceans", "Molluscs"],
        }
        for text, wanted in cases.items():
            with self.subTest(text):
                self.page.fill("#dietText", text)
                self.click("Check ingredients")
                said = self.page.locator("#dietOut").inner_text()
                for name in wanted:
                    self.assertIn(name + ": ", said)

    def test_allergen_anteater_knows_official_names(self):
        self.tab("Allergens")
        for box in ("gluten", "milk", "fish", "mollusc", "sesame", "sulphite"):
            self.page.check("#diet-" + box)
        for text, group in (("khorasan flour", "Gluten"), ("kamut", "Gluten"), ("mascarpone", "Milk"), ("quark", "Milk"),
                            ("fromage frais", "Milk"), ("cantal", "Milk"), ("sea bass", "Fish"), ("flounder", "Fish"),
                            ("winkles", "Molluscs"), ("periwinkle", "Molluscs"), ("gingelly oil", "Sesame"),
                            ("sodium metabisulphite", "Sulphites"), ("sodium bisulfite", "Sulphites"),
                            ("preservative: sulphur dioxide", "Sulphites"), ("sulfur dioxide", "Sulphites")):
            self.page.fill("#dietText", text)
            self.click("Check ingredients")
            self.assertIn(group + ": ", self.page.locator("#dietOut").inner_text(), text)

    def test_allergen_anteater_reads_both_spellings_of_egg_white_protein(self):
        self.tab("Allergens")
        self.page.check("#diet-egg")
        for text in ("albumen", "egg-free? dried albumin"):
            self.page.fill("#dietText", text)
            self.click("Check ingredients")
            self.assertIn(text.split()[-1], self.page.locator("#dietOut").inner_text(), text)

    def test_allergen_anteater_flags_listed_words_and_promises_nothing(self):
        self.tab("Allergens")
        self.page.check("#diet-milk")
        self.page.check("#diet-peanut")
        self.page.fill("#dietText", "Plain flour, BUTTER, eggplant, peanuts")
        self.click("Check ingredients")
        said = self.page.locator("#dietOut").inner_text()
        self.assertIn("Milk: butter", said)
        self.assertIn("Peanuts: peanuts", said)
        self.assertNotIn("Egg", said)
        self.page.fill("#dietText", "rice, water")
        self.click("Check ingredients")
        self.assertIn("not a promise", self.page.locator("#dietOut").inner_text())
        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390)


if __name__ == "__main__":
    unittest.main()
