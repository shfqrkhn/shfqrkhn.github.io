"""RiffReady practice extras: falling notes, singing, alphaTex editor, audio loop, timed page turns.
The source page is served with its build markers expanded. Synthetic data; the microphone and MIDI input are stubs."""
import functools
import io
import math
import struct
import sys
import tempfile
import threading
import time
import unittest
import wave
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

BUILDER = Path(__file__).resolve().parent
sys.path.insert(0, str(BUILDER))
from vendor_inline import expand_source  # noqa: E402

SOURCE = BUILDER.parent / "sources/apps/APPS-EDUC-RiffReady-v0.3.0.html"

STUBS = """
window.__micCalls = 0; window.__midiCalls = 0; window.__hz = 261.63;
navigator.mediaDevices.getUserMedia = async () => {
  window.__micCalls++;
  const c = new AudioContext(), o = c.createOscillator(), g = c.createGain(), d = c.createMediaStreamDestination();
  o.frequency.value = window.__hz; o.connect(g); g.connect(d); o.start(); window.__mic = {o, g, c};
  return d.stream;
};
const input = {name: 'Stub keys', onmidimessage: null};
window.__midi = input;
navigator.requestMIDIAccess = async () => { window.__midiCalls++; return {inputs: new Map([['1', input]]), onstatechange: null}; };
"""


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class Practice(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        Path(folder.name, "index.html").write_text(expand_source(str(SOURCE)), "utf-8", newline="")
        server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=folder.name))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.server_close)
        cls.addClassCleanup(server.shutdown)
        cls.url = "http://127.0.0.1:%d/index.html" % server.server_address[1]
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        cls.browser = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        context = self.browser.new_context(viewport={"width": 390, "height": 844}, accept_downloads=True)
        self.addCleanup(context.close)
        context.add_init_script(STUBS)
        self.page = context.new_page()
        self.page.set_default_timeout(15000)
        self.errors, self.requests = [], []
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.on("console", lambda m: m.type == "error" and self.errors.append(m.text))
        self.page.on("request", lambda r: self.requests.append(r.url))

    def tearDown(self):
        self.assertEqual(self.errors, [])
        outside = [u for u in self.requests if not u.startswith((self.url.rsplit("/", 1)[0], "blob:", "data:"))]
        self.assertEqual(outside, [])

    def js(self, code, arg=None):
        return self.page.evaluate(code, arg)

    def open(self, section, query=""):
        self.page.goto(self.url + query + "#tools")
        if not self.js("id => document.getElementById(id).open", section):
            self.page.click("#%s > summary" % section)

    def layout_ok(self, section):
        self.assertLessEqual(self.js("document.documentElement.scrollWidth"), 390)
        small = self.js("""id => [...document.querySelectorAll('#' + id + ' :is(button, select, input, textarea, summary)')]
            .filter(e => e.offsetParent && e.type !== 'checkbox' && (e.offsetHeight < 43 || e.offsetWidth < 43))
            .map(e => e.outerHTML.slice(0, 90))""", section)
        self.assertEqual(small, [])

    def wait(self, code, arg=None):
        self.page.wait_for_function(code, arg=arg)

    def text(self, selector):
        return self.page.inner_text(selector)

    # Plinky Plummet: falling notes that wait
    def test_falling_notes_wait_and_review(self):
        self.open("plummet")
        self.page.select_option("#pp-tune", "mary")
        self.page.click("#pp-start")
        self.assertIn("E4", self.text("#pp-next"))
        self.assertIn("finger 3", self.text("#pp-next"))
        self.page.click('#pp-keys button[data-midi="60"]')    # wrong: the song waits
        self.assertIn("E4", self.text("#pp-next"))
        for midi in [64, 62, 60, 62, 64, 64, 64, 62, 62, 62, 64, 67, 67]:
            self.page.click('#pp-keys button[data-midi="%d"]' % midi)
        self.assertIn("13 notes", self.text("#pp-review"))
        self.assertIn("1 wrong", self.text("#pp-review"))
        self.assertIn("E4", self.text("#pp-review"))
        self.assertEqual(self.js("window.__micCalls + window.__midiCalls"), 0)
        self.layout_ok("plummet")

    def test_falling_notes_left_hand_by_midi(self):
        self.open("plummet")
        self.page.select_option("#pp-tune", "twinkle")
        self.page.select_option("#pp-hand", "left")
        self.page.click("#pp-start")
        self.assertIn("C3", self.text("#pp-next"))
        self.assertIn("finger 5", self.text("#pp-next"))
        self.page.click("#pp-midi")
        self.wait("() => !!window.__midi.onmidimessage")
        self.js("window.__midi.onmidimessage({data: [0x90, 48, 80]})")
        self.js("window.__midi.onmidimessage({data: [0x80, 48, 0]})")
        self.assertIn("2 of 8", self.text("#pp-count"))

    def test_falling_notes_by_microphone_only_after_tap(self):
        self.open("plummet")
        self.page.select_option("#pp-tune", "twinkle")
        self.page.click("#pp-start")
        self.assertEqual(self.js("window.__micCalls"), 0)
        self.page.click("#pp-mic")
        self.wait("() => document.getElementById('pp-count').textContent.includes('2 of 14')")
        self.page.wait_for_timeout(600)
        self.assertIn("2 of 14", self.text("#pp-count"))     # a held note counts once
        self.js("window.__mic.g.gain.value = 0")
        self.page.wait_for_timeout(500)
        self.js("window.__mic.g.gain.value = 1")
        self.wait("() => document.getElementById('pp-count').textContent.includes('3 of 14')")
        self.page.click("#pp-mic")
        self.assertIn("Use microphone", self.text("#pp-mic"))

    # Warble Warden: singing
    def test_singing_feedback(self):
        self.open("warble")
        self.page.select_option("#ww-note", "60")
        self.assertEqual(self.js("window.__micCalls"), 0)
        self.page.click("#ww-start")
        self.wait("() => document.getElementById('ww-steady').textContent.includes('Steady')")
        self.assertIn("C", self.text("#ww-now"))
        self.wait("() => document.getElementById('ww-summary').textContent.includes('Held')")
        self.assertTrue(self.page.is_disabled("#ww-stop"))
        self.page.select_option("#ww-note", "67")
        self.page.click("#ww-start")
        self.wait("() => /too low|too high/i.test(document.getElementById('ww-steady').textContent)")
        self.page.click("#ww-stop")
        self.assertIn("Stopped", self.text("#ww-summary"))
        self.page.click("#ww-play")
        self.layout_ok("warble")

    # Tex Tinker: alphaTex editor with preview in the score
    def test_more_tunes_to_play_and_to_sing(self):
        self.open("plummet")
        offered = self.page.eval_on_selector_all("#pp-tune option", "o => o.map(e => e.value)")
        self.assertEqual(offered, ["twinkle", "mary", "joy", "buns", "clair", "bridge"])
        self.page.select_option("#pp-tune", "buns")
        self.assertIn("E4", self.text("#pp-next"))
        self.assertIn("of 17", self.text("#pp-count"))
        songs = self.page.eval_on_selector_all("#ww-kind option", "o => o.map(e => e.value)")
        self.assertEqual(songs, ["hold", "steps"] + ["song:" + t for t in offered])
        self.open("warble")
        self.page.select_option("#ww-kind", "song:buns")
        self.page.click("#ww-start")
        self.assertIn("E4", self.text("#ww-now"))
        self.assertIn("note 1 of 17", self.text("#ww-now"))

    def test_text_score_editor(self):
        self.page.goto(self.url)
        self.page.click("#tinker > summary")
        self.page.click("#tx-load")
        self.wait("() => document.getElementById('tx-text').value.length > 20")
        self.page.fill("#tx-text", "\\title \"T\" . C4.4 D4.4 E4.4 F4.4 | G4.1 | C4.1")
        self.wait("() => document.getElementById('tx-status').textContent.includes('3 bars')")
        self.assertEqual(self.js("window.RiffReady.practiceState().bars"), 3)
        self.assertIn("3 bars", self.text("#tx-status"))
        self.page.fill("#tx-text", "\\title \"T\" . :4 {{{ nonsense")
        self.wait("() => /not a score/i.test(document.getElementById('tx-status').textContent)")
        self.assertEqual(self.js("window.RiffReady.practiceState().bars"), 3)
        self.page.fill("#tx-text", "\\title \"T\" . C4.1 | D4.1")
        self.page.fill("#tx-name", "Two bars")
        self.page.click("#tx-keep")
        self.wait("() => document.getElementById('library').textContent.includes('Two bars.alphatex')")
        saved = self.js("JSON.parse(localStorage.getItem('omn.apps.riffready-music-practice.v1')).scores[0].name")
        self.assertEqual(saved, "Two bars.alphatex")
        self.layout_ok("tinker")

    # Loop Lasso: A-B loop and slow-down of your own audio
    def test_audio_loop_and_slow_down(self):
        sound = io.BytesIO()
        with wave.open(sound, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(8000)
            w.writeframes(b"".join(struct.pack("<h", int(8000 * math.sin(i / 3))) for i in range(8000 * 6)))
        self.open("lasso")
        self.page.set_input_files("#ll-file", {"name": "mine.wav", "mimeType": "audio/wav", "buffer": sound.getvalue()})
        self.wait("() => document.getElementById('ll-audio').readyState >= 1")
        self.page.fill("#ll-a", "1")
        self.page.fill("#ll-b", "2")
        self.page.locator("#ll-b").blur()
        self.page.check("#ll-on")
        self.page.locator("#ll-speed").fill("75")
        self.assertEqual(self.js("(() => { const a = document.getElementById('ll-audio'); return [a.playbackRate, a.preservesPitch]; })()"), [0.75, True])
        self.js("document.getElementById('ll-audio').play()")
        time.sleep(3.2)
        at = self.js("document.getElementById('ll-audio').currentTime")
        self.assertTrue(0.9 <= at <= 2.2, at)
        self.assertFalse(self.js("document.getElementById('ll-audio').paused"))
        self.page.fill("#ll-b", "0.5")
        self.page.locator("#ll-b").blur()
        self.assertIn("B must be after A", self.text("#ll-status"))
        self.layout_ok("lasso")

    # Tandem Turner: timed page turns with a shared start, no server
    def test_page_turner_link_and_clock(self):
        self.open("turner")
        self.page.fill("#tn-chart", "Verse one\n---\nChorus <b>x</b>\n---\nEnd")
        self.page.fill("#tn-bpm", "240")
        self.page.fill("#tn-beats", "4")
        self.page.fill("#tn-bars", "8")
        self.page.fill("#tn-pages", "3")
        self.page.click("#tn-soon")
        link = self.page.input_value("#tn-link")
        self.assertRegex(link, r"\?turns=240\.4\.8\.3\.\d+#tools$")
        self.assertIn("Starting in", self.text("#tn-count"))
        self.assertNotIn("Verse", link)
        self.page.click("#tn-stop")
        start = int(time.time()) - 12   # a page is 8 s here, so a slow load (under 4 s) still finds page 2
        self.page.goto(self.url + "?turns=240.4.8.3.%d#tools" % start)
        self.assertTrue(self.js("document.getElementById('turner').open"))
        self.wait("() => document.getElementById('tn-page').textContent.includes('Page 2 of 3')")
        self.page.fill("#tn-chart", "Verse one\n---\nChorus <b>x</b>\n---\nEnd")
        self.wait("() => document.getElementById('tn-page').textContent.includes('Page 3 of 3')")
        self.assertEqual(self.text("#tn-show").strip(), "End")
        self.page.click("#tn-prev")
        self.assertEqual(self.text("#tn-show").strip(), "Chorus <b>x</b>")
        self.layout_ok("turner")
        self.page.goto(self.url + "?turns=9999.4.2.3.1#tools")
        self.assertEqual(self.page.input_value("#tn-bpm"), "96")


if __name__ == "__main__":
    unittest.main()
