"""Stage 0 rehearsal tests: upgrade-shaped prefs, multi-tab storage, offline, and preserved user records.
Needs Playwright. Run from anywhere: python site/scripts/test_rehearsal.py
Served locally like GitHub Pages. Called from builder/selftest.py when Playwright is installed."""
import functools, http.server, json, os, sys, threading, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("SKIP: Playwright is not installed")
    sys.exit(0)

handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
handler.log_message = lambda *a, **k: None
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d/" % srv.server_address[1]
out = []


def check(name, ok, info=""):
    out.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok or not info else "  " + str(info)))


with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={"width": 390, "height": 800})
    pg = ctx.new_page()
    pg.goto(base)
    pg.wait_for_timeout(600)

    # Legacy hub prefs (no schemaVersion) still load a look.
    pg.evaluate("localStorage.setItem('hub.prefs.v1', JSON.stringify({look:'charcoal'}))")
    pg.reload()
    pg.wait_for_timeout(400)
    check("legacy hub prefs apply a look", pg.get_attribute("html", "data-look") == "charcoal")

    # Multi-tab: second page sees updated prefs after storage write.
    pg2 = ctx.new_page()
    pg2.goto(base)
    pg.evaluate(
        "localStorage.setItem('hub.prefs.v1', JSON.stringify({schemaVersion:1, look:'paper', hue:42, size:115}))"
    )
    time.sleep(0.3)
    pg2.reload()
    pg2.wait_for_timeout(400)
    p2 = json.loads(pg2.evaluate('localStorage.getItem("hub.prefs.v1")') or "{}")
    check("multi-tab reload keeps hub prefs", p2.get("hue") == 42 and p2.get("look") == "paper", p2)

    # Synthetic newer user record must survive navigation (no blanket wipe).
    pg.evaluate("localStorage.setItem('stage0.rehearsal.user.v1', JSON.stringify({schemaVersion:1, note:'keep'}))")
    pg.goto(base + "tools/trendtracker-charts/")
    pg.wait_for_timeout(500)
    pg.goto(base)
    kept = json.loads(pg.evaluate('localStorage.getItem("stage0.rehearsal.user.v1")') or "null")
    check("synthetic user record survives route changes", kept and kept.get("note") == "keep", kept)

    # Offline toggle does not clear hub prefs.
    prefs_before = pg.evaluate('localStorage.getItem("hub.prefs.v1")')
    ctx.set_offline(True)
    pg.goto(base)
    pg.wait_for_timeout(300)
    ctx.set_offline(False)
    pg.wait_for_timeout(200)
    prefs_after = pg.evaluate('localStorage.getItem("hub.prefs.v1")')
    check("offline round trip keeps hub prefs", prefs_before == prefs_after)

    # Worker responds to skip-waiting message without throwing (rehearsal for controlled update).
    pg.goto(base)
    pg.evaluate("navigator.serviceWorker.ready.then(function(r){r.active&&r.active.postMessage({type:'skip-waiting'})})")
    pg.wait_for_timeout(500)
    check("skip-waiting message is accepted", pg.evaluate("!!navigator.serviceWorker.controller"))

    # Export-shaped round trip for hub prefs (JSON copy, not a full app export).
    blob = pg.evaluate(
        """(() => {
          const raw = localStorage.getItem('hub.prefs.v1');
          if (!raw) return null;
          const copy = JSON.parse(raw);
          copy.exported = true;
          localStorage.setItem('hub.prefs.v1', JSON.stringify(copy));
          return copy;
        })()"""
    )
    pg.reload()
    pg.wait_for_timeout(300)
    after = json.loads(pg.evaluate('localStorage.getItem("hub.prefs.v1")') or "{}")
    check("hub prefs restore after reload", after.get("exported") is True and after.get("look"), after)

    b.close()
srv.shutdown()
print("rehearsal tests: %d passed, %d failed" % (sum(out), len(out) - sum(out)))
sys.exit(0 if all(out) else 1)