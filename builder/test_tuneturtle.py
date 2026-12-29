"""TuneTurtle source page, served as is (its own CSP applies). Synthetic data."""
import functools
import json
import sys
import tempfile
import threading
import unittest
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vendor_inline import expand_source  # noqa: E402  the shared kit style is put in by the build

SOURCE = Path(__file__).resolve().parents[1] / "sources/apps/APPS-APPS-TuneTurtle-v0.1.0.html"
STORE = "omn.apps.tuneturtle.v1"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class TuneTurtle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        (Path(folder.name) / "index.html").write_text(expand_source(str(SOURCE)), "utf-8", newline="")
        server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=folder.name))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.server_close)
        cls.addClassCleanup(server.shutdown)
        cls.url = "http://127.0.0.1:%d/index.html" % server.server_address[1]
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        cls.browser = pw.chromium.launch()
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        context = self.browser.new_context(viewport={"width": 390, "height": 844}, accept_downloads=True)
        self.addCleanup(context.close)
        self.page = context.new_page()
        self.page.set_default_timeout(5000)
        self.errors, self.requests = [], []
        self.page.on("console", lambda m: m.type == "error" and self.errors.append(m.text))
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.on("request", lambda r: self.requests.append(r.url))
        self.page.goto(self.url)

    def tearDown(self):
        self.assertEqual(self.errors, [])
        self.assertEqual([u for u in self.requests if u != self.url and not u.startswith(("data:", "blob:"))], [])

    def js(self, code, arg=None):
        return self.page.evaluate(code, arg)

    def stored(self):
        return self.js("k => JSON.parse(localStorage.getItem(k))", STORE)

    def width_ok(self):
        self.assertLessEqual(self.js("document.documentElement.scrollWidth"), 390)

    def test_note_positions_both_clefs(self):
        # step 0 is the bottom line, 8 the top line; ledger lines sit on even steps outside that
        for clef, note, step, ledgers in [
                ("treble", "E4", 0, []), ("treble", "F5", 8, []), ("treble", "C4", -2, [-2]),
                ("treble", "D4", -1, []), ("treble", "A5", 10, [10]), ("treble", "C6", 12, [10, 12]),
                ("bass", "G2", 0, []), ("bass", "A3", 8, []), ("bass", "C4", 10, [10]),
                ("bass", "E2", -2, [-2]), ("bass", "C2", -4, [-2, -4])]:
            got = self.js("([c, n]) => [TT.staffStep(c, n), TT.ledgers(TT.staffStep(c, n))]", [clef, note])
            self.assertEqual(got, [step, ledgers], (clef, note))

    def test_note_drill(self):
        self.page.click("#tab-read")
        self.page.select_option("#clef", "bass")
        self.page.select_option("#level", "1")
        for _ in range(12):
            note = self.js("TT.current().note")
            step = self.js("n => TT.staffStep('bass', n)", note)
            self.assertTrue(0 <= step <= 8)
            cy = float(self.page.get_attribute("#staff .head", "cy"))
            self.assertEqual(cy, 104 - step * 6)
            self.page.click('#names button[data-name="%s"]' % note[0])
            self.page.click("#note-next")
        self.assertEqual(self.page.inner_text("#note-score"), "12 of 12 right")
        self.width_ok()

    def test_frequencies(self):
        def close(got, want):
            self.assertEqual(len(got), len(want))
            for a, b in zip(got, want):
                self.assertAlmostEqual(a, b, places=2)
        close(self.js("TT.freqs('int', 'P5', 69)"), [440, 659.2551])
        close(self.js("TT.freqs('int', 'P8', 57)"), [220, 440])
        close(self.js("TT.freqs('chord', 'major', 60)"), [261.6256, 329.6276, 391.9954])
        close(self.js("TT.freqs('chord', 'minor', 57)"), [220, 261.6256, 329.6276])
        close(self.js("TT.freqs('degree', '5', 60)"), [391.9954])

    def test_weighted_asking(self):
        self.assertEqual(self.js("TT.weight(undefined)"), 1)
        self.assertGreater(self.js("TT.weight({n: 4, miss: 4})"), self.js("TT.weight({n: 4, miss: 1})"))
        counts = self.js("""() => { const c = {a: 0, b: 0}; for (let i = 0; i < 1000; i++)
            c[TT.pick(['a', 'b'], {a: {n: 9, miss: 9}, b: {n: 9, miss: 0}}, () => (i + .5) / 1000)]++; return c; }""")
        self.assertGreater(counts["a"], counts["b"] * 3)

    def test_ear_training(self):
        self.assertFalse(self.js("TT.audioStarted()"))
        for asked, kind in enumerate(("int", "chord", "degree"), 1):
            self.page.select_option("#kind", kind)
            self.page.click("#play")
            question = self.js("TT.current()")
            self.page.click("#replay")
            wrong = self.page.locator('#answers button:not([data-id="%s"])' % question["id"]).first
            wrong.click()
            self.assertIn("No", self.page.inner_text("#ear-result"))
            self.assertIn("0 of %d" % asked, self.page.inner_text("#ear-score"))
            self.assertTrue(self.page.is_visible("#missed li"))
            self.width_ok()
        self.assertTrue(self.js("TT.audioStarted()"))

    def test_drums(self):
        self.page.click("#tab-drums")
        self.assertEqual(self.page.locator("#pads button").count(), 8)
        self.page.click("#pads button >> nth=0")
        self.assertEqual(self.js("TT.lastHit()"), 0)
        for n in range(1, 9):
            self.page.keyboard.press(str(n))
            self.assertEqual(self.js("TT.lastHit()"), n - 1)
        self.width_ok()

    def test_backup_restore_delete(self):
        self.assertEqual(self.page.input_value("#volume"), "30")
        self.page.click("#play")
        self.page.locator("#answers button").first.click()
        with self.page.expect_download() as download:
            self.page.click("#export")
        copy = json.loads(Path(download.value.path()).read_text("utf8"))
        self.assertEqual(copy, self.stored())

        self.js("localStorage.setItem('hub.other', '1')")
        self.page.once("dialog", lambda d: d.accept())
        self.page.click("#wipe")
        self.assertIsNone(self.stored())
        self.assertEqual(self.js("localStorage.getItem('hub.other')"), "1")
        self.assertIn("0 of 0", self.page.inner_text("#ear-score"))

        def restore(data):
            self.page.set_input_files("#restore", {"name": "c.json", "mimeType": "application/json",
                                                   "buffer": data.encode("utf8")})
            self.page.wait_for_function("() => document.getElementById('data-msg').textContent !== ''")
            message = self.page.inner_text("#data-msg")
            self.js("document.getElementById('data-msg').textContent = ''")
            return message

        self.page.once("dialog", lambda d: d.accept())
        self.assertIn("Restored", restore(json.dumps(copy)))
        self.assertEqual(self.stored(), copy)
        bad = dict(copy, volume=900)
        for text in ("nonsense", "[]", json.dumps(bad), json.dumps(dict(copy, stats={"int:zz": {"n": 1, "miss": 0}})),
                     json.dumps(dict(copy, stats={"int:P5": {"n": 1, "miss": 2}}))):
            self.assertIn("Not a", restore(text), text)
            self.assertEqual(self.stored(), copy)

        self.page.once("dialog", lambda d: d.dismiss())
        self.page.click("#wipe")
        self.assertEqual(self.stored(), copy)

    def test_unreadable_data_is_kept(self):
        for raw in ("{broken", '{"schema": 2}'):
            self.js("([k, v]) => { localStorage.clear(); localStorage.setItem(k, v); }", [STORE, raw])
            self.page.reload()
            self.assertIn("could not be read", self.page.inner_text("#data-msg"), raw)
            self.page.click("#play")
            self.page.locator("#answers button").first.click()
            self.assertEqual(self.stored()["total"], 1)
            self.assertEqual(self.js("k => localStorage.getItem(k)", STORE + ".unread"), raw)
        self.page.once("dialog", lambda d: d.accept())
        self.page.click("#wipe")
        self.assertIsNone(self.js("k => localStorage.getItem(k)", STORE + ".unread"))

    def test_restore_asks_before_replacing(self):
        self.page.click("#play")
        self.page.locator("#answers button").first.click()
        mine = self.stored()
        other = json.dumps(dict(mine, right=7, total=9)).encode("utf8")
        asked = []
        self.page.once("dialog", lambda d: (asked.append(d.type), d.dismiss()))
        self.page.set_input_files("#restore", {"name": "c.json", "mimeType": "application/json", "buffer": other})
        self.page.wait_for_function("() => document.getElementById('data-msg').textContent !== ''")
        self.assertEqual(asked, ["confirm"])
        self.assertEqual(self.stored(), mine)
        self.assertIn("Nothing changed", self.page.inner_text("#data-msg"))

    def test_focus_after_answer(self):
        def focused():
            return self.js("document.activeElement.id")
        self.page.click("#play")
        self.page.locator("#answers button").first.press("Enter")
        self.assertEqual(focused(), "play")
        self.page.click("#tab-read")
        self.page.locator("#names button").first.press("Enter")
        self.assertEqual(focused(), "note-next")
        self.page.locator("#note-next").press("Enter")
        self.assertTrue(self.js("document.activeElement.parentElement.id === 'names'"))

    # Drumhead Doodle: draw a drum shape and hear a computer simulation of it
    def painted(self):
        return self.js("TT.doodle().shape").count("1")

    def test_doodle_bigger_drum_sounds_lower_and_rings_longer_when_asked(self):
        got = self.js("""() => {
            const square = n => Array.from({length: 576}, (_, i) => i % 24 < n && Math.floor(i / 24) < n ? '1' : '0').join('');
            const peak = s => { let best = 0, at = 0;
              for (let f = 60; f <= 1500; f += 2) { let re = 0, im = 0;
                for (let i = 0; i < 4000; i++) { const a = 2 * Math.PI * f * i / 8000; re += s[i] * Math.cos(a); im += s[i] * Math.sin(a); }
                if (re * re + im * im > best) { best = re * re + im * im; at = f; } }
              return at; };
            const late = s => s.slice(3200, 4000).reduce((a, b) => a + b * b, 0);
            const small = TT.synth(square(8), 1), big = TT.synth(square(20), 1);
            return [peak(small), peak(big), late(TT.synth(square(12), 2)), late(TT.synth(square(12), .3)),
              Math.max(...big.map(Math.abs)), Math.max(...TT.synth('0'.repeat(576), 1).map(Math.abs))]; }""")
        small, big, long_ring, short_ring, loud, empty = got
        self.assertGreater(small, big * 1.5, got)
        self.assertGreater(long_ring, short_ring * 3, got)
        self.assertTrue(0.5 < loud <= 1, got)
        self.assertEqual(empty, 0)

    def test_doodle_soft_mallet_starts_gently_and_is_kept(self):
        early = self.js("""() => {
            const shape = Array.from({length: 576}, (_, i) => i % 24 < 12 && Math.floor(i / 24) < 12 ? '1' : '0').join('');
            const share = s => { const e = a => a.reduce((x, y) => x + y * y, 0); return e(s.slice(0, 80)) / e(s); };
            return [share(TT.synth(shape, 1)), share(TT.synth(shape, 1, 'soft'))]; }""")
        self.assertLess(early[1], early[0] / 2, early)
        self.page.click("#tab-doodle")
        self.page.select_option("#doodle-preset", "circle")
        self.page.select_option("#doodle-mallet", "soft")
        self.assertEqual(self.stored()["doodle"]["mallet"], "soft")
        self.page.locator("#doodle-decay").fill("2")
        self.page.reload()
        self.page.click("#tab-doodle")
        self.assertEqual(self.page.input_value("#doodle-mallet"), "soft")
        self.page.select_option("#doodle-mallet", "hard")
        self.assertNotIn("mallet", self.stored()["doodle"])
        self.width_ok()

    def test_doodle_draw_hit_and_keep(self):
        self.page.click("#tab-doodle")
        self.assertFalse(self.js("TT.audioStarted()"))
        self.page.select_option("#doodle-preset", "circle")
        self.assertGreater(self.painted(), 200)
        self.page.click("#doodle-hit")
        self.assertTrue(self.js("TT.audioStarted()"))
        self.assertIn("Hit", self.page.inner_text("#doodle-status"))

        self.page.click("#doodle-clear")
        self.assertEqual(self.painted(), 0)
        self.page.click("#doodle-hit")
        self.assertIn("Draw", self.page.inner_text("#doodle-status"))
        self.page.locator("#doodle-pad").scroll_into_view_if_needed()
        box = self.page.locator("#doodle-pad").bounding_box()
        self.page.mouse.move(box["x"] + box["width"] * .2, box["y"] + box["height"] * .5)
        self.page.mouse.down()
        self.page.mouse.move(box["x"] + box["width"] * .8, box["y"] + box["height"] * .5, steps=3)
        self.page.mouse.up()
        drawn = self.painted()
        self.assertGreater(drawn, 20)
        self.page.click("#doodle-erase")
        self.page.mouse.click(box["x"] + box["width"] * .5, box["y"] + box["height"] * .5)
        self.assertLess(self.painted(), drawn)

        self.page.click("#doodle-clear")
        self.page.click("#doodle-draw")
        self.page.focus("#doodle-pad")
        for key in ("Space", "ArrowRight", "ArrowDown", "Space", "Enter"):
            self.page.keyboard.press(key)
        self.assertGreater(self.painted(), 4)
        self.assertIn("Hit", self.page.inner_text("#doodle-status"))
        self.page.locator("#doodle-decay").fill("2")
        self.assertEqual(self.stored()["doodle"], self.js("TT.doodle()"))
        self.assertEqual(self.stored()["doodle"]["decay"], 2)
        kept = self.stored()
        self.page.reload()
        self.assertEqual(self.js("TT.doodle()"), kept["doodle"])
        self.width_ok()

    def test_doodle_backup_restore_delete(self):
        self.page.click("#play")
        self.page.locator("#answers button").first.click()
        old = self.stored()
        self.assertNotIn("doodle", old)
        self.page.click("#tab-doodle")
        self.page.select_option("#doodle-preset", "triangle")
        with self.page.expect_download() as download:
            self.page.click("#export")
        copy = json.loads(Path(download.value.path()).read_text("utf8"))
        self.assertEqual(copy, self.stored())
        self.assertIn("1", copy["doodle"]["shape"])

        def restore(data, ok=True):
            if ok:
                self.page.once("dialog", lambda d: d.accept())
            self.page.set_input_files("#restore", {"name": "c.json", "mimeType": "application/json",
                                                   "buffer": json.dumps(data).encode("utf8")})
            self.page.wait_for_function("() => document.getElementById('data-msg').textContent !== ''")
            message = self.page.inner_text("#data-msg")
            self.js("document.getElementById('data-msg').textContent = ''")
            return message

        for bad in (5, {"shape": "1", "decay": 1}, {"shape": "2" * 576, "decay": 1}, {"shape": "0" * 576, "decay": 99}):
            self.assertIn("Not a", restore(dict(copy, doodle=bad), False), bad)
            self.assertEqual(self.stored(), copy)
        self.assertIn("Restored", restore(old))
        self.assertEqual(self.stored(), old)
        self.assertEqual(self.painted(), 0)
        self.assertIn("Restored", restore(copy))
        self.assertEqual(self.js("TT.doodle()"), copy["doodle"])
        self.page.once("dialog", lambda d: d.accept())
        self.page.click("#wipe")
        self.assertIsNone(self.stored())
        self.assertEqual(self.painted(), 0)

    def test_layout_look_and_targets(self):
        self.assertEqual(SOURCE.read_text("utf8").count('href="../"'), 1)
        for look in range(2):
            for tab in ("ear", "read", "drums", "doodle"):
                self.page.click("#tab-" + tab)
                self.width_ok()
                small = self.js("""() => [...document.querySelectorAll('button, select, input, a.ib')]
                    .filter(e => e.offsetParent && (e.offsetHeight < 44 || e.offsetWidth < 44)).map(e => e.outerHTML)""")
                self.assertEqual(small, [])
            self.page.click("#look")


if __name__ == "__main__":
    unittest.main()
