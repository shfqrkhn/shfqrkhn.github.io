"""RetroReindeer source page, served as is over a local port, so its own CSP applies. Synthetic data."""
import base64
import functools
import hashlib
import io
import json
import math
import re
import shutil
import struct
import sys
import tempfile
import threading
import unittest
import wave
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vendor_inline import expand_source  # noqa: E402

SOURCE = Path(__file__).resolve().parents[1] / "sources/apps/APPS-APPS-RetroReindeer-v0.1.0.html"
STORE = "omn.apps.retroreindeer.v1"
CAP = 0.2
SOUNDS = ("thunder", "doorbell", "fireworks", "traffic", "vacuum")

# Records what the page asks Web Audio to do: gain automation, what reaches the speakers, sources alive.
SPY = """
(() => {
  const a = window.__a = { gain: [], out: [], started: 0, stopped: 0, peaks: [] };
  const make = BaseAudioContext.prototype.createGain;
  BaseAudioContext.prototype.createGain = function () { const g = make.call(this); g.gain.__gain = true; return g; };
  for (const name of ["setValueAtTime", "linearRampToValueAtTime", "setTargetAtTime", "exponentialRampToValueAtTime"]) {
    const real = AudioParam.prototype[name];
    AudioParam.prototype[name] = function (v, t, ...more) {
      if (this.__gain) a.gain.push({ name, v, t });
      return real.call(this, v, t, ...more);
    };
  }
  const value = Object.getOwnPropertyDescriptor(AudioParam.prototype, "value");
  Object.defineProperty(AudioParam.prototype, "value", { get: value.get, configurable: true, set(v) {
    if (this.__gain) a.gain.push({ name: "value", v, t: 0 });
    value.set.call(this, v);
  } });
  const connect = AudioNode.prototype.connect;
  AudioNode.prototype.connect = function (to, ...more) {
    if (to instanceof AudioDestinationNode) a.out.push(this.constructor.name);
    return connect.call(this, to, ...more);
  };
  for (const proto of [OscillatorNode, AudioBufferSourceNode].map(c => c.prototype)) {
    const start = proto.start, stop = proto.stop;
    proto.start = function (...args) {
      a.started++;
      if (this.buffer) a.peaks.push(this.buffer.getChannelData(0).reduce((m, x) => Math.max(m, Math.abs(x)), 0));
      return start.apply(this, args);
    };
    proto.stop = function (...args) { a.stopped++; return stop.apply(this, args); };
  }
})();
"""


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class RetroReindeer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        shutil.copy(SOURCE, Path(temp.name) / "index.html")
        server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=temp.name))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.server_close)
        cls.addClassCleanup(server.shutdown)
        cls.url = "http://127.0.0.1:%d/" % server.server_address[1]
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        cls.browser = pw.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        self.ctx = ctx = self.browser.new_context(viewport={"width": 360, "height": 800}, accept_downloads=True,
                                                  permissions=["microphone"])
        self.addCleanup(ctx.close)
        ctx.add_init_script(SPY)
        self.errors = []
        self.accept = True
        self.page = ctx.new_page()
        page = self.page
        page.set_default_timeout(4000)
        page.on("console", lambda m: m.type == "error" and self.errors.append(m.text))
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.on("request", lambda r: r.url.startswith((self.url, "data:", "blob:"))
                or self.errors.append("request " + r.url))
        page.on("dialog", lambda d: d.accept() if self.accept else d.dismiss())
        page.clock.install()
        page.goto(self.url)

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def press(self, ident):
        self.page.locator("#" + ident).click()

    def audio(self):
        return self.page.evaluate("window.__a")

    def alive(self):
        a = self.audio()
        return a["started"] - a["stopped"]

    def text(self, ident):
        return self.page.locator("#" + ident).inner_text()

    def saved(self):
        return json.loads(self.page.evaluate("k => localStorage.getItem(k)", STORE))

    def assert_safe(self):
        a = self.audio()
        self.assertTrue(a["gain"])
        for step in a["gain"]:
            self.assertGreaterEqual(step["v"], 0, step)
            self.assertLessEqual(step["v"], CAP + 1e-9, step)
            self.assertIn(step["name"], ("setValueAtTime", "linearRampToValueAtTime"))
        self.assertEqual(set(a["out"]), {"GainNode"})
        self.assertTrue(all(p <= 1.0001 for p in a["peaks"]), a["peaks"])

    def assert_ramps(self, start, stop):
        """Each sound starts at silence and rises over time; Stop falls to silence over time."""
        a, b = self.audio()["gain"][start:start + 2]
        self.assertEqual((a["name"], a["v"], b["name"]), ("setValueAtTime", 0, "linearRampToValueAtTime"))
        self.assertGreaterEqual(b["t"] - a["t"], 0.5)
        c, d = self.audio()["gain"][stop - 2:stop]
        self.assertEqual((d["name"], d["v"]), ("linearRampToValueAtTime", 0))
        self.assertGreaterEqual(d["t"] - c["t"], 0.2)

    def test_home_link_policy_and_source_rules(self):
        text = SOURCE.read_bytes().decode("utf8").replace("\r\n", "\n")
        self.assertEqual(text.count('href="../"'), 1)
        self.assertIn("default-src 'none'", text)
        for tag in ("script", "style"):
            body = text.split("<%s>" % tag)[1].split("</%s>" % tag)[0]
            digest = base64.b64encode(hashlib.sha256(body.encode()).digest()).decode()
            self.assertIn("%s-src 'sha256-%s'" % (tag, digest), text)
        self.assertNotIn("innerHTML", text)
        self.assertLessEqual(set(re.findall(r"@[A-Za-z]+", text)), {"@media", "@keyframes"})
        self.assertIsNone(re.search(r"\b\d{1,2}:\d\d\b", text))
        self.assertIsNone(re.search(r"fetch\(|XMLHttpRequest|<audio", text))
        self.assertEqual(self.page.title(), "RetroReindeer")

    def test_nothing_plays_without_a_tap(self):
        self.page.clock.run_for(5000)
        self.assertEqual((self.audio()["started"], self.audio()["gain"]), (0, []))
        self.assertTrue(self.page.locator("#stopall").is_hidden())

    def test_warnings_are_shown(self):
        body = self.page.locator("main").inner_text().lower()
        for words in ("headphones", "epilepsy", "seizures", "doctor", "not medical advice",
                      "hearing professional", "stress", "vet"):
            self.assertIn(words, body)

    def test_every_sound_is_capped_ramped_and_stops(self):
        starts = [("bstart", "bstop"), ("rstart", "rstop"), ("hstart", "hstop"), ("pstart", "pstop")]
        for start, stop in starts:
            first = len(self.audio()["gain"])
            self.press(start)
            self.assertGreater(self.alive(), 0, start)
            self.assertTrue(self.page.locator("#stopall").is_visible(), start)
            self.page.clock.run_for(2000)
            self.press(stop)
            self.assertEqual(self.alive(), 0, stop)
            self.assertTrue(self.page.locator("#stopall").is_hidden(), stop)
            self.assert_ramps(first, len(self.audio()["gain"]))
        self.assert_safe()

    def test_loudest_settings_stay_under_the_cap(self):
        self.page.fill("#bvol", "100")
        self.press("bstart")
        self.page.fill("#bvol", "100")
        self.press("stopall")
        self.page.fill("#rvol", "100")
        self.press("rstart")
        self.press("stopall")
        self.press("pstart")
        for _ in range(12):
            if self.page.locator("#louder").is_enabled():
                self.press("louder")
        self.assertIn("8 of 8", self.text("plevel"))
        self.assert_safe()
        self.assertAlmostEqual(max(s["v"] for s in self.audio()["gain"]), CAP)

    def test_every_pet_sound_is_made_on_the_device(self):
        for sound in SOUNDS:
            self.page.select_option("#psound", sound)
            self.press("pstart")
            self.press("pstop")
        peaks = self.audio()["peaks"]
        self.assertEqual(len(peaks), len(SOUNDS))
        self.assertTrue(all(0.9 < p <= 1.0001 for p in peaks), peaks)

    def test_pet_sound_starts_low_every_time_and_is_logged(self):
        self.press("pstart")
        self.assertIn("1 of 8", self.text("plevel"))
        self.assertLess(max(s["v"] for s in self.audio()["gain"]), 0.005)
        self.press("louder")
        self.press("louder")
        self.press("quieter")
        self.assertIn("2 of 8", self.text("plevel"))
        self.press("pstop")
        self.assertEqual([(e["sound"], e["top"]) for e in self.saved()["pet"]], [("thunder", 3)])
        self.press("pstart")
        self.assertIn("1 of 8", self.text("plevel"))
        self.press("pstop")

    def test_pet_timer_stops_by_itself(self):
        self.page.select_option("#pmin", "1")
        self.press("pstart")
        self.page.clock.run_for(30000)
        self.assertIn("30 s left", self.text("pleft"))
        self.assertEqual(self.alive(), 1)
        self.page.clock.run_for(31000)
        self.assertEqual(self.alive(), 0)
        self.assertIn("stopped", self.text("msg"))
        self.assertEqual(self.audio()["gain"][-1]["v"], 0)
        self.assertEqual(len(self.saved()["pet"]), 1)

    def test_other_tones_also_stop_by_themselves(self):
        self.press("rstart")
        self.page.clock.run_for(61000)
        self.assertEqual(self.alive(), 0)
        self.press("bstart")
        self.page.clock.run_for(31 * 60000)
        self.assertEqual(self.alive(), 0)

    def test_only_one_sound_at_a_time(self):
        self.press("bstart")
        self.press("pstart")
        self.assertEqual(self.alive(), 1)
        self.press("stopall")
        self.assertEqual(self.alive(), 0)

    def test_hidden_page_and_escape_stop_the_sound(self):
        self.press("bstart")
        self.page.keyboard.press("Escape")
        self.assertEqual(self.alive(), 0)
        self.press("pstart")
        self.page.evaluate("""() => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => true });
            document.dispatchEvent(new Event('visibilitychange')); }""")
        self.assertEqual(self.alive(), 0)

    def test_hearing_check_climbs_from_very_quiet(self):
        self.press("hstart")
        self.assertLess(self.audio()["gain"][1]["v"], 0.001)
        self.page.clock.run_for(3100)
        self.press("heard")
        self.assertEqual(self.alive(), 0)
        self.assertEqual(self.saved()["hearing"]["left"]["250"], 3)
        self.assertTrue(self.page.locator("#heard").is_disabled())
        self.press("hstart")  # 500 Hz, never heard
        self.page.clock.run_for(20000)
        self.assertEqual(self.alive(), 0)
        self.assertEqual(self.saved()["hearing"]["left"]["500"], 0)
        self.assertIn("not heard", self.text("results"))
        self.assert_safe()

    def test_pitch_finder_saves_the_pitch(self):
        self.page.fill("#pitch", "1000")
        self.assertIn("12000 Hz", self.text("hz"))
        self.press("lower")
        self.press("rsave")
        self.assertTrue(11000 < self.saved()["ring"] < 12000)
        self.page.reload()
        self.assertIn(str(self.saved()["ring"]), self.text("ring"))

    def test_scenes_move_unless_less_motion_is_asked(self):
        shot = lambda: self.page.evaluate("document.getElementById('art').toDataURL()")
        for scene in ("waves", "bubbles", "snow"):
            self.page.select_option("#scene", scene)
            self.press("sstart")
            first = shot()
            self.page.clock.run_for(2000)
            self.assertNotEqual(shot(), first, scene)
            self.press("sstop")
            first = shot()
            self.page.clock.run_for(2000)
            self.assertEqual(shot(), first, scene)
        self.page.emulate_media(reduced_motion="reduce")
        self.press("sstart")
        first = shot()
        self.page.clock.run_for(2000)
        self.assertEqual(shot(), first)
        self.assertIn("less motion", self.text("snote"))

    def test_keyboard_starts_and_stops(self):
        self.page.locator("#bstart").focus()
        self.page.keyboard.press("Enter")
        self.assertEqual(self.alive(), 2)
        self.page.locator("#bstop").focus()
        self.page.keyboard.press("Space")
        self.assertEqual(self.alive(), 0)

    def test_copy_restore_delete_and_unreadable_data(self):
        self.page.fill("#carrier", "300")
        with self.page.expect_download() as download:
            self.press("export")
        copy = json.loads(Path(download.value.path()).read_bytes())
        self.assertEqual(copy, self.saved())
        self.press("wipe")
        self.assertIsNone(self.page.evaluate("k => localStorage.getItem(k)", STORE))
        put = lambda data: self.page.locator("#restore").set_input_files(
            files=[{"name": "c.json", "mimeType": "application/json", "buffer": data.encode()}])
        put(json.dumps(copy))
        self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('restored')")
        self.assertEqual(self.page.input_value("#carrier"), "300")
        put('{"app":"other"}')
        self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('not restored')")
        self.assertEqual(self.saved(), copy)
        self.page.evaluate("k => localStorage.setItem(k, '{bad')", STORE)
        self.page.reload()
        self.assertEqual(self.page.evaluate("k => localStorage.getItem(k + '.unread')", STORE), "{bad")

    def test_fits_narrow_screen_in_light_and_dark(self):
        self.press("pstart")
        for dark in (False, True):
            if dark:
                self.press("look")
            self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 360, dark)
            small = self.page.evaluate("""() => [...document.querySelectorAll('button,select,input,a.ib')]
                .filter(e => e.getClientRects().length)
                .filter(e => e.getBoundingClientRect().height < 43.5 || e.getBoundingClientRect().width < 43.5)
                .map(e => e.outerHTML.slice(0, 80))""")
            self.assertEqual(small, [], dark)
            unnamed = self.page.evaluate("""() => [...document.querySelectorAll('input,select,canvas')]
                .filter(e => !(e.labels && e.labels.length) && !e.getAttribute('aria-label')).map(e => e.outerHTML)""")
            self.assertEqual(unnamed, [], dark)


    def wav(self, seconds=2):
        buf = io.BytesIO()
        with wave.open(buf, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(8000)
            w.writeframes(b"".join(struct.pack("<h", int(20000 * math.sin(i * 0.4))) for i in range(8000 * seconds)))
        return {"name": "tune.wav", "mimeType": "audio/wav", "buffer": buf.getvalue()}

    def shot(self):
        return self.page.evaluate("document.getElementById('art').toDataURL()")

    def test_boogie_bars_move_to_your_own_file_and_stop(self):
        self.page.locator("#vfile").set_input_files(self.wav(30))
        self.page.wait_for_function("() => document.getElementById('vnote').textContent.includes('tune.wav')")
        self.assertEqual(self.alive(), 1)
        first = self.shot()
        for _ in range(20):
            self.page.wait_for_timeout(100)
            self.page.clock.run_for(100)
        self.assertNotEqual(self.shot(), first)
        self.assert_safe()
        self.press("stopall")
        self.assertEqual(self.alive(), 0)
        self.assertEqual(self.text("vnote"), "")
        self.assertIsNone(self.page.evaluate("k => localStorage.getItem(k)", STORE))
        self.assertIn("radio", self.page.locator("main").inner_text().lower())

    def test_boogie_bars_refuse_a_file_that_is_not_sound(self):
        self.page.locator("#vfile").set_input_files({"name": "x.mp3", "mimeType": "audio/mpeg", "buffer": b"not sound"})
        self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('could not be played')")
        self.assertEqual(self.alive(), 0)
        self.errors[:] = [e for e in self.errors if "decode" not in e.lower()]

    def test_boogie_bars_microphone_is_never_played_and_is_released(self):
        self.page.evaluate("""() => { const real = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
            navigator.mediaDevices.getUserMedia = c => real(c).then(s => (window.__mic = s)); }""")
        for stop in ("vstop", "stopall", "escape", "bstart"):
            self.page.evaluate("window.__mic = null")
            self.press("vmic")
            self.page.wait_for_function("() => window.__mic && document.getElementById('vnote').textContent.includes('Listening')")
            self.assertTrue(self.page.locator("#stopall").is_visible())
            if stop == "escape":
                self.page.keyboard.press("Escape")
            else:
                self.press(stop)
            self.assertEqual(self.page.evaluate("window.__mic.getTracks()[0].readyState"), "ended", stop)
        self.assertEqual(self.audio()["out"].count("MediaStreamAudioSourceNode"), 0)

    def test_boogie_bars_say_when_the_microphone_is_refused(self):
        self.page.evaluate("() => { navigator.mediaDevices.getUserMedia = () => Promise.reject(new Error('no')); }")
        self.press("vmic")
        self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('microphone')")
        self.assertTrue(self.page.locator("#stopall").is_hidden())

    def test_boogie_bars_stay_still_when_less_motion_is_asked(self):
        self.page.emulate_media(reduced_motion="reduce")
        self.press("vmic")
        self.assertIn("less motion", self.text("vnote"))
        self.page.locator("#vfile").set_input_files(self.wav(30))
        self.page.wait_for_function("() => document.getElementById('vnote').textContent.includes('tune.wav')")
        first = self.shot()
        self.page.wait_for_timeout(300)
        self.page.clock.run_for(1000)
        self.assertEqual(self.shot(), first)

    def test_static_safari_links_open_only_on_a_click(self):
        links = self.page.locator("#safari a")
        self.assertGreaterEqual(links.count(), 4)
        for i in range(links.count()):
            a = links.nth(i)
            self.assertTrue(a.get_attribute("href").startswith("https://archive.org/details/"))
            self.assertEqual((a.get_attribute("target"), a.get_attribute("rel")), ("_blank", "noopener noreferrer"))
            self.assertGreaterEqual(a.bounding_box()["height"], 43.5)
        words = self.page.locator("#safari").inner_text()
        self.assertIn("CC0", words)
        self.assertIn("Public Domain Mark", words)


class MellowMuffleScenes(unittest.TestCase):
    """Drifting Daydreams on the MellowMuffle source page. Radio requests are refused: nothing here needs them."""
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        source = SOURCE.parent / "APPS-LIFE-MellowMuffle-v0.3.1.html"
        (Path(temp.name) / "index.html").write_text(expand_source(str(source)), "utf8", newline="")
        server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=temp.name))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.server_close)
        cls.addClassCleanup(server.shutdown)
        cls.url = "http://127.0.0.1:%d/" % server.server_address[1]
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        cls.browser = pw.chromium.launch()
        cls.addClassCleanup(cls.browser.close)

    def open(self, motion):
        ctx = self.browser.new_context(viewport={"width": 390, "height": 800}, reduced_motion=motion)
        self.addCleanup(ctx.close)
        ctx.route(lambda u: not u.startswith((self.url, "data:")), lambda route: route.abort())
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.addCleanup(lambda: self.assertEqual(errors, []))
        page.goto(self.url)
        return page

    FRAME = "() => document.getElementById('scene').toDataURL()"

    def test_scenes_move_only_while_open(self):
        page = self.open("no-preference")
        self.assertFalse(page.locator("#scene").is_visible())
        page.get_by_text("Drifting Daydreams").press("Enter")
        for name in ("sea", "stars", "rain"):
            page.get_by_label("Scene", exact=True).select_option(name)
            first = page.evaluate(self.FRAME)
            page.wait_for_function("f => document.getElementById('scene').toDataURL() !== f", arg=first)
        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 390)
        self.assertGreaterEqual(page.get_by_label("Scene", exact=True).bounding_box()["height"], 44)
        page.get_by_text("Drifting Daydreams").press("Enter")
        page.wait_for_timeout(200)
        held = page.evaluate(self.FRAME)
        page.wait_for_timeout(300)
        self.assertEqual(page.evaluate(self.FRAME), held)

    def test_reduced_motion_gets_a_still_picture(self):
        page = self.open("reduce")
        page.get_by_text("Drifting Daydreams").click()
        expect(page.locator("#scene-note")).to_contain_text("still picture")
        first = page.evaluate(self.FRAME)
        page.wait_for_timeout(300)
        self.assertEqual(page.evaluate(self.FRAME), first)
        self.assertNotEqual(first, page.evaluate("() => { const c = document.createElement('canvas'); c.width = 640; c.height = 240; return c.toDataURL(); }"))


if __name__ == "__main__":
    unittest.main()
