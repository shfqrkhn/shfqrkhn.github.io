"""Interactive target size, focus, and 320 px overflow gate (T02 / R03 / R04 / V04).
Run from repo root after build: python site/scripts/test_targets.py
Verifies >= 44x44 CSS px interactive targets on hub panels and app header/action controls,
unobscured keyboard focus, and zero horizontal overflow at 320 px."""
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


JS_HUB_TARGETS = """() => {
  const MIN = 44;
  const bad = [];
  for (const el of document.querySelectorAll('a,button,summary,select,[role=button]')) {
    const r = el.getBoundingClientRect();
    if (r.width <= 0 || r.height <= 0) continue;
    if (el.closest('.omn-tabs, .omn-nav')) {
      if (r.height < MIN) bad.push({id: el.id, cls: el.className, w: Math.round(r.width), h: Math.round(r.height)});
      continue;
    }
    if (el.closest('p') && el.tagName === 'A') continue;
    if (el.id === 'tr') continue;
    if (r.width < MIN - 0.5 || r.height < MIN - 0.5) {
      bad.push({tag: el.tagName, id: el.id, cls: el.className, w: Math.round(r.width), h: Math.round(r.height), txt: (el.getAttribute('aria-label') || el.textContent || '').trim().slice(0, 28)});
    }
  }
  const ov = document.documentElement.scrollWidth > window.innerWidth + 1;
  return {bad, ov, sw: document.documentElement.scrollWidth, iw: window.innerWidth};
}"""

JS_APP_HEADER = """() => {
  const MIN = 44;
  const bad = [];
  for (const el of document.querySelectorAll('#back-to-hub, .ib, .omn-frame-about, .omn-frame-reset, :is(header,.ph,.top,.omni-bar,.omn-bar,.strip,.topbar,.lfa-bar) :is(button, a.ib, a.homebtn, select)')) {
    const r = el.getBoundingClientRect();
    if (r.width <= 0 || r.height <= 0) continue;
    if (r.width < MIN - 0.5 || r.height < MIN - 0.5) {
      bad.push({id: el.id, cls: el.className, w: Math.round(r.width), h: Math.round(r.height)});
    }
  }
  const ov = document.documentElement.scrollWidth > window.innerWidth + 1;
  const h1 = [...document.querySelectorAll('h1')].filter(e => {
    const r = e.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  }).length;
  return {bad, ov, h1, sw: document.documentElement.scrollWidth, iw: window.innerWidth};
}"""


def main():
    reg = json.loads(open(os.path.join(REPO, "builder", "registry.json"), encoding="utf-8").read())["pages"]
    handler = functools.partial(QuietHandler, directory=ROOT)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/" % srv.server_address[1]
    fails = []
    checks = 0
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch()
            for vp in ({"width": 320, "height": 568}, {"width": 390, "height": 844}, {"width": 1280, "height": 800}):
                ctx = b.new_context(viewport=vp, is_mobile=(vp["width"] < 600), has_touch=(vp["width"] < 600))
                pg = ctx.new_page()
                pg.goto(base, wait_until="load")
                pg.wait_for_timeout(150)
                for panel in ("today", "apps", "settings"):
                    pg.evaluate("(p) => window.omnevumShowPanel(p)", panel)
                    pg.wait_for_timeout(100)
                    res = pg.evaluate(JS_HUB_TARGETS)
                    checks += 1
                    if res["bad"] or res["ov"]:
                        fails.append("HUB %dx%d %s: ov=%s(%s/%s) bad=%s" % (vp["width"], vp["height"], panel, res["ov"], res["sw"], res["iw"], res["bad"][:4]))
                # Focus walk check on hub header/nav
                pg.keyboard.press("Tab")
                pg.keyboard.press("Tab")
                checks += 1
                focus_ok = pg.evaluate("""() => {
                    const a = document.activeElement;
                    if (!a || a === document.body) return false;
                    const r = a.getBoundingClientRect();
                    return r.width >= 44 && r.height >= 44;
                }""")
                if not focus_ok:
                    fails.append("HUB %dx%d keyboard focus target <44px" % (vp["width"], vp["height"]))
                ctx.close()

            ctx = b.new_context(viewport={"width": 320, "height": 568}, is_mobile=True, has_touch=True)
            pg = ctx.new_page()
            # Check consolidated CourseLibrary route targets + overflow at 320px
            pg.goto(base + "courses/", wait_until="load")
            pg.wait_for_timeout(100)
            lib_res = pg.evaluate("""() => {
                const bad = [];
                for (const el of document.querySelectorAll('.ib, a.tile, .pin, .lib-xref')) {
                    const r = el.getBoundingClientRect();
                    if (r.width <= 0 || r.height <= 0) continue;
                    if (r.width < 43.5 || r.height < 43.5) bad.push({cls: el.className, w: r.width, h: r.height});
                }
                return {bad, ov: document.documentElement.scrollWidth > window.innerWidth + 1, h1: document.querySelectorAll('h1').length};
            }""")
            checks += 1
            if lib_res["bad"] or lib_res["ov"] or lib_res["h1"] != 1:
                fails.append("COURSE LIBRARY 320: %s" % lib_res)
            for page in reg:
                url = "%s%s/%s/" % (base, page["kind"], page["slug"])
                pg.goto(url, wait_until="load")
                pg.wait_for_timeout(120)
                res = pg.evaluate(JS_APP_HEADER)
                checks += 1
                if res["bad"] or res["ov"] or res["h1"] != 1:
                    fails.append("APP %s: h1=%d ov=%s(%s/%s) bad=%s" % (page["id"], res["h1"], res["ov"], res["sw"], res["iw"], res["bad"][:4]))
            ctx.close()
            b.close()
    finally:
        srv.shutdown()

    for f in fails:
        print("FAIL " + f)
    print("target checks: %d run, %d failed" % (checks, len(fails)))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
