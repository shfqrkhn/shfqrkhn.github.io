"""NestNewt source page, served as is over a local port, so its own CSP applies. Synthetic data."""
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
from vendor_inline import expand_source  # noqa: E402  the shared stylesheet is put in by the build

SOURCE = Path(__file__).resolve().parents[1] / "sources/apps/APPS-APPS-NestNewt-v0.1.0.html"
STORE = "omn.apps.nestnewt.v1"
TABS = ("Jobs", "Appliances", "Home map", "Collection", "Bins")


CPSC = "https://www.saferproducts.gov/RestWebServices/Recall"

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def day(offset):
    return (date.today() + timedelta(days=offset)).isoformat()


class NestNewt(unittest.TestCase):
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
        self.ctx = ctx = self.browser.new_context(viewport={"width": 390, "height": 800}, accept_downloads=True)
        self.addCleanup(ctx.close)
        self.errors = []
        self.accept = True
        self.page = page = ctx.new_page()
        page.set_default_timeout(4000)
        page.on("console", lambda m: m.type == "error" and self.errors.append(m.text))
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        # the one outside address, and only once a test has tapped for it
        self.asked = False
        page.on("request", lambda r: r.url.startswith((self.url, "data:", "blob:"))
                or (self.asked and r.url.startswith(CPSC + "?"))
                or self.errors.append("request " + r.url))
        page.on("dialog", lambda d: d.accept() if self.accept else d.dismiss())
        page.goto(self.url)

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def click(self, name):
        self.page.get_by_role("button", name=name, exact=True).click()

    def text(self, selector):
        return self.page.locator(selector).inner_text()

    def names(self, list_id):
        return self.page.eval_on_selector_all("#%s-list li b" % list_id, "els => els.map(e => e.textContent)")

    def saved(self):
        return json.loads(self.raw())

    def raw(self):
        return self.page.evaluate("k => localStorage.getItem(k)", STORE)

    def download(self, button):
        with self.page.expect_download() as got:
            self.page.locator(button).click()
        return Path(got.value.path()).read_bytes().decode("utf8")

    def restore(self, data):
        raw = data if isinstance(data, str) else json.dumps(data)
        self.page.locator("#restore").set_input_files(
            {"name": "synthetic.json", "mimeType": "application/json", "buffer": raw.encode()})

    def job(self, name, every="2", unit="weeks", due=None):
        self.click("Jobs")
        self.page.fill("#jobs-name", name)
        self.page.fill("#jobs-every", every)
        self.page.select_option("#jobs-unit", unit)
        self.page.fill("#jobs-due", due or day(0))
        self.click("Add job")

    def appliance(self, name, warranty=""):
        self.click("Appliances")
        self.page.fill("#things-name", name)
        self.page.fill("#things-warranty", warranty)
        self.click("Add appliance")

    def collect(self, name, group="", count="1", note=""):
        self.click("Collection")
        self.page.fill("#coll-name", name)
        self.page.fill("#coll-group", group)
        self.page.fill("#coll-count", count)
        self.page.fill("#coll-note", note)
        self.click("Add to collection")

    def rule(self, item, bin_name):
        self.click("Bins")
        self.page.fill("#bins-item", item)
        self.page.fill("#bins-bin", bin_name)
        self.click("Add rule")

    def test_home_link_policy_and_plain_source(self):
        self.assertNotIn(b"\r", SOURCE.read_bytes())
        text = expand_source(str(SOURCE))
        self.assertEqual(text.count('href="../"'), 1)
        self.assertIn("default-src 'none'", text)
        for tag in ("style", "script"):
            body = re.search(r"<%s>(.*?)</%s>" % (tag, tag), text, re.S)[1]
            pin = base64.b64encode(hashlib.sha256(body.encode()).digest()).decode()
            self.assertIn("%s-src 'sha256-%s'" % (tag, pin), text)
        script = text.split("<script>")[1]
        self.assertNotIn("innerHTML", script)
        self.assertNotIn("KEY", script)
        self.assertEqual(re.findall(r"@(?!media\b|keyframes\b)[A-Za-z]+", text), [])
        self.assertEqual(sorted(set(re.findall(r"https?://(?!www\.w3\.org/2000/svg)[^\s\"']*", text))), [
            "https://recalls-rappels.canada.ca/en/search/site?search_api_fulltext=",
            "https://www.cpsc.gov/search?search_api_fulltext=",
            CPSC + ";",   # the connect-src rule
            CPSC + "?format=json&RecallTitle="])
        self.assertEqual(self.page.title(), "NestNewt")
        self.assertIn("not encrypted", self.text("main"))
        self.assertEqual(self.page.locator("[data-tab]").all_inner_texts(), list(TABS))
        self.assertNotIn("media-src", text)

    def test_jobs_progress_counts_overdue(self):
        self.assertEqual(self.text("#jobsProgress"), "No jobs yet.")
        self.job("Old filters", due=day(-2))
        self.job("Clean gutters", due=day(3))
        self.assertEqual(self.text("#jobsProgress"), "2 jobs, 1 overdue.")

    def test_resume_restores_scroll_after_reload(self):
        self.page.evaluate("()=>window.scrollTo(0, 1000000000)")
        self.page.wait_for_timeout(450)
        before = self.page.evaluate("()=>window.scrollY")
        self.assertGreater(before, 100)
        saved = self.page.evaluate("()=>JSON.parse(localStorage.getItem('omn.resume.nestnewt.v1')||'null')")
        self.assertIsNotNone(saved)
        self.assertEqual(saved["schemaVersion"], 1)
        self.assertAlmostEqual(saved["y"], before, delta=60)
        self.page.reload()
        self.page.wait_for_timeout(400)
        after = self.page.evaluate("()=>window.scrollY")
        self.assertGreater(after, 100)
        self.assertAlmostEqual(after, before, delta=60)

    def test_jobs_overdue_first_and_done(self):
        self.job("Later job", due=day(30))
        self.job("Old job", "3", "weeks", day(-5))
        self.assertEqual(self.names("jobs"), ["Old job", "Later job"])
        self.assertIn("Overdue", self.page.locator("#jobs-list li").first.inner_text())
        self.click("Done: Old job")
        self.assertIn("Done", self.text("#msg"))
        self.page.reload()
        jobs = {j["name"]: j for j in self.saved()["jobs"]}
        self.assertEqual((jobs["Old job"]["due"], jobs["Old job"]["last"]), (day(21), day(0)))
        self.assertEqual(self.names("jobs"), ["Old job", "Later job"])
        self.assertNotIn("Overdue", self.text("#jobs-list"))

    def test_months_stop_at_month_end(self):
        self.page.clock.set_fixed_time("2031-01-31T12:00:00")
        self.page.reload()
        self.job("Filter", "1", "months", "2031-01-31")
        self.click("Done: Filter")
        self.assertEqual(self.saved()["jobs"][0]["due"], "2031-02-28")

    def test_bad_input_is_refused(self):
        self.click("Add job")
        self.assertIn("Fill in", self.text("#msg"))
        self.job("Odd", every="0")
        self.assertIn("Every", self.text("#msg"))
        self.collect("Stamp", count="1.5")
        self.assertIn("Count", self.text("#msg"))
        self.assertIsNone(self.raw())

    def test_calendar_file(self):
        self.click("Jobs")
        self.page.locator("#ics").click()
        self.assertIn("Add a job first", self.text("#msg"))
        name = "Test; smoke, alarm " + "x" * 90
        self.job(name, due="2031-03-31")
        ics = self.download("#ics")
        self.assertTrue(ics.startswith("BEGIN:VCALENDAR\r\n"))
        self.assertTrue(all(len(line.encode()) <= 75 for line in ics.split("\r\n")))
        flat = ics.replace("\r\n ", "")
        self.assertIn("SUMMARY:Test\\; smoke\\, alarm", flat)
        self.assertIn("DTSTART;VALUE=DATE:20310331", flat)
        self.assertIn("DTEND;VALUE=DATE:20310401", flat)
        self.assertNotIn("@", ics)

    def test_appliances_soonest_warranty_first(self):
        self.appliance("No date")
        self.appliance("Far", "2040-01-01")
        self.click("Appliances")
        self.page.fill("#things-model", "M-1")
        self.page.fill("#things-serial", "S-9")
        self.page.fill("#things-bought", "2020-05-01")
        self.page.fill("#things-note", "<b>note</b>")
        self.appliance("Near", "2021-01-01")
        self.assertEqual(self.names("things"), ["Near", "Far", "No date"])
        first = self.page.locator("#things-list li").first.inner_text()
        for part in ("M-1", "S-9", "2020-05-01", "<b>note</b>", "Warranty ended"):
            self.assertIn(part, first)

    def test_home_map_change_and_delete(self):
        self.click("Home map")
        self.page.fill("#map-what", "Water shut-off")
        self.page.fill("#map-where", "Under the sink")
        self.click("Add place")
        self.click("Change: Water shut-off")
        self.assertEqual(self.page.input_value("#map-where"), "Under the sink")
        self.page.fill("#map-where", "By the meter")
        self.click("Save changes")
        self.page.reload()
        self.click("Home map")
        self.assertEqual(self.names("map"), ["Water shut-off"])
        self.assertIn("By the meter", self.text("#map-list"))
        self.accept = False
        self.click("Delete: Water shut-off")
        self.assertEqual(self.names("map"), ["Water shut-off"])
        self.accept = True
        self.click("Delete: Water shut-off")
        self.assertEqual(self.saved()["map"], [])

    def test_collection_and_bins_search(self):
        self.collect("Penny", "coins", "4", "copper")
        self.collect("Blue album", "records")
        self.page.fill("#coll-find", "COPPER")
        self.assertEqual(self.names("coll"), ["Penny"])
        self.assertIn("4", self.text("#coll-list"))
        self.page.fill("#coll-find", "zzz")
        self.assertIn("Nothing matches", self.text("#coll-list"))
        self.rule("Glass jar", "green box")
        self.rule("Pizza box", "food waste")
        self.page.fill("#bins-find", "glass")
        self.assertEqual(self.names("bins"), ["Glass jar"])

    def test_object_member_names_are_plain_words(self):
        for word in ("constructor", "__proto__", "toString"):
            self.collect(word, word, note=word)
            self.rule(word, word)
        self.page.fill("#bins-find", "constructor")
        self.assertEqual(self.names("bins"), ["constructor"])
        self.page.reload()
        self.assertEqual(len(self.saved()["coll"]), 3)
        self.click("Delete all")
        self.restore({"app": "nestnewt", "schema": 1, "jobs": [], "things": [], "map": [], "coll": [],
                      "bins": [{"item": "constructor", "bin": "__proto__", "id": "constructor"}]})
        self.page.wait_for_function("() => document.querySelector('#msg').textContent.includes('restored')")
        self.assertEqual(self.saved()["bins"], [{"item": "constructor", "bin": "__proto__"}])

    def test_backup_restore_delete(self):
        self.job("Gutters")
        copy = json.loads(self.download("#export"))
        self.assertEqual(copy, self.saved())
        self.click("Delete all")
        self.assertIsNone(self.raw())
        self.assertEqual(self.names("jobs"), [])
        self.accept = False
        self.restore(copy)
        self.page.wait_for_function("() => document.querySelector('#restore').value === ''")
        self.page.wait_for_timeout(200)
        self.assertIsNone(self.raw())
        self.accept = True
        self.restore(copy)
        self.page.wait_for_function("() => document.querySelector('#msg').textContent.includes('Copy restored')")
        self.assertEqual(self.saved(), copy)
        job = copy["jobs"][0]
        for bad in ("not json", {"app": "other"}, {**copy, "jobs": None}, {**copy, "jobs": [{**job, "due": "2031-02-30"}]},
                    {**copy, "jobs": [{**job, "unit": "constructor"}]}, {**copy, "bins": [{"item": 5, "bin": "a"}]}):
            self.page.evaluate("() => document.getElementById('msg').textContent = ''")
            self.restore(bad)
            self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('not restored')")
            self.assertEqual(self.saved(), copy)

    def put(self, raw):
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, raw])

    def unread(self):
        return self.page.evaluate("k => localStorage.getItem(k + '.unread')", STORE)

    def test_unreadable_data_is_kept_and_told(self):
        self.put("{not json")
        self.page.reload()
        self.assertIn("could not be read", self.text("#msg"))
        self.rule("Tin", "blue")
        self.assertEqual(self.unread(), "{not json")
        self.put("[also bad")  # a second unreadable record must not push out the first, nor be overwritten
        self.page.reload()
        self.rule("Can", "blue")
        self.assertIn("Could not save", self.text("#msg"))
        self.assertEqual((self.unread(), self.raw()), ("{not json", "[also bad"))
        self.click("Delete all")
        self.assertIsNone(self.unread())

    def test_a_refused_save_is_not_called_saved(self):
        self.page.evaluate("() => { Storage.prototype.setItem = () => { throw new Error('full'); }; }")
        self.rule("Tin", "blue")
        self.assertIn("Could not save", self.text("#msg"))
        self.assertNotIn("added", self.text("#msg"))
        self.assertEqual(self.names("bins"), ["Tin"])
        self.assertEqual(json.loads(self.download("#export"))["bins"][0]["item"], "Tin")

    def test_stale_tab_does_not_overwrite_newer_data(self):
        self.rule("Tin", "blue")
        newer = self.saved()
        newer["bins"].append({"item": "Newer", "bin": "red"})
        self.put(json.dumps(newer))  # same document, so no storage event: as if it had not arrived yet
        self.page.fill("#bins-item", "Mine")
        self.page.fill("#bins-bin", "green")
        self.click("Add rule")
        self.assertIn("another tab", self.text("#msg"))
        self.assertEqual(self.saved(), newer)
        self.assertEqual(self.names("bins"), ["Tin", "Newer"])
        self.assertEqual(self.page.input_value("#bins-item"), "Mine")
        self.click("Add rule")
        self.assertEqual(len(self.saved()["bins"]), 3)

    def test_second_tab_refreshes_and_drops_an_open_change(self):
        self.rule("Tin", "blue")
        self.click("Change: Tin")
        other = self.ctx.new_page()
        other.goto(self.url)
        other.get_by_role("button", name="Bins", exact=True).click()
        other.fill("#bins-item", "Jar")
        other.fill("#bins-bin", "green")
        other.get_by_role("button", name="Add rule", exact=True).click()
        self.page.wait_for_function("() => document.querySelector('#bins-list').textContent.includes('Jar')")
        self.assertEqual(self.page.input_value("#bins-item"), "")
        self.assertIn("another tab", self.text("#msg"))

    def test_full_list_refuses_more(self):
        self.rule("Tin", "blue")
        data = self.saved()
        data["bins"] = [{"item": "x", "bin": "y"}] * 500
        self.put(json.dumps(data))
        self.page.reload()
        self.rule("More", "blue")
        self.assertIn("full", self.text("#msg"))
        self.assertEqual(self.saved(), data)

    def test_message_is_scrolled_into_view(self):
        self.page.set_viewport_size({"width": 390, "height": 500})
        self.click("Delete all")
        self.assertTrue(self.page.evaluate(
            "(r => r.top >= 0 && r.bottom <= innerHeight)(document.getElementById('msg').getBoundingClientRect())"))

    def test_fits_narrow_screen_in_light_and_dark(self):
        self.job("A" * 120)
        self.appliance("B" * 120, "2031-01-01")
        self.collect("C" * 120, "D" * 120)
        self.rule("E" * 120, "F" * 120)
        for dark in (False, True):
            if dark:
                self.page.locator("#look").click()
            for name in TABS:
                self.click(name)
                self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390, name)
                small = self.page.evaluate("""() => [...document.querySelectorAll('button,select,input,a.ib')]
                    .filter(e => e.type !== 'file' && e.offsetParent)
                    .filter(e => e.getBoundingClientRect().height < 43.5 || e.getBoundingClientRect().width < 43.5)
                    .map(e => e.outerHTML.slice(0, 80))""")
                self.assertEqual(small, [], name)
                unnamed = self.page.evaluate("""() => [...document.querySelectorAll('input,select')]
                    .filter(e => !e.labels.length && !e.getAttribute('aria-label')).map(e => e.outerHTML)""")
                self.assertEqual(unnamed, [], name)


    def test_recall_rascal_builds_search_links_only(self):
        self.page.get_by_role("button", name="Appliances", exact=True).click()
        self.assertFalse(self.page.locator("#rHc").is_visible())
        self.page.fill("#things-name", "Acme kettle <b>")
        self.page.fill("#things-model", "K-9 & co")
        self.page.locator("#things-form button[type=submit]").click()
        self.page.get_by_role("button", name="Check recalls for Acme kettle <b>").click()
        self.assertEqual(self.page.input_value("#rMake"), "Acme kettle <b>")
        self.assertEqual(self.page.input_value("#rModel"), "K-9 & co")
        q = "Acme%20kettle%20%3Cb%3E%20K-9%20%26%20co"
        self.assertEqual(self.page.get_attribute("#rHc", "href"),
                         "https://recalls-rappels.canada.ca/en/search/site?search_api_fulltext=" + q)
        self.assertEqual(self.page.get_attribute("#rCpsc", "href"),
                         "https://www.cpsc.gov/search?search_api_fulltext=" + q)
        for link in ("#rHc", "#rCpsc"):
            self.assertEqual(self.page.get_attribute(link, "target"), "_blank")
            self.assertIn("noopener", self.page.get_attribute(link, "rel"))
            self.assertIn("noreferrer", self.page.get_attribute(link, "rel"))
        self.assertIn("not an automatic alert", self.page.locator("#tab-things").inner_text())
        self.page.fill("#rMake", "")
        self.page.fill("#rModel", "")
        self.assertFalse(self.page.locator("#rHc").is_visible())

    def test_recall_check_asks_cpsc_only_after_a_tap(self):
        rows = [{"Title": "Acme <b> kettles recalled", "RecallDate": "2026-05-02T00:00:00",
                 "URL": "https://www.cpsc.gov/Recalls/2026/Acme", "Description": "Model K-9 kettles."},
                {"Title": "Acme toasters recalled", "RecallDate": "2025-01-09T00:00:00",
                 "URL": "https://evil.example/x", "Description": "Model T1."}]
        seen = []
        def answer(route):
            seen.append(route.request.url)
            route.fulfill(json=rows if len(seen) == 1 else [], headers={"access-control-allow-origin": "*"})
        self.page.route(CPSC + "?*", answer)
        self.page.get_by_role("button", name="Appliances", exact=True).click()
        button = self.page.locator("#rCheck")
        self.assertFalse(button.is_visible())
        self.page.fill("#rMake", "Acme")
        self.page.fill("#rModel", "K-9")
        self.assertEqual(seen, [])
        self.assertIn("saferproducts.gov", button.inner_text())
        self.asked = True
        button.click()
        out = self.page.locator("#rFound")
        out.get_by_text("Acme toasters recalled").wait_for()
        self.assertEqual(seen, [CPSC + "?format=json&RecallTitle=Acme"])
        shown = out.inner_text()
        self.assertIn("2026-05-02", shown)
        self.assertIn("mentions K-9", shown)
        self.assertEqual(shown.count("mentions K-9"), 1)
        self.assertEqual(out.locator("b b").count(), 0)
        self.assertEqual(out.get_by_role("link").count(), 1)
        self.assertEqual(out.get_by_role("link").get_attribute("href"), "https://www.cpsc.gov/Recalls/2026/Acme")
        self.page.fill("#rMake", "Zzz")
        self.assertEqual(out.inner_text(), "")
        button.click()
        out.get_by_text("does not mean there is no recall").wait_for()


if __name__ == "__main__":
    unittest.main()
