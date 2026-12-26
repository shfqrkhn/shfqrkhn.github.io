"""GaugeGoblin, served as is from a temp dir. Synthetic data."""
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

from playwright.sync_api import expect, sync_playwright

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
        shutil.copy(SOURCE, Path(folder) / "index.html")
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
        html = SOURCE.read_text("utf-8")  # universal newlines: LF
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

    def test_exposure(self):
        self.fill(exp_n=8, exp_t="1/125", exp_iso=100, exp_n2=4, exp_iso2=100)
        self.has("#exp_out", "1/500 s")
        self.page.select_option("#exp_find", "n")
        self.fill(exp_t2="1/500", exp_iso2=100)
        self.has("#exp_out", "f/4")
        self.page.select_option("#exp_find", "iso")
        self.fill(exp_n2=8, exp_t2="1/500")
        self.has("#exp_out", "ISO 400")

    def test_bike(self):
        self.fill(bike_ring=50, bike_cog=25, bike_circ=2105, bike_rpm=90)
        self.has("#bike_out", "2.00", "4.21 m", "52.8 gear inches", "22.7 km/h")
        box = self.page.locator("#checks input").first
        box.check()
        self.page.reload()
        self.assertTrue(box.is_checked())
        self.page.evaluate("document.querySelectorAll('details').forEach(d => d.open = true)")
        self.page.click("#checks_clear")
        self.assertFalse(box.is_checked())

    def bands(self, count, *colours):
        self.page.select_option("#res_count", str(count))
        for index, colour in enumerate(colours, 1):
            self.page.select_option("#res_%d" % index, colour)

    def test_resistor(self):
        self.bands(4, "yellow", "violet", "red", "gold")
        self.has("#res_out", "4.7 kΩ", "±5%")
        self.bands(5, "brown", "black", "black", "brown", "brown")
        self.has("#res_out", "1 kΩ", "±1%")
        self.bands(4, "green", "blue", "gold", "silver")
        self.has("#res_out", "5.6 Ω", "±10%")

    def test_ruler(self):
        self.fill(cal=342)
        card = self.page.locator("#card_box").bounding_box()
        self.assertAlmostEqual(card["height"], 342, delta=1)  # 85.60 mm side, upright
        self.has("#cal_out", "4.00 px per mm")
        self.assertGreater(self.page.locator("#ruler line").count(), 50)

    def test_compass(self):
        self.page.click("#compass_start")
        expect(self.page.locator("#compass_out")).to_contain_text("not available")
        self.page.click("#compass_start")
        self.page.evaluate("dispatchEvent(new DeviceOrientationEvent('deviceorientationabsolute',"
                           "{alpha: 270, absolute: true}))")
        self.has("#compass_out", "90°", "E")

    def test_tone(self):
        self.assertEqual(self.page.input_value("#tone_vol"), "10")
        self.assertTrue(self.page.is_disabled("#tone_stop"))
        self.page.click("#tone_start")
        self.has("#tone_out", "Playing 440 Hz")
        self.page.click("#tone_stop")
        self.has("#tone_out", "Stopped")

    def backup(self):
        with self.page.expect_download() as download:
            self.page.click("#export")
        return json.loads(Path(download.value.path()).read_text("utf-8"))

    def restore(self, data):
        self.page.set_input_files("#restore", {"name": "b.json", "mimeType": "application/json",
                                               "buffer": data.encode()})

    def test_backup_restore_delete(self):
        self.fill(ohm_v=12, ohm_r=4)
        self.page.locator("#checks input").first.check()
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
        self.assertTrue(self.page.locator("#checks input").first.is_checked())
        self.has("#ohm_out", "P = 36 W")
        for bad in ("nonsense", "[]", json.dumps(dict(copy, app="other")),
                    json.dumps(dict(copy, fields={"ohm_v": 5})), json.dumps(dict(copy, checks={"x": True}))):
            self.page.evaluate("document.getElementById('data_out').textContent = ''")
            self.restore(bad)
            expect(self.page.locator("#data_out")).to_contain_text("Not restored")
        self.assertEqual(self.page.input_value("#ohm_v"), "12")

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

    def test_slow_shutter_is_decimal(self):
        for seconds, shown in (("0.29", "0.29 s"), ("0.22", "0.22 s"), ("0.05", "1/20 s")):
            self.fill(exp_n=8, exp_t=seconds, exp_iso=100, exp_n2=8, exp_iso2=100)
            self.has("#exp_out", shown)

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

    def fake_microphone(self, later=False):
        """A made-up sound source stands in for the microphone."""
        self.page.evaluate("""later => { window.tracks = [];
            navigator.mediaDevices.getUserMedia = () => new Promise(done => {
              const c = new AudioContext(), o = c.createOscillator(), d = c.createMediaStreamDestination();
              o.connect(d); o.start(); c.resume(); window.tracks.push(...d.stream.getTracks());
              window.give = () => done(d.stream); if (!later) window.give(); }); }""", later)

    def mic_states(self):
        return self.page.evaluate("window.tracks.map(t => t.readyState)")

    def hide(self):
        self.page.evaluate("Object.defineProperty(document, 'hidden', {value: true, configurable: true});"
                           "document.dispatchEvent(new Event('visibilitychange'))")

    def test_din_dingo_starts_only_on_the_button_and_stops(self):
        self.fake_microphone()
        self.assertEqual(self.mic_states(), [])
        self.has("#din", "Din Dingo", "not calibrated", "not a safety")
        self.assertTrue(self.page.is_disabled("#din_stop"))
        self.page.press("#din_start", "Enter")
        self.has("#din_out", "Listening")
        expect(self.page.locator("#din_level")).to_contain_text(re.compile(r"Relative level [1-9]\d* out of 100"))
        self.assertEqual(self.mic_states(), ["live"])
        self.page.press("#din_stop", "Enter")
        self.assertEqual(self.mic_states(), ["ended"])
        self.has("#din_out", "Stopped")
        self.assertEqual(self.page.inner_text("#din_level"), "")

    def test_din_dingo_stops_when_hidden(self):
        self.fake_microphone()
        self.page.click("#din_start")
        self.has("#din_out", "Listening")
        self.hide()
        self.assertEqual(self.mic_states(), ["ended"])
        self.assertTrue(self.page.is_enabled("#din_start"))

    def test_din_dingo_late_permission_is_released(self):
        self.fake_microphone(later=True)
        self.page.click("#din_start")
        self.hide()
        self.page.evaluate("window.give()")
        self.page.wait_for_function("() => window.tracks[0].readyState === 'ended'")
        self.has("#din_out", "Stopped")

    def test_din_dingo_refusal(self):
        self.page.evaluate("() => { navigator.mediaDevices.getUserMedia = () => "
                           "Promise.reject(new DOMException('no', 'NotAllowedError')); }")
        self.page.click("#din_start")
        expect(self.page.locator("#din_out")).to_contain_text("not allowed")
        self.assertTrue(self.page.is_enabled("#din_start"))
        self.assertTrue(self.page.is_disabled("#din_stop"))

    def tilt(self, beta, gamma):
        self.page.evaluate("([b, g]) => window.dispatchEvent(new DeviceOrientationEvent('deviceorientation', {beta: b, gamma: g}))",
                           [beta, gamma])

    def test_level_lynx_asks_on_tap_reads_and_stops(self):
        self.page.evaluate("() => { window.asked = 0; DeviceOrientationEvent.requestPermission = "
                           "() => { window.asked++; return Promise.resolve('granted'); }; }")
        self.has("#lynx", "Level Lynx", "Rough")
        self.tilt(5, 5)
        self.assertEqual((self.page.evaluate("window.asked"), self.page.inner_text("#lynx_read")), (0, ""))
        self.page.press("#lynx_start", "Enter")
        self.tilt(2.4, -3.2)
        self.has("#lynx_read", "Left-right -3.2\u00b0", "front-back 2.4\u00b0")
        self.assertEqual(self.page.evaluate("window.asked"), 1)
        self.tilt(0.3, -0.2)
        self.has("#lynx_read", "Level")
        self.page.press("#lynx_stop", "Enter")
        self.tilt(9, 9)
        self.assertEqual(self.page.inner_text("#lynx_read"), "")
        self.has("#lynx_out", "Stopped")
        self.assertIsNone(self.stored())

    def test_level_lynx_refused_or_silent(self):
        self.page.evaluate("() => { DeviceOrientationEvent.requestPermission = () => Promise.resolve('denied'); }")
        self.page.click("#lynx_start")
        expect(self.page.locator("#lynx_out")).to_contain_text("not allowed")
        self.page.evaluate("() => { delete DeviceOrientationEvent.requestPermission; }")
        self.page.click("#lynx_start")
        expect(self.page.locator("#lynx_out")).to_contain_text("not available")
        self.assertTrue(self.page.is_enabled("#lynx_start"))

    def fake_camera(self, shade="#fff", later=False):
        """A painted canvas stands in for the camera."""
        self.page.evaluate("""([shade, later]) => { window.tracks = []; window.asked = [];
            navigator.mediaDevices.getUserMedia = wanted => new Promise(done => {
              window.asked.push(wanted);
              const c = document.createElement('canvas'); c.width = 64; c.height = 48; const g = c.getContext('2d');
              const paint = () => { g.fillStyle = shade; g.fillRect(0, 0, 64, 48); }; paint(); setInterval(paint, 50);
              const s = c.captureStream(20); window.tracks.push(...s.getTracks());
              window.give = () => done(s); if (!later) window.give(); }); }""", [shade, later])

    def light(self):
        expect(self.page.locator("#llama_read")).to_contain_text("out of 100")
        return int(re.search(r"(\d+) out of 100", self.page.inner_text("#llama_read")).group(1))

    def test_lumen_llama_reads_bright_and_dark_and_stops(self):
        self.fake_camera("#fff")
        self.has("#llama", "Lumen Llama", "Rough", "not lux")
        self.assertEqual(self.page.evaluate("window.asked"), [])
        self.page.press("#llama_start", "Enter")
        self.assertGreaterEqual(self.light(), 90)
        self.page.press("#llama_stop", "Enter")
        self.assertEqual(self.mic_states(), ["ended"])
        self.has("#llama_out", "Stopped")
        self.assertEqual(self.page.inner_text("#llama_read"), "")
        self.assertNotIn("audio", json.dumps(self.page.evaluate("window.asked")))
        self.fake_camera("#000")
        self.page.click("#llama_start")
        self.assertLessEqual(self.light(), 10)
        self.hide()
        self.assertEqual(self.mic_states(), ["ended"])
        self.assertIsNone(self.stored())

    def test_lumen_llama_late_permission_and_refusal(self):
        self.fake_camera(later=True)
        self.page.click("#llama_start")
        self.page.click("#llama_stop")
        self.page.evaluate("window.give()")
        self.page.wait_for_function("() => window.tracks[0].readyState === 'ended'")
        self.page.evaluate("() => { navigator.mediaDevices.getUserMedia = () => "
                           "Promise.reject(new DOMException('no', 'NotAllowedError')); }")
        self.page.click("#llama_start")
        expect(self.page.locator("#llama_out")).to_contain_text("not allowed")
        self.assertTrue(self.page.is_enabled("#llama_start"))
        self.assertTrue(self.page.is_disabled("#llama_stop"))

    def picture(self, width=800, height=400):
        url = self.page.evaluate("([w, h]) => { const c = document.createElement('canvas'); c.width = w; c.height = h;"
                                 "c.getContext('2d').fillRect(0, 0, 9, 9); return c.toDataURL(); }", [width, height])
        self.page.set_input_files("#dot_file", {"name": "beans.png", "mimeType": "image/png",
                                                "buffer": base64.b64decode(url.split(",")[1])})
        expect(self.page.locator("#dot_work")).to_be_visible()

    def test_dot_dalmatian_tap_undo_clear(self):
        self.assertFalse(self.page.locator("#dot_work").is_visible())
        self.has("#dots", "Dot Dalmatian", "count")
        self.picture()
        self.has("#dot_out", "Total: 0")
        canvas = self.page.locator("#dot_canvas")
        canvas.click(position={"x": 30, "y": 30})
        canvas.click(position={"x": 100, "y": 60})
        self.has("#dot_out", "Total: 2")
        red = canvas.evaluate("""c => { const k = c.width / c.getBoundingClientRect().width;
            return Array.from(c.getContext('2d').getImageData(Math.round(31 * k), Math.round(31 * k), 40, 1).data).some(v => v); }""")
        self.assertTrue(red)
        self.page.click("#dot_undo")
        self.has("#dot_out", "Total: 1")
        self.page.click("#dot_clear")
        self.has("#dot_out", "Total: 0")
        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390)
        for name in ("#dot_undo", "#dot_clear", "#din_start", "#din_stop"):
            self.assertGreaterEqual(self.page.locator(name).bounding_box()["height"], 44)
        self.assertIsNone(self.stored())

    def test_dot_dalmatian_keyboard(self):
        self.picture()
        self.page.focus("#dot_canvas")
        for key in ("Enter", "ArrowRight", "ArrowDown", "Space"):
            self.page.keyboard.press(key)
        self.has("#dot_out", "Total: 2")

    def test_dot_dalmatian_says_when_not_a_picture(self):
        self.page.set_input_files("#dot_file", {"name": "a.png", "mimeType": "image/png", "buffer": b"words"})
        expect(self.page.locator("#dot_out")).to_contain_text("could not be opened")
        self.assertFalse(self.page.locator("#dot_work").is_visible())


if __name__ == "__main__":
    unittest.main()
