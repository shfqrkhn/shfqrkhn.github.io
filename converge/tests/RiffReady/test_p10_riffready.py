"""Phase 10 RiffReady: loop, transpose, backing sync, lyric line selection and voice labels."""
import functools
import http.server
import io
import json
import socketserver
import sys
import threading
import wave
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
SITE = ROOT / "site"
PAGE = "apps/riffready-music-practice/index.html"
KEY = "omn.apps.riffready-music-practice.v1"


def serve():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass
    server = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(SITE)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def wait(page, expr, timeout=20000):
    for _ in range(timeout // 50):
        if page.evaluate("!!(" + expr + ")"):
            return
        page.wait_for_timeout(50)
    raise AssertionError(expr)


def wav_bytes():
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setparams((1, 2, 8000, 0, "NONE", "NONE"))
        wav.writeframes(bytes(16000))
    return buf.getvalue()


def test_riffready_baseline(page):
    wait(page, "window.RiffReady && RiffReady.practiceState && RiffReady.practiceState().bars === 3")
    page.locator("#loop-from").fill("1")
    page.locator("#loop-to").fill("2")
    page.dispatch_event("#loop-to", "change")
    page.click("#view-options summary")
    page.locator("#transpose").fill("2")
    page.dispatch_event("#transpose", "change")
    page.locator("#transpose").fill("0")
    page.dispatch_event("#transpose", "change")
    assert page.input_value("#transpose") == "0"
    page.click("#backing-panel summary")
    page.set_input_files("#backing-file", {"name": "tone.wav", "mimeType": "audio/wav", "buffer": wav_bytes()})
    page.click("#library-panel summary")
    with page.expect_download() as event:
        page.click("#backup")
    backup = json.loads(event.value.path().read_text(encoding="utf-8"))
    dumped = json.dumps(backup)
    assert "RIFF" not in dumped and "tone.wav" not in dumped
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def test_riffready_2(page):
    wait(page, "window.RiffReady && RiffReady.mediaTime && RiffReady.practiceState && RiffReady.practiceState().bars === 3")
    assert page.evaluate("RiffReady.mediaTime(1000, 250)") == 1250
    page.click("#backing-panel summary")
    page.set_input_files("#backing-file", {"name": "tone.wav", "mimeType": "audio/wav", "buffer": wav_bytes()})
    wait(page, "document.querySelector('#backing') && document.querySelector('#backing').readyState >= 1")
    page.locator("#offset").fill("0.25")
    page.dispatch_event("#offset", "change")
    page.click("#btn-play")
    wait(page, "!document.querySelector('#btn-pause').disabled", timeout=8000)
    page.click("#btn-pause")
    wait(page, "document.querySelector('#backing').paused")


def test_riffready_4(page):
    wait(page, "window.RiffReady && RiffReady.lyricAt && RiffReady.parseLrc")
    lines = page.evaluate("() => RiffReady.parseLrc('[00:01.00]first\\n[00:02.00]second')")
    assert page.evaluate("lines => RiffReady.lyricAt(lines, 0)", lines) is None
    chosen = page.evaluate("lines => RiffReady.lyricAt(lines, 1500)", lines)
    assert chosen and chosen["text"] == "first"


def test_riffready_5(page):
    wait(page, "window.RiffReady && RiffReady.voiceStyle")
    a = page.evaluate("() => RiffReady.voiceStyle(0)")
    b = page.evaluate("() => RiffReady.voiceStyle(1)")
    assert a["symbol"] != b["symbol"]
    assert a["colour"] != b["colour"]


def main():
    server = serve()
    passed = total = 0
    cases = [
        ("test_riffready_baseline", test_riffready_baseline),
        ("test_riffready_2", test_riffready_2),
        ("test_riffready_4", test_riffready_4),
        ("test_riffready_5", test_riffready_5),
    ]
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            for width, height in ((390, 844), (1280, 800)):
                for name, case in cases:
                    page = browser.new_page(viewport={"width": width, "height": height}, accept_downloads=True)
                    errors = []
                    page.on("pageerror", lambda error: errors.append(str(error)))
                    page.goto("http://127.0.0.1:%d/%s" % (server.server_address[1], PAGE))
                    total += 1
                    try:
                        case(page)
                        assert not errors, errors
                        passed += 1
                        print("PASS", width, name)
                    except Exception as error:
                        print("FAIL", width, name, str(error)[:400])
                    page.close()
            browser.close()
    finally:
        server.shutdown()
    print("%d/%d PASS" % (passed, total))
    sys.exit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
