"""RiffReady tuner (synthetic tones) and chord finder (Playwright, chromium), on the built page.

Run after builder/build.py: python converge/tests/RiffReady/test_riffready_tuner_chords.py
"""
import functools
import http.server
import socketserver
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
SITE = ROOT / "site"
PAGE = "apps/riffready-music-practice/index.html"

# Independent of the app: open strings (standard tuning) and the intervals of each chord type.
OPEN = [40, 45, 50, 55, 59, 64]
FORMULAS = {
    "major": {0, 4, 7}, "minor": {0, 3, 7}, "7": {0, 4, 7, 10}, "m7": {0, 3, 7, 10}, "maj7": {0, 4, 7, 11},
    "sus2": {0, 2, 7}, "sus4": {0, 5, 7}, "dim": {0, 3, 6}, "aug": {0, 4, 8},
}

# Feed the tuner from an oscillator instead of a microphone, and count deprecated node creation.
FAKE_MIC = """() => {
    window.fake = { scriptNodes: 0 };
    const proto = window.BaseAudioContext.prototype, real = proto.createScriptProcessor;
    proto.createScriptProcessor = function (...args) { window.fake.scriptNodes++; return real.apply(this, args); };
    navigator.mediaDevices.getUserMedia = async () => {
        const context = new AudioContext(), tone = context.createOscillator();
        tone.frequency.value = window.fake.hz;
        const out = context.createMediaStreamDestination();
        tone.connect(out);
        tone.start();
        await context.resume();
        window.fake.tone = tone;
        window.fake.stream = out.stream;
        return out.stream;
    };
}"""


def serve():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass
    server = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(SITE)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def ready(page):
    page.wait_for_function("() => window.RiffReady && RiffReady.practiceState().bars === 3", timeout=60000)


def detect_pitch_synthetic(page):
    out = page.evaluate("""() => {
        const rows = [];
        for (const rate of [44100, 48000]) {
            for (const hz of [73.42, 82.41, 110, 146.83, 196, 246.94, 329.63, 440, 880]) {
                const buf = new Float32Array(4096);
                for (let i = 0; i < buf.length; i++) buf[i] = 0.3 * Math.sin(2 * Math.PI * hz * i / rate + 0.7);
                const got = RiffReady.detectPitch(buf, rate);
                rows.push([rate, hz, got, got ? 1200 * Math.log2(got / hz) : null]);
            }
        }
        return { rows, silence: RiffReady.detectPitch(new Float32Array(4096), 48000) };
    }""")
    bad = [r for r in out["rows"] if r[3] is None or abs(r[3]) > 3]
    assert not bad, bad
    assert out["silence"] is None


def tuner_reads_tones_without_script_processor(page):
    page.click("[data-panel=tools]")
    page.evaluate(FAKE_MIC)
    for hz, note in ((82.41, "E2"), (110.0, "A2"), (196.0, "G3"), (440.0, "A4")):
        page.evaluate("hz => { window.fake.hz = hz; }", hz)
        page.click("#tuner-mic")
        # the first frame can cover a half-filled buffer, so wait for the reading to settle
        page.wait_for_function(
            "([n, hz]) => { const t = s => document.querySelector(s).textContent; return t('#tuner-note') === n"
            " && Math.abs(parseInt(t('#tuner-cents'), 10)) <= 8 && Math.abs(parseFloat(t('#tuner-hz')) - hz) < 1.5; }",
            arg=[note, hz], timeout=8000)
        assert abs(int(page.inner_text("#tuner-cents"))) <= 8, (note, page.inner_text("#tuner-cents"))
        assert abs(float(page.inner_text("#tuner-hz")) - hz) < 1.5, (note, page.inner_text("#tuner-hz"))
        page.click("#tuner-stop")
        assert page.evaluate("window.fake.stream.getTracks().every(t => t.readyState === 'ended')")
    assert page.evaluate("window.fake.scriptNodes") == 0
    # The readout keeps following a running tone, and stays put after Stop.
    page.evaluate("() => { window.fake.hz = 110; }")
    page.click("#tuner-mic")
    page.wait_for_function("() => document.querySelector('#tuner-note').textContent === 'A2'")
    page.evaluate("() => { window.fake.tone.frequency.value = 146.83; }")
    page.wait_for_function("() => document.querySelector('#tuner-note').textContent === 'D3'")
    page.click("#tuner-stop")
    page.evaluate("() => { document.querySelector('#tuner-note').textContent = 'held'; }")
    page.wait_for_timeout(400)
    assert page.inner_text("#tuner-note") == "held"


