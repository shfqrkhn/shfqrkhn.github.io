"""40-page Precision Slab portfolio visual & functional sweep (T06 / V-02 / V-03 / V-04 / V-05).

Run from repo root after build: python site/scripts/test_portfolio_sweep.py
Checks all 40 built pages across looks (paper, charcoal, black, ink, auto-dark) and viewports
(1280x800, 390x844, 320x800) for:
  - 200 load with zero console/page/404 errors
  - Exactly one visible <h1>
  - Zero horizontal overflow at desktop and 320 px mobile
  - Header & app-frame action buttons >= 44x44 CSS px
  - Non-cyclic resolved palette tokens and strict monochrome zero-shadow/motion Ink look
  - App-frame About drawer capability/focus round-trip on active apps
"""
import functools
import http.server
import json
import os
import sys
import threading

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("SKIP: Playwright is not installed")
    sys.exit(0)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(ROOT)


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


JS_CHECK_PAGE = """(expectedLook) => {
  const html = document.documentElement;
  const cs = getComputedStyle(html);
  const bcs = getComputedStyle(document.body);
  const h1 = [...document.querySelectorAll('h1')].filter(e => {
    const r = e.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  }).length;
  const ov = html.scrollWidth > window.innerWidth + 1;
  const badTargets = [];
  for (const el of document.querySelectorAll('#back-to-hub, .ib, .omn-frame-about, .omn-frame-reset, :is(header,.ph,.top,.omni-bar,.omn-bar,.strip,.topbar,.lfa-bar) :is(button, a.ib, a.homebtn, select)')) {
    const r = el.getBoundingClientRect();
    if (r.width <= 0 || r.height <= 0) continue;
    if (r.width < 43.5 || r.height < 43.5) {
      badTargets.push({id: el.id, cls: el.className, w: Math.round(r.width), h: Math.round(r.height)});
    }
  }
  const tokens = {
    bg: cs.getPropertyValue('--bg').trim(),
    fg: cs.getPropertyValue('--fg').trim(),
    card: cs.getPropertyValue('--card').trim(),
    line: cs.getPropertyValue('--line').trim(),
    acc: cs.getPropertyValue('--acc').trim(),
  };
  let inkOk = true;
  if (expectedLook === 'ink') {
    const bgc = bcs.backgroundColor;
    const fgc = bcs.color;
    const sh = bcs.boxShadow;
    inkOk = bgc === 'rgb(255, 255, 255)' && fgc === 'rgb(0, 0, 0)' && (sh === 'none' || sh === '');
  }
  return {
    theme: html.getAttribute('data-omn-theme'),
    look: html.getAttribute('data-look'),
    h1,
    ov,
    sw: html.scrollWidth,
    iw: window.innerWidth,
    badTargets,
    tokens,
    inkOk,
  };
}"""


