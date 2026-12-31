"""BreatheBear source page, served as is over a local port, so its own CSP applies. Synthetic data."""
import base64
import functools
import hashlib
import json
import re
import sys
import tempfile
import threading
import unittest
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vendor_inline import expand_source  # noqa: E402  the shared kit style is put in by the build

SOURCE = Path(__file__).resolve().parents[1] / "sources/apps/APPS-APPS-BreatheBear-v0.1.0.html"
STORE = "omn.apps.breathebear.v1"
T0 = 1_800_000_000  # seconds; a synthetic clock start

# Records sound and vibration calls, so no hardware is needed.
SPY = """
window.cues = { tone: 0, buzz: 0 };
navigator.vibrate = () => { window.cues.buzz++; return true; };
window.AudioContext = class {
  constructor() { this.currentTime = 0; this.destination = {}; }
  resume() { return Promise.resolve(); }
  createGain() { return { gain: { setValueAtTime() {}, linearRampToValueAtTime() {} }, connect() {} }; }
  createOscillator() { return { frequency: {}, connect() {}, start() { window.cues.tone++; }, stop() {} }; }
};
"""


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class BreatheBear(unittest.TestCase):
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

    setUpClass = classmethod(setUpClass)

    def setUp(self):
        self.ctx = ctx = self.browser.new_context(viewport={"width": 390, "height": 800}, accept_downloads=True)
        self.addCleanup(ctx.close)
        ctx.add_init_script(SPY)
        self.errors = []
        self.answer = True
        self.asked = []
        self.page = self.open()

    def open(self):
        page = self.ctx.new_page()
        page.set_default_timeout(4000)
        page.clock.install(time=T0)
        page.on("console", lambda m: m.type == "error" and self.errors.append(m.text))
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.on("request", lambda r: r.url.startswith((self.url, "data:", "blob:"))
                or self.errors.append("request " + r.url))
        page.on("dialog", self.dialog)
        page.goto(self.url)
        return page

    def dialog(self, d):
        self.asked.append(d.message)
        d.accept() if self.answer else d.dismiss()

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def click(self, name, page=None):
        (page or self.page).get_by_role("button", name=name, exact=True).click()

    def text(self, ident):
        return self.page.locator("#" + ident).inner_text()

    def freeze(self):
        self.page.clock.pause_at(T0 + 60)

    def run_for(self, seconds):
        self.page.clock.run_for(int(seconds * 1000))

    def saved(self):
        return json.loads(self.page.evaluate("k => localStorage.getItem(k)", STORE))

    def radius(self):
        return float(self.page.locator("#ball").get_attribute("r"))

    def backup(self):
        with self.page.expect_download() as download:
            self.page.locator("#export").click()
        return json.loads(Path(download.value.path()).read_text("utf8"))

    def restore(self, data):
        raw = data if isinstance(data, str) else json.dumps(data)
        self.page.locator("#restore").set_input_files(
            {"name": "synthetic.json", "mimeType": "application/json", "buffer": raw.encode()})

    def session(self, minutes="1"):
        self.page.fill("#minutes", minutes)
        self.click("Start")

    def test_home_link_policy_and_hashes(self):
        text = expand_source(str(SOURCE)).replace("\r\n", "\n")
        self.assertEqual(text.count('href="../"'), 1)
        self.assertIn("default-src 'none'", text)
        self.assertNotIn("innerHTML", text)
        self.assertNotIn("http://", text.replace("http://www.w3.org/2000/svg", ""))
        self.assertNotIn("https:", text)
        for tag, rule in (("script", "script-src"), ("style", "style-src")):
            body = re.search("<%s>(.*?)</%s>" % (tag, tag), text, re.S).group(1)
            digest = base64.b64encode(hashlib.sha256(body.encode()).digest()).decode()
            self.assertIn("%s 'sha256-%s'" % (rule, digest), text)
        self.assertEqual(self.page.title(), "BreatheBear")
        note = self.text("safety").lower()
        for words in ("dizzy", "not medical advice", "driving", "water"):
            self.assertIn(words, note)

    def test_defaults_are_quiet(self):
        self.assertFalse(self.page.is_checked("#tone"))
        self.assertFalse(self.page.is_checked("#buzz"))
        self.freeze()
        self.session()
        self.run_for(9)
        self.assertEqual(self.page.evaluate("window.cues"), {"tone": 0, "buzz": 0})

    def test_tone_and_vibration_when_asked_for(self):
        self.page.check("#tone")
        self.page.check("#buzz")
        self.freeze()
        self.session()
        self.run_for(9)  # box: in, hold, out
        self.assertEqual(self.page.evaluate("window.cues"), {"tone": 3, "buzz": 3})
        self.page.reload()
        self.assertTrue(self.page.is_checked("#tone"))
        self.assertTrue(self.page.is_checked("#buzz"))

    def test_box_cues_and_circle(self):
        self.freeze()
        self.session()
        self.assertEqual((self.text("cue"), self.text("count")), ("Breathe in", "4"))
        small = self.radius()
        self.run_for(2)
        self.assertGreater(self.radius(), small)
        self.run_for(2.5)
        self.assertEqual((self.text("cue"), self.text("count")), ("Hold", "4"))
        self.run_for(4)
        self.assertEqual(self.text("cue"), "Breathe out")
        self.run_for(4)
        self.assertEqual(self.text("cue"), "Hold")
        self.run_for(4)
        self.assertEqual(self.text("cue"), "Breathe in")

    def test_other_patterns(self):
        self.freeze()
        for pattern, steps in (("478", [(1, "Breathe in"), (4, "Hold"), (7, "Breathe out"), (8, "Breathe in")]),
                               ("coherent", [(5, "Breathe out"), (1, "Breathe out"), (5, "Breathe in")])):
            self.page.select_option("#pattern", pattern)
            self.session()
            for wait, cue in steps:
                self.run_for(wait)
                self.assertEqual(self.text("cue"), cue, (pattern, wait))
            self.click("Stop")

    def test_custom_pattern_limits(self):
        self.page.select_option("#pattern", "custom")
        for field, bad in (("#cin", "0"), ("#chold", "21"), ("#cout", ""), ("#chold2", "-1")):
            good = self.page.input_value(field)
            self.page.fill(field, bad)
            self.click("Start")
            self.assertIn("seconds", self.text("msg"), field)
            self.assertTrue(self.page.locator("#stop").is_disabled())
            self.page.fill(field, good)
        for field, value in (("#cin", "2"), ("#chold", "0"), ("#cout", "3"), ("#chold2", "0")):
            self.page.fill(field, value)
        self.freeze()
        self.session()
        self.run_for(2.5)
        self.assertEqual(self.text("cue"), "Breathe out")
        self.run_for(3)
        self.assertEqual(self.text("cue"), "Breathe in")
        self.click("Stop")
        self.page.reload()
        self.assertEqual(self.page.input_value("#pattern"), "custom")
        self.assertEqual(self.page.input_value("#cout"), "3")

    def test_session_progress_meter_tracks_elapsed(self):
        self.freeze()
        meter = self.page.locator("#sessionMeter")
        self.assertFalse(meter.is_visible())
        self.session("1")
        self.run_for(30)
        self.assertTrue(meter.is_visible())
        val = self.page.evaluate("()=>document.getElementById('sessionMeter').value")
        self.assertGreater(val, 40)
        self.assertLess(val, 60)
        self.click("Stop")
        self.assertFalse(meter.is_visible())

    def test_resume_saves_scroll_position(self):
        self.page.set_viewport_size({"width": 390, "height": 400})
        self.page.evaluate("()=>window.scrollTo(0, 1000000000)")
        self.assertGreater(self.page.evaluate("()=>window.scrollY"), 100)
        self.page.evaluate("()=>window.dispatchEvent(new Event('pagehide'))")
        saved = self.page.evaluate("()=>JSON.parse(localStorage.getItem('omn.resume.breathebear.v1')||'null')")
        self.assertIsNotNone(saved)
        self.assertEqual(saved["schemaVersion"], 1)
        self.assertGreater(saved["y"], 100)

    def test_bad_length_is_refused(self):
        for bad in ("0", "61", ""):
            self.session(bad)
            self.assertIn("1 to 60", self.text("msg"))
            self.assertTrue(self.page.locator("#stop").is_disabled())

    def test_clock_not_ticks_decides_the_phase(self):
        self.freeze()
        self.session("5")
        # A backgrounded tab: the clock moves 101 s and no timer runs until the page is seen again.
        self.page.clock.set_system_time(T0 + 60 + 101)
        self.page.evaluate("() => document.dispatchEvent(new Event('visibilitychange'))")
        self.assertEqual((self.text("cue"), self.text("count")), ("Hold", "3"))  # 101 mod 16 = 5
        self.assertEqual(self.text("left"), "3:19 left")

    def test_session_ends_on_time_and_is_logged(self):
        self.freeze()
        self.session()
        self.page.clock.fast_forward("10:00")
        self.assertEqual(self.text("cue"), "Done")
        self.assertTrue(self.page.locator("#stop").is_disabled())
        self.assertEqual(self.saved()["log"], [{"at": (T0 + 60) * 1000, "pattern": "box", "seconds": 60, "done": True}])
        self.assertEqual(self.page.locator("#log li").count(), 1)

    def test_pause_resume_and_stop(self):
        self.freeze()
        self.session()
        self.run_for(5)
        self.click("Pause")
        self.run_for(100)
        self.assertEqual(self.text("left"), "0:55 left")
        self.click("Resume")
        self.run_for(6)
        self.assertEqual(self.text("cue"), "Breathe out")
        self.click("Stop")
        entry = self.saved()["log"][0]
        self.assertEqual((entry["seconds"], entry["done"]), (11, False))
        self.session()
        self.run_for(3)
        self.click("Stop")  # too short to count
        self.assertEqual(len(self.saved()["log"]), 1)

    def test_reduced_motion_keeps_the_countdown(self):
        self.page.emulate_media(reduced_motion="reduce")
        self.freeze()
        self.session()
        still = self.radius()
        self.run_for(2)
        self.assertEqual(self.radius(), still)
        self.assertEqual(self.text("count"), "2")

    def one_session(self, page=None):
        page = page or self.page
        page.clock.pause_at(T0 + 600)
        self.click("Start", page)
        page.clock.run_for(20000)
        self.click("Stop", page)

    def test_backup_restore_delete(self):
        self.one_session()
        copy = self.backup()
        self.assertEqual(copy, self.saved())
        self.click("Delete all")
        self.assertIsNone(self.page.evaluate("k => localStorage.getItem(k)", STORE))
        self.assertEqual(self.page.locator("#log li").count(), 0)
        self.answer = False
        with self.page.expect_event("dialog"):
            self.restore(copy)
        self.assertIn("Replace", self.asked[-1])
        self.assertIsNone(self.page.evaluate("k => localStorage.getItem(k)", STORE))
        self.answer = True
        self.restore(copy)
        self.page.wait_for_selector("#log li")
        self.assertEqual(self.saved(), copy)
        for bad in ("not json", {"app": "other"}, {**copy, "settings": None},
                    {**copy, "log": [{"at": "x", "pattern": "box", "seconds": 1, "done": True}]}):
            self.page.evaluate("() => document.getElementById('msg').textContent = ''")
            self.restore(bad)
            self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('not restored')")
            self.assertEqual(self.saved(), copy)

    def put(self, raw):
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, raw])
        self.page.reload()

    def unread(self):
        return self.page.evaluate("k => localStorage.getItem(k + '.unread')", STORE)

    def test_unreadable_data_is_kept_and_told(self):
        self.put("{not json")
        self.assertIn("could not be read", self.text("msg"))
        self.page.check("#tone")
        self.assertEqual(self.unread(), "{not json")
        self.put("[2]")  # a second bad record must not replace the first copy
        self.page.check("#buzz")
        self.assertEqual(self.unread(), "{not json")
        self.assertEqual(self.page.evaluate("k => localStorage.getItem(k)", STORE), "[2]")
        self.click("Delete all")
        self.assertIsNone(self.unread())

    def test_a_failed_save_is_reported_and_retried(self):
        self.page.evaluate("""() => { window.real = Storage.prototype.setItem;
            Storage.prototype.setItem = () => { throw new Error('full'); }; }""")
        self.one_session()
        self.assertIn("Could not save", self.text("msg"))
        self.assertEqual(len(self.backup()["log"]), 1)
        self.page.evaluate("() => { Storage.prototype.setItem = window.real; }")
        self.page.check("#tone")
        self.assertEqual(len(self.saved()["log"]), 1)

    def test_second_tab_does_not_overwrite(self):
        other = self.open()
        self.one_session(other)
        self.page.check("#tone")
        self.assertEqual(len(self.saved()["log"]), 1)
        self.assertTrue(self.saved()["settings"]["tone"])

    def test_stale_tab_without_a_storage_event(self):
        self.one_session()
        newer = self.saved()
        newer["log"] = newer["log"] * 3
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, json.dumps(newer)])
        self.page.check("#buzz")
        self.assertEqual(len(self.saved()["log"]), 3)

    def test_log_is_capped(self):
        self.page.check("#tone")
        full = self.saved()
        full["log"] = [{"at": n, "pattern": "box", "seconds": 60, "done": True} for n in range(500)]
        self.put(json.dumps(full))
        self.one_session()
        log = self.saved()["log"]
        self.assertEqual((len(log), log[0]["at"], log[-1]["seconds"]), (500, 1, 20))
        self.assertEqual(self.page.locator("#log li").count(), 10)

    def test_fits_narrow_screen_in_light_and_dark(self):
        self.page.select_option("#pattern", "custom")
        for dark in (False, True):
            if dark:
                self.page.locator("#look").click()
            self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390)
            small = self.page.evaluate("""() => [...document.querySelectorAll('button,select,input,.opt')]
                .filter(e => e.type !== 'checkbox' && e.type !== 'file' && e.offsetParent)
                .filter(e => e.getBoundingClientRect().height < 43.5 || e.getBoundingClientRect().width < 43.5)
                .map(e => e.outerHTML.slice(0, 80))""")
            self.assertEqual(small, [])
            unnamed = self.page.evaluate("""() => [...document.querySelectorAll('input,select')]
                .filter(e => !e.labels.length && !e.getAttribute('aria-label')).map(e => e.outerHTML)""")
            self.assertEqual(unnamed, [])

    def test_a_clock_jump_leaves_a_readable_history(self):
        self.freeze()
        self.page.get_by_label("Minutes").fill("5")
        self.click("Start")
        self.page.clock.set_system_time(self.page.evaluate("Date.now()") + 7200000)
        self.click("Stop")
        self.assertLessEqual(self.saved()["log"][-1]["seconds"], 300)

    def test_huff_hamster_listens_and_lets_go_of_the_microphone(self):
        # SPY fakes AudioContext, so the microphone and the analyser are faked here too
        self.page.evaluate("""() => { window.__tracks = [{ readyState: 'live', stop() { this.readyState = 'ended'; } }];
            window.AudioContext = class {
              createAnalyser() { return { getFloatTimeDomainData(b) { b.fill(0.1); } }; }
              createMediaStreamSource() { return { connect() {} }; }
              resume() {} close() {} };
            navigator.mediaDevices.getUserMedia = async () => ({ getTracks: () => window.__tracks }); }""")
        self.click("Listen to my breathing")
        for _ in range(20):
            self.page.wait_for_timeout(100)
            self.page.clock.run_for(200)
        self.assertGreater(self.page.evaluate("Number(document.getElementById('huffLevel').value)"), 0)
        self.click("Stop listening")
        self.assertEqual(self.page.evaluate("window.__tracks.map(t => t.readyState)"), ["ended"])
        note = self.page.locator("#huff").inner_text().lower()
        self.assertIn("not medical", note)
        self.assertIn("never", note)

    def test_huff_hamster_lets_go_if_the_tab_is_hidden_before_the_microphone_arrives(self):
        self.page.evaluate("""() => { window.__tracks = [{ readyState: 'live', stop() { this.readyState = 'ended'; } }];
            navigator.mediaDevices.getUserMedia = () => new Promise(done => window.__give = () => done({ getTracks: () => window.__tracks })); }""")
        self.click("Listen to my breathing")
        self.page.evaluate("""() => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => true });
            document.dispatchEvent(new Event('visibilitychange')); window.__give(); }""")
        self.page.wait_for_function("() => window.__tracks[0].readyState === 'ended'")
        self.assertTrue(self.page.locator("#huffStop").is_disabled())
        self.assertFalse(self.page.locator("#huffStart").is_disabled())

    def test_huff_hamster_says_when_the_microphone_is_refused(self):
        self.page.evaluate("() => { navigator.mediaDevices.getUserMedia = async () => { throw new Error('no'); }; }")
        self.click("Listen to my breathing")
        self.page.wait_for_function("() => document.getElementById('huffSay').textContent.includes('could not')")


if __name__ == "__main__":
    unittest.main()
