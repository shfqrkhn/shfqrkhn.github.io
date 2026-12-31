"""GaugeGoblin, served as is from a temp dir. Synthetic data."""
import base64
import functools
import hashlib
import json
import re
import shutil
import sys
import tempfile
import threading
import unittest
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vendor_inline import expand_source  # noqa: E402  the shared kit style is inlined by the build

SOURCE = Path(__file__).resolve().parents[1] / "sources/apps/APPS-TOOL-GaugeGoblin-v0.1.0.html"
STORE = "omn.tools.gaugegoblin.v1"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class GaugeGoblin(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.mkdtemp()
        cls.addClassCleanup(shutil.rmtree, folder)
        (Path(folder) / "index.html").write_text(expand_source(str(SOURCE)), "utf-8", newline="")
        server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=folder))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.server_close)
        cls.addClassCleanup(server.shutdown)
        cls.url = "http://127.0.0.1:%d/" % server.server_address[1]
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        cls.browser = pw.chromium.launch()
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        context = self.browser.new_context(viewport={"width": 390, "height": 844}, accept_downloads=True)
        self.addCleanup(context.close)
        self.page = context.new_page()
        self.page.set_default_timeout(5000)
        self.problems = []
        self.page.on("console", lambda m: m.type in ("error", "warning") and self.problems.append(m.text))
        self.page.on("pageerror", lambda e: self.problems.append(str(e)))
        self.page.on("request", lambda r: r.url.startswith((self.url, "data:", "blob:"))
                     or self.problems.append("network " + r.url))
        self.page.goto(self.url)
        self.page.evaluate("document.querySelectorAll('details').forEach(d => d.open = true)")

    def tearDown(self):
        self.assertEqual(self.problems, [])

    def fill(self, **values):
        for name, value in values.items():
            self.page.fill("#" + name, str(value))

    def has(self, selector, *parts):
        text = self.page.inner_text(selector)
        for part in parts:
            self.assertIn(part, text)

    def test_static_rules(self):
        html = expand_source(str(SOURCE)).replace("\r\n", "\n")
        self.assertEqual(html.count('href="../"'), 1)
        self.assertIn("default-src 'none'", html)
        for tag in ("script", "style"):
            body = re.search("<%s>(.*?)</%s>" % (tag, tag), html, re.S).group(1)
            digest = base64.b64encode(hashlib.sha256(body.encode()).digest()).decode()
            self.assertIn("%s-src 'sha256-%s'" % (tag, digest), html)
        self.assertNotIn("innerHTML =", html)

    def test_ohm(self):
        self.fill(ohm_v=12, ohm_r=4)
        self.has("#ohm_out", "I = 3 A", "P = 36 W")
        self.fill(ohm_v="", ohm_r=100, ohm_p=4)
        self.has("#ohm_out", "V = 20 V", "I = 0.2 A")
        self.fill(ohm_i=1)
        self.has("#ohm_out", "exactly two")

    def test_area(self):
        self.fill(area_l=4, area_w=3, area_cover=10, area_coats=2, tile_w=30, tile_h=30, area_waste=10)
        self.has("#area_out", "12 m²", "2.4 L", "147 tiles")

    def test_cut_list(self):
        self.fill(cut_stock=2400, cut_blade=3, cut_list="1000 x 2\n390")
        self.has("#cut_out", "1 board", "1000 + 1000 + 390", "left over 1 mm", "Total waste 10 mm")
        self.fill(cut_list="1200 x 2")
        self.has("#cut_out", "2 boards")
        self.fill(cut_list="3000")
        self.has("#cut_out", "longer than the stock")
        self.fill(cut_list="abc")
        self.has("#cut_out", "Line 1")

    def test_cut_list_waste_meter(self):
        self.fill(cut_stock=2400, cut_blade=3, cut_list="1000 x 2\n390")
        meter = self.page.locator("#cut_meter")
        self.assertTrue(meter.is_visible())
        val = self.page.evaluate("()=>document.getElementById('cut_meter').value")
        self.assertAlmostEqual(val, 10 / 2400 * 100, places=3)
        self.fill(cut_list="abc")
        self.assertFalse(meter.is_visible())

    def backup(self):
        with self.page.expect_download() as download:
            self.page.click("#export")
        return json.loads(Path(download.value.path()).read_text("utf-8"))

    def restore(self, data):
        self.page.set_input_files("#restore", {"name": "b.json", "mimeType": "application/json",
                                               "buffer": data.encode()})

    def test_backup_restore_delete(self):
        self.fill(ohm_v=12, ohm_r=4)
        copy = self.backup()
        self.assertEqual(copy["fields"]["ohm_v"], "12")
        self.page.once("dialog", lambda d: d.dismiss())
        self.page.click("#wipe")
        self.assertEqual(self.page.input_value("#ohm_v"), "12")
        self.page.once("dialog", lambda d: d.accept())
        self.page.click("#wipe")
        self.assertEqual(self.page.input_value("#ohm_v"), "")
        self.assertIsNone(self.page.evaluate("localStorage.getItem('%s')" % STORE))
        self.page.once("dialog", lambda d: d.accept())
        self.restore(json.dumps(copy))
        expect(self.page.locator("#ohm_v")).to_have_value("12")
        self.has("#ohm_out", "P = 36 W")
        for bad in ("nonsense", "[]", json.dumps(dict(copy, app="other")),
                    json.dumps(dict(copy, fields={"ohm_v": 5})), json.dumps(dict(copy, checks={"x": True}))):
            self.page.evaluate("document.getElementById('data_out').textContent = ''")
            self.restore(bad)
            expect(self.page.locator("#data_out")).to_contain_text("Not restored")
        self.assertEqual(self.page.input_value("#ohm_v"), "12")

    def test_saved_values_of_removed_parts_are_kept_unchanged(self):
        old = {"app": "gaugegoblin", "schema": 1,
               "fields": {"ohm_v": "12", "cal": "342", "tone_hz": "880", "exp_n": "8", "exp_t": "1/125", "exp_iso": "100",
                          "exp_find": "n", "exp_n2": "4", "exp_t2": "1/500", "exp_iso2": "200", "bike_ring": "50",
                          "bike_cog": "25", "bike_circ": "2105", "bike_rpm": "90", "res_count": "5", "res_1": "brown",
                          "res_2": "black", "res_3": "black", "res_4": "brown", "res_5": "brown"},
               "checks": {"tyres": True, "brakes": False, "wheels": True, "chain": True, "bars": True, "lights": True,
                          "helmet": True, "kit": True}}
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, json.dumps(old)])
        self.page.reload()
        self.assertEqual(self.page.input_value("#ohm_v"), "12")
        self.assertEqual(self.backup(), old)
        self.fill(ohm_r=4)
        new = json.loads(json.dumps(old))
        new["fields"]["ohm_r"] = "4"
        self.assertEqual(json.loads(self.stored()), new)
        self.page.once("dialog", lambda d: d.accept())
        self.page.click("#wipe")
        self.page.once("dialog", lambda d: d.accept())
        self.restore(json.dumps(new))
        expect(self.page.locator("#data_out")).to_contain_text("Restored")
        self.assertEqual(json.loads(self.stored()), new)
        self.assertEqual(self.backup(), new)

    def test_only_the_trade_area_and_cut_list_sums_are_offered(self):
        self.assertEqual(self.page.locator("main summary").all_inner_texts(), ["Electrical and trade sums"])
        source = SOURCE.read_text("utf-8").lower()
        for gone in ("ruler", "compass", "test tone", "lynx", "dingo", "llama", "dalmatian", "exposure", "aperture",
                     "chainring", "resistor", "microphone", "getusermedia", "camera"):
            self.assertNotIn(gone, source, gone)

    def stored(self, key=STORE):
        return self.page.evaluate("k => localStorage.getItem(k)", key)

    def test_other_tab_is_reloaded(self):
        other = self.page.context.new_page()
        other.goto(self.url)
        other.fill("#ohm_v", "12")
        expect(self.page.locator("#ohm_v")).to_have_value("12")
        self.fill(ohm_r=4)
        self.assertEqual(json.loads(self.stored())["fields"], {"ohm_v": "12", "ohm_r": "4"})

    def test_long_cut_list_survives_reload(self):
        pieces = "\n".join(["1234.5mm x 1"] * 500)
        self.fill(cut_list=pieces, ohm_v=12)
        self.page.reload()
        self.assertEqual(self.page.input_value("#cut_list"), pieces)
        self.assertEqual(self.page.input_value("#ohm_v"), "12")
        self.assertEqual(self.page.get_attribute("#cut_list", "maxlength"), "20000")

    def test_unreadable_data_is_kept(self):
        self.page.evaluate("k => localStorage.setItem(k, '{broken')", STORE)
        self.page.reload()
        expect(self.page.locator("#data_out")).to_contain_text("could not be read")
        self.assertEqual(self.stored(STORE + ".unread"), "{broken")
        self.page.once("dialog", lambda d: d.accept())
        self.page.click("#wipe")
        self.assertIsNone(self.stored(STORE + ".unread"))

    def test_thousands_separator(self):
        self.fill(ohm_v="2,400", ohm_r="4,700")
        self.has("#ohm_out", "V = 2400 V", "R = 4700")
        self.fill(ohm_v="2,4", ohm_r="0,125")
        self.has("#ohm_out", "V = 2.4 V", "R = 0.125")

    def test_failed_save_is_reported(self):
        self.page.evaluate("() => { Storage.prototype.setItem = () => { throw new Error('full'); }; }")
        self.fill(ohm_v=12)
        expect(self.page.locator("#data_out")).to_contain_text("Not saved")
        expect(self.page.locator("#data_out")).to_be_in_viewport()

    def test_restore_asks_first(self):
        self.fill(ohm_v=12)
        copy = self.backup()
        self.fill(ohm_v=5)
        asked = []
        self.page.once("dialog", lambda d: (asked.append(d.type), d.dismiss()))
        self.restore(json.dumps(copy))
        expect(self.page.locator("#data_out")).to_contain_text("Not restored")
        self.assertEqual(asked, ["confirm"])
        self.assertEqual(self.page.input_value("#ohm_v"), "5")

    def test_width_targets_labels_and_looks(self):
        self.fill(cut_list="100 x 80", cut_stock=2400, ohm_v="9" * 30, ohm_r=1)
        for _ in range(2):
            self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390)
            self.page.click("#look")
        small = self.page.evaluate("""[...document.querySelectorAll('button,input,select,textarea,summary')]
          .filter(e => e.offsetParent && e.type !== 'file')
          .map(e => (e.type === 'checkbox' ? e.closest('label') : e))
          .filter(e => e.getBoundingClientRect().height < 44).map(e => e.outerHTML)""")
        self.assertEqual(small, [])
        bare = self.page.evaluate("""[...document.querySelectorAll('input,select,textarea')]
          .filter(e => !e.labels.length).map(e => e.id)""")
        self.assertEqual(bare, [])


if __name__ == "__main__":
    unittest.main()