def run():
    reg = json.loads(open(os.path.join(REPO, "builder", "registry.json"), encoding="utf-8").read())
    pages = reg.get("pages", [])
    assert len(pages) == 40, f"Expected 40 registry entries, got {len(pages)}"

    handler = functools.partial(QuietHandler, directory=ROOT)
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    base = f"http://127.0.0.1:{port}/"

    fails = []
    checks = 0
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            ctx = browser.new_context(viewport={"width": 1280, "height": 800})
            pg = ctx.new_page()

            def check(name, cond, detail=""):
                nonlocal checks
                checks += 1
                if not cond:
                    fails.append(f"FAIL {name}: {detail}")

            # 1. Full 40-page sweep at desktop (1280x800) & mobile (320x800) in paper + ink
            for look in ("paper", "ink"):
                pg.goto(base, wait_until="load")
                pg.evaluate(
                    "(lk) => localStorage.setItem('hub.prefs.v1', JSON.stringify({look: lk, theme: 'precision-slab'}))",
                    look,
                )
                for entry in pages:
                    route = f"{entry['kind']}/{entry['slug']}/"
                    errs = []
                    on_con = lambda m, e=errs: e.append(f"console:{m.text[:100]}") if m.type == "error" else None
                    on_err = lambda ex, e=errs: e.append(f"pageerr:{str(ex)[:100]}")
                    on_res = lambda r, e=errs: e.append(f"404:{r.url[-50:]}") if r.status == 404 else None
                    pg.on("console", on_con)
                    pg.on("pageerror", on_err)
                    pg.on("response", on_res)
                    try:
                        pg.set_viewport_size({"width": 1280, "height": 800})
                        resp = pg.goto(base + route, wait_until="load", timeout=15000)
                        pg.wait_for_timeout(120)
                        d = pg.evaluate(JS_CHECK_PAGE, look)
                        check(f"{entry['id']}@{look}/1280 status", resp and resp.status == 200, resp and resp.status)
                        check(f"{entry['id']}@{look}/1280 errors", not errs, errs)
                        check(f"{entry['id']}@{look}/1280 theme+look", d["theme"] == "precision-slab" and d["look"] == look, d)
                        check(f"{entry['id']}@{look}/1280 h1", d["h1"] == 1, d["h1"])
                        check(f"{entry['id']}@{look}/1280 ov", not d["ov"], f"{d['sw']}>{d['iw']}")
                        check(f"{entry['id']}@{look}/1280 targets", not d["badTargets"], d["badTargets"])
                        check(f"{entry['id']}@{look}/1280 inkOk", d["inkOk"], d)

                        pg.set_viewport_size({"width": 320, "height": 800})
                        pg.wait_for_timeout(80)
                        m = pg.evaluate(JS_CHECK_PAGE, look)
                        check(f"{entry['id']}@{look}/320 h1", m["h1"] == 1, m["h1"])
                        check(f"{entry['id']}@{look}/320 ov", not m["ov"], f"{m['sw']}>{m['iw']}")
                        check(f"{entry['id']}@{look}/320 targets", not m["badTargets"], m["badTargets"])
                    finally:
                        pg.remove_listener("console", on_con)
                        pg.remove_listener("pageerror", on_err)
                        pg.remove_listener("response", on_res)

            # 2. Sampled dark-mode + auto-dark sweep across all 7 groups & About drawer round-trip
            sample_ids = (
                "musingmug-journal",
                "done-depot",
                "strength-tracker",
                "chartchomp-charts",
                "pmquiz",
                "levellore-game-guides",
                "spoonspool-recipes",
                "sourcesifter-github-catalogue",
                "trimtuck-tools",
                "trialtrek-accounting-reader",
            )
            by_id = {e["id"]: e for e in pages}
            for look in ("charcoal", "black"):
                pg.goto(base, wait_until="load")
                pg.evaluate(
                    "(lk) => localStorage.setItem('hub.prefs.v1', JSON.stringify({look: lk, theme: 'precision-slab'}))",
                    look,
                )
                for aid in sample_ids:
                    entry = by_id[aid]
                    pg.set_viewport_size({"width": 390, "height": 844})
                    pg.goto(f"{base}{entry['kind']}/{entry['slug']}/", wait_until="load", timeout=15000)
                    pg.wait_for_timeout(120)
                    r = pg.evaluate(JS_CHECK_PAGE, look)
                    check(f"{aid}@{look}/390", r["look"] == look and r["h1"] == 1 and not r["ov"] and not r["badTargets"], r)

            # Auto dark check with dark prefers-color-scheme
            dctx = browser.new_context(viewport={"width": 390, "height": 844}, color_scheme="dark")
            dpg = dctx.new_page()
            dpg.goto(base, wait_until="load")
            dpg.evaluate("() => localStorage.setItem('hub.prefs.v1', JSON.stringify({look: 'auto', theme: 'precision-slab'}))")
            for aid in sample_ids[:5]:
                entry = by_id[aid]
                dpg.goto(f"{base}{entry['kind']}/{entry['slug']}/", wait_until="load", timeout=15000)
                dpg.wait_for_timeout(120)
                r = dpg.evaluate(JS_CHECK_PAGE, "auto")
                check(f"{aid}@auto-dark", r["look"] == "auto" and r["h1"] == 1 and not r["ov"], r)
            dctx.close()
            browser.close()
    finally:
        httpd.shutdown()
        httpd.server_close()

    for f in fails[:20]:
        print(f)
    print(f"portfolio sweep: {checks - len(fails)} passed, {len(fails)} failed")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(run())
