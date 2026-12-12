"""Personalization test. Needs Playwright (run by the self-test in CI). Run from anywhere: python site/scripts/test_personalize.py
Sets accent colour and text size in Settings Appearance, then checks that every single-file page takes both, raises no
console error (the page policies allow the shared script), keeps them when a page saves its own look, and returns to its own
look after Reset appearance."""
import functools, http.server, json, os, sys, threading

LOOK_FIXTURE_HTML = (
    '<!doctype html><html lang="en"><head><meta charset="utf-8">'
    '<script src="/scripts/personalize.js"></script></head><body></body></html>'
)


class PersonalizeHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/fixture-personalize-look.html":
            body = LOOK_FIXTURE_HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        return super().do_GET()

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SCRIPT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _SCRIPT)
from ci_playwright_retry import run_with_retry  # noqa: E402
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("SKIP: Playwright is not installed")
    sys.exit(0)

sw = open(os.path.join(ROOT, "sw.js"), encoding="utf-8").read()
start = sw.index("const PAGES = ") + len("const PAGES = ")
PAGES = json.loads(sw[start:sw.index(";" + chr(10) + "const KEEP", start)])
singles = [k for k, v in PAGES.items() if "files" not in v]


def check(out, name, ok, info=""):
    out.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok or not info else "  " + str(info)))


def run_suite():
    out = []
    handler = functools.partial(PersonalizeHandler, directory=ROOT)
    handler.log_message = lambda *a, **k: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/" % srv.server_address[1]
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch()
            ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
            pg = ctx.new_page()
            errs = []
            pg.on("console", lambda m: errs.append(m.text[:120]) if m.type == "error" else None)
            pg.on("pageerror", lambda e: errs.append("JS " + str(e)[:120]))
            pg.goto(base, wait_until="load")
            pg.evaluate("window.omnevumShowPanel && window.omnevumShowPanel('settings')")
            pg.wait_for_selector("#omnAppearance", timeout=15000)
            check(out, "hub Settings has Appearance", pg.locator("#omnAppearance").count() == 1)
            check(out, "hub has no Personalize dialog", pg.locator("#pzd, #pz").count() == 0)
            pg.check("input[name=omnHueMode][value=one]")
            pg.fill("#omnHue", "10")
            pg.check('input[name=omnSize][value="130"]')
            pg.click('[data-omn-theme-pick="atelier"]')
            prefs = json.loads(pg.evaluate('localStorage.getItem("hub.prefs.v1")'))
            check(out, "choices are saved", prefs.get("hue") == 10 and prefs.get("size") == 130 and prefs.get("look") and prefs.get("theme") == "atelier", prefs)
            check(out, "hub text size applies", pg.evaluate("document.documentElement.style.fontSize") == "130%")
            check(out, "hub theme applies", pg.evaluate('document.documentElement.getAttribute("data-omn-theme")') == "atelier")
            check(out, "hub raises no console error", not errs, errs)
            bad = []
            for d in singles:
                q = ctx.new_page()
                e2 = []
                q.on("console", lambda m, e=e2: e.append(m.text[:100]) if m.type == "error" else None)
                q.on("pageerror", lambda x, e=e2: e.append("JS " + str(x)[:100]))
                q.goto(base + d + "/", wait_until="load")
                hue = q.evaluate('getComputedStyle(document.documentElement).getPropertyValue("--hue").trim()')
                fs = q.evaluate("document.documentElement.style.fontSize")
                theme = q.evaluate('document.documentElement.getAttribute("data-omn-theme")')
                if hue != "10" or fs != "130%" or theme != "atelier" or e2:
                    bad.append((d, hue, fs, theme, e2[:2]))
                q.close()
            check(out, "every single-file page (%d) takes hue size and theme without errors" % len(singles), not bad, bad)
            q = ctx.new_page()
            q.goto(base + singles[0] + "/", wait_until="load")
            q.evaluate('localStorage.setItem("hub.prefs.v1", JSON.stringify({schemaVersion:1, look:"black"}))')
            after = json.loads(q.evaluate('localStorage.getItem("hub.prefs.v1")'))
            check(out, "a page saving its own look keeps hue size and theme", after.get("hue") == 10 and after.get("size") == 130 and after.get("look") == "black" and after.get("theme") == "atelier", after)
            pg.click("#omnAppearReset")
            q.reload(wait_until="load")
            check(out, "Reset returns the page to its own size", q.evaluate("document.documentElement.style.fontSize") == "")
            check(out, "Reset returns the page to its own hue", q.evaluate('document.documentElement.style.getPropertyValue("--hue")') != "10")
            check(out, "Reset restores default theme", q.evaluate('document.documentElement.getAttribute("data-omn-theme")') == "precision-slab")
            fix = ctx.new_page()
            fix.goto(base + "fixture-personalize-look.html", wait_until="load")
            fix.evaluate('localStorage.setItem("hub.prefs.v1", JSON.stringify({schemaVersion:1, look:"charcoal", theme:"instrument"}))')
            fix.reload(wait_until="load")
            check(
                out,
                "personalize apply sets data-look from stored prefs",
                fix.evaluate('document.documentElement.getAttribute("data-look")') == "charcoal",
            )
            check(
                out,
                "personalize apply sets data-omn-theme from stored prefs",
                fix.evaluate('document.documentElement.getAttribute("data-omn-theme")') == "instrument",
            )
            fix.close()
            b.close()
    finally:
        srv.shutdown()
    print("personalize tests: %d passed, %d failed" % (sum(out), len(out) - sum(out)))
    return 0 if all(out) else 1


if __name__ == "__main__":
    sys.exit(run_with_retry(run_suite))
