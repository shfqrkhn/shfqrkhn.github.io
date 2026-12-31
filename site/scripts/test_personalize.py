"""Personalization test. Needs Playwright (run by the self-test in CI). Run from anywhere: python site/scripts/test_personalize.py
Verifies system default follow, header Look toggle button persistence across every single-file page, and reset to system default."""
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
_reg = os.path.join(ROOT, "..", "builder", "registry.json")
if os.path.isfile(_reg):
    _pinned = {"%s/%s" % (p["kind"], p["slug"]) for p in json.load(open(_reg, encoding="utf-8"))["pages"] if p.get("standalone_sha256")}
    singles = [s for s in singles if s not in _pinned]  # sealed pinned builds keep their own look/navigation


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
            ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, color_scheme="light")
            pg = ctx.new_page()
            errs = []
            pg.on("console", lambda m: errs.append(m.text[:120]) if m.type == "error" else None)
            pg.on("pageerror", lambda e: errs.append("JS " + str(e)[:120]))
            pg.goto(base, wait_until="load")
            pg.wait_for_selector("#look", timeout=15000)
            check(out, "hub header has single #look button and no Settings Appearance", pg.locator("#look").count() == 1 and pg.locator("#omnAppearance, input[name=omnLook]").count() == 0)
            check(out, "hub starts on paper under light system preference", pg.evaluate('document.documentElement.getAttribute("data-look")') == "paper")
            check(out, "hub has no Personalize dialog", pg.locator("#pzd, #pz").count() == 0)
            check(out, "hub has no theme accent size choosers", pg.evaluate("""() => !document.getElementById('omnThemeGrid')
              && !document.getElementById('omnHue')
              && !document.querySelector('input[name=omnSize]')"""))
            pg.click("#look")
            prefs = json.loads(pg.evaluate('localStorage.getItem("hub.prefs.v1")'))
            check(out, "Look is saved with Precision slab", prefs.get("look") == "charcoal" and prefs.get("theme") == "precision-slab", prefs)
            check(out, "hub theme is Precision slab", pg.evaluate('document.documentElement.getAttribute("data-omn-theme")') == "precision-slab")
            check(out, "hub raises no console error", not errs, errs)
            bad = []
            for d in singles:
                q = ctx.new_page()
                e2 = []
                q.on("console", lambda m, e=e2: e.append(m.text[:100]) if m.type == "error" else None)
                q.on("pageerror", lambda x, e=e2: e.append("JS " + str(x)[:100]))
                q.goto(base + d + "/", wait_until="load")
                theme = q.evaluate('document.documentElement.getAttribute("data-omn-theme")')
                look = q.evaluate('document.documentElement.getAttribute("data-look")')
                has_btn = q.evaluate('(() => { const b = document.getElementById("look"); return !!(b && b.tagName === "BUTTON"); })()')
                if theme != "precision-slab" or look != "charcoal" or not has_btn or e2:
                    bad.append((d, look, theme, has_btn, e2[:2]))
                q.close()
            check(out, "every single-file page (%d) takes Look button and Precision slab without errors" % len(singles), not bad, bad)
            # Cycle uniqueness across hub, group page, and representative apps (including light, dark, and storage-blocked)
            cyc_bad = []
            for route in ("", "apps/", singles[0] + "/", "tools/chartchomp-charts/"):
                cpg = ctx.new_page()
                cpg.goto(base + route, wait_until="load")
                cpg.evaluate('localStorage.removeItem("hub.prefs.v1")')
                cpg.reload(wait_until="load")
                s0 = cpg.evaluate('document.documentElement.getAttribute("data-look")')
                if route != "tools/chartchomp-charts/":
                    cpg.click("#look"); cpg.wait_for_timeout(50)
                    s1 = cpg.evaluate('document.documentElement.getAttribute("data-look")')
                    cpg.reload(wait_until="load")
                    s1r = cpg.evaluate('document.documentElement.getAttribute("data-look")')
                    cpg.click("#look"); cpg.wait_for_timeout(50)
                    s2 = cpg.evaluate('document.documentElement.getAttribute("data-look")')
                    if s0 == s1 or s1 != s1r or s1 == s2:
                        cyc_bad.append((route, s0, s1, s1r, s2))
                cpg.close()
            check(out, "toggle never lands on the same scheme twice in a cycle and survives reload", not cyc_bad, cyc_bad)
            # Storage-blocked / quota-exceeded toggle must still alternate cleanly
            qblk = ctx.new_page()
            qblk.goto(base + "apps/tickletodo-tasks/", wait_until="load")
            blk = qblk.evaluate("""() => {
              const orig = Storage.prototype.setItem;
              Storage.prototype.setItem = function () { throw new DOMException("blocked", "QuotaExceededError"); };
              try {
                const a = document.documentElement.getAttribute("data-look");
                document.getElementById("look").click();
                const b = document.documentElement.getAttribute("data-look");
                document.getElementById("look").click();
                const c = document.documentElement.getAttribute("data-look");
                return [a, b, c];
              } finally { Storage.prototype.setItem = orig; }
            }""")
            check(out, "storage-blocked toggle alternates without repeating", blk[0] != blk[1] and blk[1] != blk[2], blk)
            qblk.close()
            q = ctx.new_page()
            q.goto(base + singles[0] + "/", wait_until="load")
            q.evaluate('localStorage.setItem("hub.prefs.v1", JSON.stringify({schemaVersion:1, look:"black", theme:"atelier", hue:10, size:130}))')
            after = json.loads(q.evaluate('localStorage.getItem("hub.prefs.v1")'))
            check(out, "a page saving look forces Precision slab and clears hue size", after.get("look") == "black" and after.get("theme") == "precision-slab" and after.get("hue") is None and after.get("size") is None, after)
            q.reload(wait_until="load")
            check(out, "stored foreign theme never applies", q.evaluate('document.documentElement.getAttribute("data-omn-theme")') == "precision-slab")
            check(out, "stored look black applies", q.evaluate('document.documentElement.getAttribute("data-look")') == "black")
            pg.evaluate("window.omnevumResetAppearance()")
            q.reload(wait_until="load")
            check(out, "Reset restores system paper look on light context", q.evaluate('document.documentElement.getAttribute("data-look")') == "paper")
            check(out, "Reset keeps Precision slab", q.evaluate('document.documentElement.getAttribute("data-omn-theme")') == "precision-slab")
            dctx = b.new_context(viewport={"width": 390, "height": 844}, color_scheme="dark")
            dpg = dctx.new_page()
            dpg.goto(base, wait_until="load")
            check(out, "fresh dark system preference starts on charcoal", dpg.evaluate('document.documentElement.getAttribute("data-look")') == "charcoal")
            dpg.goto(base + singles[0] + "/", wait_until="load")
            check(out, "fresh dark app follows charcoal default", dpg.evaluate('document.documentElement.getAttribute("data-look")') == "charcoal")
            dpg.click("#look")
            check(out, "dark app #look button toggles to paper and saves", dpg.evaluate('document.documentElement.getAttribute("data-look")') == "paper" and json.loads(dpg.evaluate('localStorage.getItem("hub.prefs.v1")')).get("look") == "paper")
            dctx.close()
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
                "personalize apply always sets Precision slab",
                fix.evaluate('document.documentElement.getAttribute("data-omn-theme")') == "precision-slab",
            )
            fix.close()
            b.close()
    finally:
        srv.shutdown()
    print("personalize tests: %d passed, %d failed" % (sum(out), len(out) - sum(out)))
    return 0 if all(out) else 1


if __name__ == "__main__":
    sys.exit(run_with_retry(run_suite))
