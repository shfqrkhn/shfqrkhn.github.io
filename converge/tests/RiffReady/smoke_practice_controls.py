"""RiffReady 0.3.0 smoke (Playwright, chromium), on the built page.
Demo score (3 bars, 1 track): bar-range loop sets alphaTab playbackRange/isLooping, bad ranges are refused,
count-in and metronome set their volumes, and the track mixer drives mute/solo/volume."""
import functools, http.server, socketserver, tempfile, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
SITE = ROOT / "site"
PAGE = "apps/riffready-music-practice/index.html"


def main():
    res = []
    def ok(name, cond, info=""):
        res.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ("" if cond else " :: " + str(info)))
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    httpd = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(SITE)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{httpd.server_address[1]}/{PAGE}"
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(); pg = b.new_context().new_page()
            errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(url)
            pg.wait_for_function("()=>window.RiffReady && window.RiffReady.practiceState().bars>0", timeout=60000)
            st = lambda: pg.evaluate("()=>window.RiffReady.practiceState()")
            s = st()
            ok("demo has 3 bars", s["bars"] == 3, s)
            ok("controls enabled", not pg.is_disabled("#loop-on") and not pg.is_disabled("#count-in"))
            ok("to bar defaults to last", pg.input_value("#loop-to") == "3")
            ok("loop off by default", s["range"] is None and not s["isLooping"], s)
            ok("mixer shows one track row", pg.locator("#mixer .mix-row").count() == 1 and pg.is_visible("#mixer-card"))
            pg.fill("#loop-from", "2"); pg.dispatch_event("#loop-from", "change")
            pg.fill("#loop-to", "3"); pg.dispatch_event("#loop-to", "change")
            pg.check("#loop-on")
            s = st(); r = s["range"]
            ok("loop on sets range and isLooping", r and s["isLooping"] and r["endTick"] > r["startTick"] > 0, s)
            ok("loop note", "Looping bars 2 to 3" in pg.inner_text("#loop-note"))
            full = pg.evaluate("()=>{const b=window.RiffReady.practiceState();return b}")
            pg.fill("#loop-from", "3"); pg.fill("#loop-to", "2"); pg.dispatch_event("#loop-to", "change")
            s = st()
            ok("to before from refused", s["range"] is None and not s["isLooping"] and "at or after" in pg.inner_text("#loop-note"), s)
            pg.fill("#loop-from", "1"); pg.fill("#loop-to", "9"); pg.dispatch_event("#loop-to", "change")
            s = st()
            ok("out-of-range bar refused", s["range"] is None and "1 to 3" in pg.inner_text("#loop-note"), s)
            pg.fill("#loop-to", "1"); pg.dispatch_event("#loop-to", "change")
            s = st()
            ok("single bar loop from tick 0", s["range"] and s["range"]["startTick"] == 0 and s["range"]["endTick"] > 0, s)
            ok("bar 1 end equals bar 2 start", s["range"]["endTick"] == full["range"]["startTick"], [s, full])
            pg.uncheck("#loop-on")
            ok("loop off clears range", st()["range"] is None)
            pg.check("#count-in"); pg.check("#metro-on")
            s = st(); ok("count-in and click on", s["countInVolume"] == 1 and s["metronomeVolume"] == 1, s)
            pg.uncheck("#metro-on")
            s = st(); ok("click off, count-in kept", s["metronomeVolume"] == 0 and s["countInVolume"] == 1, s)
            row = pg.locator("#mixer .mix-row").first
            row.get_by_label("Mute", exact=False).first.check()
            row.locator("input[type=range]").fill("50")
            s = st(); ok("mixer mute and volume", s["tracks"] == [{"mute": True, "solo": False, "volume": 50}], s)
            ok("no page errors", not errs, errs)
            pg.set_viewport_size({"width": 390, "height": 900})
            pg.locator("#practice-ctl").screenshot(path=str(Path(tempfile.gettempdir()) / "riffready-practice-ctl.png"))
            b.close()
    finally:
        httpd.shutdown()
    print(f"{sum(res)}/{len(res)} PASS")
    return 0 if all(res) else 1


if __name__ == "__main__":
    raise SystemExit(main())
