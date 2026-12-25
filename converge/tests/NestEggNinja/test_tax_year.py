"""The retirement planner says when its tax figures are for a past year.
Run after a build: python converge/tests/NestEggNinja/test_tax_year.py"""
import datetime
import functools
import http.server
import json
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
NOTE = "These figures are for the 2026 tax year."


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class TaxYearTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise unittest.SkipTest("playwright not installed")
        cls.srv = http.server.ThreadingHTTPServer(
            ("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT / "site")))
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        page = next((ROOT / "site/apps").glob("*stashsensei*/index.html"))
        cls.url = "http://127.0.0.1:%d/%s#calc/retirement-planner" % (
            cls.srv.server_address[1], page.relative_to(ROOT / "site").as_posix())
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.srv.shutdown()

    def notes_on(self, day):
        ctx = self.browser.new_context()
        ctx.clock.set_fixed_time(datetime.datetime.combine(day, datetime.time(12)))
        page = ctx.new_page()
        page.goto(self.url)
        frame = page.frame_locator("#ff-retire-frame")
        frame.locator("#nf-help").wait_for(timeout=20000)
        note = frame.get_by_text(NOTE)
        shown = note.count() == 1 and note.is_visible()
        ctx.close()
        return shown

    def test_plan_file_keeps_ageing_inputs(self):
        ctx = self.browser.new_context()
        page = ctx.new_page()
        page.goto(self.url)
        page.frame_locator("#ff-retire-frame").locator("#nf-help").wait_for(timeout=20000)
        frame = page.locator("#ff-retire-frame").element_handle().content_frame()
        frame.wait_for_selector("#na-house", state="attached")
        inputs = {"household": 2, "standard": "modest"}
        frame.evaluate("v => localStorage.setItem('nfire_ageing', JSON.stringify(v))", inputs)
        with page.expect_download() as got:
            frame.get_by_role("button", name="Save plan file").first.evaluate("b => b.click()")
        saved = Path(got.value.path()).read_bytes()
        self.assertEqual(json.loads(saved)["data"]["ageing"], inputs)
        frame.evaluate("() => localStorage.removeItem('nfire_ageing')")
        frame.locator("input[type=file]").first.set_input_files(
            files=[{"name": "plan.json", "mimeType": "application/json", "buffer": saved}])
        frame.wait_for_function("() => (localStorage.getItem('nfire_ageing') || '').includes('modest')", timeout=10000)
        frame.wait_for_function("() => document.getElementById('na-house').value === '2'", timeout=10000)
        ctx.close()

    def test_past_tax_year_is_stated(self):
        self.assertTrue(self.notes_on(datetime.date(2027, 1, 15)))

    def test_current_tax_year_is_quiet(self):
        self.assertFalse(self.notes_on(datetime.date(2026, 12, 31)))


if __name__ == "__main__":
    unittest.main()
