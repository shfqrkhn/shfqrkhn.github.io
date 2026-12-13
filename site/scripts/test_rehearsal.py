"""Stage 0 rehearsal tests: upgrade-shaped prefs, multi-tab storage, offline, and preserved user records.
Needs Playwright. Run from anywhere: python site/scripts/test_rehearsal.py
Served locally like GitHub Pages. Called from builder/selftest.py when Playwright is installed."""
import functools, http.server, json, os, sys, threading, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SCRIPT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _SCRIPT)
from ci_playwright_retry import run_with_retry  # noqa: E402
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("SKIP: Playwright is not installed")
    sys.exit(0)


def check(out, name, ok, info=""):
    out.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok or not info else "  " + str(info)))


def poll_eval(pg, expr, timeout_s=10.0, step_s=0.15):
    """Poll via page.evaluate (hub CSP blocks Playwright wait_for_function / eval)."""
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if pg.evaluate(expr):
            return True
        time.sleep(step_s)
    return False


def run_suite():
    out = []
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    handler.log_message = lambda *a, **k: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/" % srv.server_address[1]
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch()
            ctx = b.new_context(viewport={"width": 390, "height": 800}, service_workers="block")
            pg = ctx.new_page()
            pg.goto(base, wait_until="load")
            pg.wait_for_selector("#today", timeout=15000)
            pg.evaluate("localStorage.setItem('hub.prefs.v1', JSON.stringify({look:'charcoal'}))")
            pg.reload(wait_until="load")
            pg.wait_for_selector("#today", timeout=15000)
            check(out, "legacy hub prefs apply a look", pg.get_attribute("html", "data-look") == "charcoal")
            pg2 = ctx.new_page()
            pg2.goto(base, wait_until="load")
            pg.evaluate(
                "localStorage.setItem('hub.prefs.v1', JSON.stringify({schemaVersion:1, look:'paper', theme:'atelier', hue:42, size:115}))"
            )
            poll_eval(
                pg2,
                '(() => { const p = JSON.parse(localStorage.getItem("hub.prefs.v1")||"{}"); return p.look==="paper" && p.theme==="precision-slab"; })()',
                timeout_s=5,
            )
            pg2.reload(wait_until="load")
            p2 = json.loads(pg2.evaluate('localStorage.getItem("hub.prefs.v1")') or "{}")
            check(
                out,
                "multi-tab reload keeps Look and Precision slab",
                p2.get("look") == "paper"
                and p2.get("theme") == "precision-slab"
                and p2.get("hue") is None
                and p2.get("size") is None,
                p2,
            )
            pg.evaluate("localStorage.setItem('stage0.rehearsal.user.v1', JSON.stringify({schemaVersion:1, note:'keep'}))")
            pg.goto(base + "tools/trendtracker-charts/", wait_until="load")
            pg.goto(base, wait_until="load")
            kept = json.loads(pg.evaluate('localStorage.getItem("stage0.rehearsal.user.v1")') or "null")
            check(out, "synthetic user record survives route changes", kept and kept.get("note") == "keep", kept)
            prefs_before = pg.evaluate('localStorage.getItem("hub.prefs.v1")')
            ctx.set_offline(True)
            try:
                pg.goto(base, wait_until="domcontentloaded", timeout=8000)
            except Exception:
                pass
            ctx.set_offline(False)
            pg.reload(wait_until="load", timeout=15000)
            prefs_after = pg.evaluate('localStorage.getItem("hub.prefs.v1")')
            check(out, "offline round trip keeps hub prefs", prefs_before == prefs_after)
            sw_ctx = b.new_context(viewport={"width": 390, "height": 800})
            sw_pg = sw_ctx.new_page()
            try:
                sw_pg.goto(base, wait_until="domcontentloaded", timeout=8000)
            except Exception:
                pass
            sw_ok = sw_pg.evaluate(
                """() => {
  var html = document.documentElement.innerHTML;
  return !html.includes('skip-waiting');
}"""
            )
            check(out, "hub does not wire skip-waiting apply", bool(sw_ok))
            sw_ctx.close()
            pg.evaluate(
                """(() => {
          const raw = localStorage.getItem('hub.prefs.v1');
          if (!raw) return null;
          const copy = JSON.parse(raw);
          copy.exported = true;
          localStorage.setItem('hub.prefs.v1', JSON.stringify(copy));
          return copy;
        })()"""
            )
            pg.reload(wait_until="load")
            after = json.loads(pg.evaluate('localStorage.getItem("hub.prefs.v1")') or "{}")
            check(out, "hub prefs restore after reload", after.get("exported") is True and after.get("look"), after)
            b.close()
    finally:
        srv.shutdown()
    print("rehearsal tests: %d passed, %d failed" % (sum(out), len(out) - sum(out)))
    return 0 if all(out) else 1


if __name__ == "__main__":
    sys.exit(run_with_retry(run_suite))