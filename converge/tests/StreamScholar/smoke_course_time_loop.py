"""PlaylistProf 1.3.0 smoke (Playwright, chromium), on the built page.
1. Course time stats: completed count, known length, time left, and time left at the chosen speed.
2. Sort by length: preview (shortest first, unknown last), Keep current order, Apply order.
3. A to B loop and player keys on a local 8 s video made with ffmpeg (skipped, and said so, without ffmpeg)."""
import functools, http.server, json, shutil, socketserver, subprocess, tempfile, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
SITE = ROOT / "site"
PAGE = "references/playlistprof-youtube-channels/index.html"

LIB = {"schemaVersion": 1, "added": [], "hidden": [], "courses": [{"id": "c1", "title": "Algebra", "description": "", "items": [
    {"videoId": "aaaaaaaaaaa", "title": "Long one"},
    {"videoId": "bbbbbbbbbbb", "title": "Unknown one"},
    {"videoId": "ccccccccccc", "title": "Short one"}]}]}
PROG = {"schemaVersion": 1, "videos": {
    "aaaaaaaaaaa": {"positionSec": 600, "durationSec": 3600, "completed": False, "updatedAt": 1},
    "ccccccccccc": {"positionSec": 300, "durationSec": 300, "completed": True, "updatedAt": 1}}}


def main():
    res = []
    def ok(name, cond, info=""):
        res.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ("" if cond else " :: " + str(info)))
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    httpd = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(SITE)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{httpd.server_address[1]}/{PAGE}"
    tmp = Path(tempfile.mkdtemp(prefix="pp-smoke-"))
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(); pg = b.new_context().new_page()
            errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(url); pg.wait_for_timeout(800)
            pg.evaluate("([l,g])=>{localStorage.setItem('playlistprof.library.v1',l);localStorage.setItem('playlistprof.progress.v1',g)}",
                        [json.dumps(LIB), json.dumps(PROG)])
            pg.goto(url + "#courses"); pg.reload(); pg.wait_for_timeout(1000)
            stat = pg.inner_text(".course-time")
            ok("time stats", stat == "1 of 3 completed. Known length 1:05:00 (2 of 3 lessons), 50:00 left.", stat)
            SPEED = "v=>{const s=document.getElementById('player-speed-select');s.value=v;s.dispatchEvent(new Event('change'))}"
            pg.evaluate(SPEED, "2"); pg.wait_for_timeout(200)
            stat = pg.inner_text(".course-time")
            ok("time left at speed", stat.endswith("50:00 left (25:00 at 2x)."), stat)
            pg.evaluate(SPEED, "1")

            pg.get_by_role("button", name="Sort Algebra by length").click()
            prev = pg.inner_text(".sort-preview ol")
            ok("preview order", prev.split("\n") == ["Short one (05:00)", "Long one (1:00:00)", "Unknown one (length unknown)"], prev)
            pg.get_by_role("button", name="Keep current order").click()
            stored = pg.evaluate("JSON.parse(localStorage.getItem('playlistprof.library.v1')).courses[0].items.map(i=>i.title)")
            ok("keep leaves order", stored == ["Long one", "Unknown one", "Short one"], stored)
            pg.get_by_role("button", name="Sort Algebra by length").click()
            pg.get_by_role("button", name="Apply order").click()
            stored = pg.evaluate("JSON.parse(localStorage.getItem('playlistprof.library.v1')).courses[0].items.map(i=>i.title)")
            ok("apply saves order", stored == ["Short one", "Long one", "Unknown one"], stored)
            ok("preview closed", pg.locator(".sort-preview").count() == 0)

            ff = shutil.which("ffmpeg")
            if not ff:
                print("SKIP loop and keys: ffmpeg not found")
            else:
                vid = tmp / "clip.webm"
                subprocess.run([ff, "-v", "error", "-f", "lavfi", "-i", "testsrc=size=160x120:rate=10", "-t", "8",
                                "-c:v", "libvpx", "-b:v", "100k", str(vid)], check=True)
                pg.goto(url + "#player"); pg.wait_for_timeout(800)
                pg.click("#loop-a-btn")
                ok("loop needs a video", "Load a video first." in pg.inner_text("#loop-status"))
                pg.set_input_files("#player-local-file", str(vid))
                pg.wait_for_function("()=>document.getElementById('study-video').duration > 7")
                pg.evaluate("()=>{const v=document.getElementById('study-video');v.muted=true;v.currentTime=2}"); pg.wait_for_timeout(300)
                pg.click("#loop-a-btn")
                pg.evaluate("()=>{document.getElementById('study-video').currentTime=1}"); pg.wait_for_timeout(300)
                pg.click("#loop-b-btn")
                ok("B before A refused", "B must come after A" in pg.inner_text("#loop-status"), pg.inner_text("#loop-status"))
                pg.evaluate("()=>{document.getElementById('study-video').currentTime=4}"); pg.wait_for_timeout(300)
                pg.click("#loop-b-btn")
                ok("loop set", pg.inner_text("#loop-status") == "Looping 00:02 to 00:04.", pg.inner_text("#loop-status"))
                pg.evaluate("()=>{const v=document.getElementById('study-video');v.currentTime=2.5;return v.play()}")
                pg.wait_for_timeout(3500)
                t = pg.evaluate("document.getElementById('study-video').currentTime")
                ok("loop jumps back", 2 <= t < 4.3, t)
                pg.evaluate("document.getElementById('study-video').pause()")
                pg.focus("#help-h") if pg.locator("#help-h").count() else None
                pg.evaluate("document.activeElement && document.activeElement.blur()")
                pg.keyboard.press("x")
                ok("X clears loop", pg.inner_text("#loop-status").startswith("No loop"), pg.inner_text("#loop-status"))
                pg.evaluate("()=>{document.getElementById('study-video').currentTime=1}"); pg.wait_for_timeout(200)
                pg.keyboard.press("l"); pg.wait_for_timeout(200)
                t = pg.evaluate("document.getElementById('study-video').currentTime")
                ok("L forward 10 s, capped at end", t > 7.5, t)
                pg.keyboard.press("j"); pg.wait_for_timeout(200)
                t = pg.evaluate("document.getElementById('study-video').currentTime")
                ok("J back 10 s", t < 0.5, t)
                pg.keyboard.press("]")
                ok("] faster", pg.input_value("#player-speed-select") == "1.25" and pg.evaluate("document.getElementById('study-video').playbackRate") == 1.25)
                pg.keyboard.press("m")
                ok("M toggles mute", pg.evaluate("document.getElementById('study-video').muted") is False)
                pg.focus("#player-video-input"); pg.keyboard.press("m")
                ok("keys ignored while typing", pg.input_value("#player-video-input") == "m" and pg.evaluate("document.getElementById('study-video').muted") is False)
            ok("no page errors", not errs, errs)
            b.close()
    finally:
        httpd.shutdown()
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"{sum(res)}/{len(res)} passed")
    return 0 if all(res) else 1


if __name__ == "__main__":
    raise SystemExit(main())