def every_shape_spells_its_chord(page):
    problems, count = [], 0
    for root in range(12):
        for kind, formula in FORMULAS.items():
            shapes = page.evaluate("([r, t]) => RiffReady.chordShapes(r, t)", [root, kind])
            if not shapes:
                problems.append((root, kind, "no shape"))
            for shape in shapes:
                count += 1
                frets, base = shape["frets"], shape["baseFret"]
                got = {(open_ + (f + base - 1 if f > 0 else 0) - root) % 12
                       for open_, f in zip(OPEN, frets) if f >= 0}
                if len(frets) != 6 or not got <= formula or not (formula - {7}) <= got:
                    problems.append((root, kind, frets, base, sorted(got)))
    assert not problems, problems[:10]
    assert count >= 300, count
    first = page.evaluate("RiffReady.chordShapes(0, 'major')[0]")
    assert first["frets"] == [-1, 3, 2, 0, 1, 0] and first["baseFret"] == 1, first
    assert page.evaluate("RiffReady.chordShapes(0, 'nonsense').length + RiffReady.chordShapes(99, 'major').length") == 0


def chord_finder_ui(page):
    page.click("[data-panel=tools]")
    page.select_option("#chord-root", "0")
    page.select_option("#chord-type", "major")
    diagram = page.locator("#chord-diagram svg[role=img]")
    label = diagram.get_attribute("aria-label")
    assert label.startswith("C major") and "low E string not played" in label and "A string fret 3 finger 3" in label, label
    assert page.inner_text("#chord-frets") == "x 3 2 0 1 0"
    assert page.locator("#chord-diagram circle.dot").count() == 3
    assert page.locator("#chord-prev").is_disabled()
    page.click("#chord-next")
    assert page.inner_text("#chord-count").startswith("Shape 2 of ")
    assert page.locator("#chord-diagram rect.barre").count() == 1
    assert "from fret 3" in diagram.get_attribute("aria-label")
    page.select_option("#chord-type", "minor")
    assert page.inner_text("#chord-count").startswith("Shape 1 of ")
    assert diagram.get_attribute("aria-label").startswith("C minor")
    box = diagram.bounding_box()
    assert 120 <= box["width"] <= 320, box
    for selector in ("#chord-root", "#chord-type", "#chord-prev", "#chord-next"):
        assert page.locator(selector).bounding_box()["height"] >= 44, selector
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert "chords-db" in page.locator("#notices").text_content()


def chord_finder_deep_link(page):
    page.evaluate("location.hash = '#tools/chord-finder'")
    page.wait_for_function("() => document.title.startsWith('Chord finder')")
    assert page.locator("#tool-chord-finder").is_visible()


def main():
    server = serve()
    passed = total = 0
    cases = (detect_pitch_synthetic, tuner_reads_tones_without_script_processor, every_shape_spells_its_chord,
             chord_finder_ui, chord_finder_deep_link)
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
            for width, height in ((390, 844), (1280, 800)):
                for case in cases:
                    page = browser.new_page(viewport={"width": width, "height": height})
                    page.set_default_timeout(8000)
                    errors = []
                    page.on("pageerror", lambda error: errors.append(str(error)))
                    page.on("console", lambda m: errors.append(m.text) if "Content Security Policy" in m.text else None)
                    total += 1
                    try:
                        page.goto("http://127.0.0.1:%d/%s" % (server.server_address[1], PAGE))
                        ready(page)
                        case(page)
                        assert not errors, errors
                        passed += 1
                        print("PASS", width, case.__name__)
                    except Exception as error:
                        print("FAIL", width, case.__name__, str(error)[:400])
                    page.close()
            browser.close()
    finally:
        server.shutdown()
    print("%d/%d PASS" % (passed, total))
    sys.exit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
