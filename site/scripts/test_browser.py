"""Browser tests for the site. Needs Playwright (pip install playwright; playwright install chromium). Run by the self-test in CI.
Run from anywhere: python site/scripts/test_browser.py
Serves the repo locally the way GitHub Pages does (including the 404 page) and checks the hub, every group page, every page, the home links,
old-address forwarding and offline use."""
import http.server, json, os, re, sys, threading, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SCRIPT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _SCRIPT)
from ci_browser_shard import kinds_for_shard, runs_hub  # noqa: E402
from ci_playwright_retry import run_with_retry  # noqa: E402

BN = json.load(open(os.path.join(os.path.dirname(ROOT), "builder", "brand.json"), encoding="utf-8"))["name"]
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("SKIP: Playwright is not installed")
    sys.exit(0)

TEST_TIMEOUT_MS = int(os.environ.get("OMNEVUM_TEST_TIMEOUT_MS", "15000"))
VIEWPORTS = [320, 390, 480, 528, 768, 1024, 1280, 1900]


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)

    def log_message(self, *a):
        pass

    def send_error(self, code, message=None, explain=None):
        if code == 404:
            body = open(os.path.join(ROOT, "404.html"), "rb").read()
            self.send_response(404)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            super().send_error(code, message, explain)


def wait_state(pg, states, seconds):
    """Poll the offline status button from outside the page (the hub's strict CSP blocks string evaluation)."""
    end = time.time() + seconds
    while time.time() < end:
        if pg.get_attribute("#off", "data-s") in states:
            return True
        time.sleep(0.25)
    raise TimeoutError("offline status stayed %s" % pg.get_attribute("#off", "data-s"))


def wait_visible(loc, ms=TEST_TIMEOUT_MS):
    loc.wait_for(state="visible", timeout=ms)


def _shard_env():
    shards = int(os.environ.get("OMNEVUM_BROWSER_SHARDS", "1"))
    shard = int(os.environ.get("OMNEVUM_BROWSER_SHARD", "0"))
    if shards <= 1:
        return 0, 1, frozenset(), True
    if shard < 0 or shard >= shards:
        raise ValueError("OMNEVUM_BROWSER_SHARD must be 0..%d" % (shards - 1))
    return shard, shards, kinds_for_shard(shard), runs_hub(shard)


def run_suite():
    out = []
    t0 = time.time()
    shard, shards, kind_set, do_hub = _shard_env()
    if shards > 1:
        print("browser: shard %d/%d kinds %s" % (shard + 1, shards, sorted(kind_set) if kind_set else "all"))

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    B = "http://localhost:%d/" % srv.server_address[1]

    def ok(name, cond):
        out.append((cond, name))
        print(("PASS " if cond else "FAIL ") + name)

    cat = json.loads(
        re.search(r'id="catalogData">(.*?)</script>', open(os.path.join(ROOT, "index.html"), encoding="utf-8").read(), re.S).group(1).replace("<\\/", "</")
    )
    all_pages = [
        (a["kind"], a["address"][2:].rstrip("/"), a["address"].split("/")[-2])
        for a in cat["apps"]
        if not a["sensitive"] and a.get("form") != "remote"
    ]
    kinds = sorted({k for k, _, _ in all_pages})
    if shards <= 1:
        visit = all_pages
    else:
        visit = [p for p in all_pages if p[0] in kind_set]

    def visit_pages(ctx, label, pageset):
        bad = []
        for k, rel, slug in pageset:
            q = ctx.new_page()
            e = []
            q.on("console", lambda m, e=e: e.append(m.text[:80]) if m.type == "error" else None)
            q.on("pageerror", lambda x, e=e: e.append(str(x)[:80]))
            r = q.goto(B + rel + "/", wait_until="load", timeout=TEST_TIMEOUT_MS)
            try:
                q.wait_for_load_state("networkidle", timeout=3000)
            except Exception:
                pass
            if not r or r.status != 200 or e or q.locator('a[href="../../"]').count() < 1:
                bad.append(rel)
            q.close()
        ok(label + " (%s)" % (", ".join(bad) or "all good"), not bad)

    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            ctx = b.new_context(viewport={"width": 390, "height": 800})
            if not do_hub:
                visit_pages(ctx, "shard %d/%d: pages 200, home link" % (shard + 1, shards), visit)
                b.close()
                failed = [n for c, n in out if not c]
                print("browser tests: %d passed, %d failed" % (len(out) - len(failed), len(failed)))
                print("browser wall time: %.1fs shard %d/%d" % (time.time() - t0, shard + 1, shards))
                return 1 if failed else 0

            pg = ctx.new_page()
            errs = []
            pg.on("console", lambda m: errs.append(m.text[:90]) if m.type == "error" else None)
            pg.on("pageerror", lambda e: errs.append(str(e)[:90]))
            pg.on("response", lambda r: errs.append("404 " + r.url[-60:]) if r.status == 404 else None)
            pg.goto(B, wait_until="load", timeout=TEST_TIMEOUT_MS)
            ok(
                "hub: title, pronunciation, no horizontal scroll",
                pg.title() == BN
                and "VEE" in pg.text_content(".say")
                and pg.evaluate("document.documentElement.scrollWidth <= innerWidth"),
            )
            pg.wait_for_selector("#today:not([hidden])", timeout=TEST_TIMEOUT_MS)
            ok(
                "hub: one tile per page, no search box and no filter chips",
                pg.locator(".groups a.tile, .arch a.tile").count() == len(all_pages) and pg.locator("#q, .kinds, .find").count() == 0,
            )
            # Compare actual hub geometry, not CSS strings. Registry membership must agree
            # with the archive flag and each route must remain present exactly once. Counts come from the catalog, not a literal.
            expected_active = sorted(a["id"] for a in cat["apps"] if not a["archived"] and not a["sensitive"] and a.get("form") != "remote")
            actual_active = sorted(pg.locator(".groups a.tile[data-id]").evaluate_all("(els) => els.map(e => e.dataset.id)"))
            expected_arch = sorted(a["id"] for a in cat["apps"] if a["archived"] and not a["sensitive"] and a.get("form") != "remote")
            actual_arch = sorted(pg.locator(".arch a.tile[data-id]").evaluate_all("(els) => els.map(e => e.dataset.id)"))
            ok(
                "hub: active and archived membership match the catalog, archive collapsed by default",
                len(actual_active) == len(expected_active) and len(expected_active) > 0
                and actual_active == expected_active
                and len(actual_arch) == len(expected_arch)
                and actual_arch == expected_arch
                and not (set(actual_active) & set(actual_arch))
                and pg.locator(".arch[open]").count() == 0,
            )
            pg.set_viewport_size({"width": 390, "height": 800})
            ok(
                "hub: mobile tabs expose exactly one panel",
                pg.evaluate("""() => {
                  const tabs = document.querySelector('.omn-tabs');
                  const vis = [...document.querySelectorAll('.omn-panel')].filter(p => !p.hidden);
                  return !!(tabs && getComputedStyle(tabs).display !== 'none' && vis.length === 1);
                }"""),
            )
            pg.click('[data-omn-panel-target="settings"]')
            ok(
                "hub: Settings tab opens settings panel",
                pg.evaluate("() => !document.getElementById('panel-settings').hidden"),
            )
            ok(
                "hub: Settings owns Vault backup and restore",
                pg.evaluate("""() => {
                  const settings = document.getElementById('panel-settings');
                  const m = document.getElementById('rebuildVaultMount');
                  const labels = (m && m.textContent) || '';
                  return !!(settings && !settings.hidden && m && settings.contains(m)
                    && labels.indexOf('Back up') >= 0 && labels.indexOf('Restore') >= 0
                    && !document.getElementById('panel-vault')
                    && !document.querySelector('[data-omn-panel-target="vault"]')
                    && !document.querySelector('[data-omnevum-about]')
                    && !document.getElementById('suggestNext'));
                }"""),
            )
            ok(
                "hub: Settings shows Hub and App Data without a duplicate dialog",
                pg.evaluate("""() => !!document.getElementById('omnHubData')
                  && !document.getElementById('omnAbout')
                  && !document.querySelector('dialog#omnAbout[open]')"""),
            )
            ok(
                "hub: Settings Appearance owns Look Theme and accent controls",
                pg.evaluate("""() => {
                  const order = [...document.querySelectorAll('#panel-settings > .omn-settings-block')]
                    .map(el => el.id);
                  return !!(document.getElementById('omnAppearance')
                    && document.querySelector('input[name=omnLook]')
                    && document.getElementById('omnThemeGrid')
                    && document.querySelectorAll('[data-omn-theme-pick]').length === 13
                    && document.getElementById('omnHue')
                    && document.getElementById('omnAppearReset')
                    && !document.getElementById('omnResetPrefs')
                    && !document.getElementById('look')
                    && !document.getElementById('pz')
                    && !document.getElementById('pzd')
                    && order[0] === 'omnAppearance'
                    && order[1] === 'omnVault'
                    && order[2] === 'omnHubDataBlock');
                }"""),
            )
            ok(
                "hub: Settings shows storage durability controls",
                pg.evaluate("() => !!document.getElementById('protectStorage')"),
            )
            pg.evaluate("window.omnevumShowPanel('today')")
            pg.set_viewport_size({"width": 1000, "height": 800})
            ok(
                "hub: desktop desk exposes nav and main columns",
                pg.evaluate("""() => {
                  const desk = document.querySelector('.omn-desk');
                  const nav = document.querySelector('.omn-nav');
                  const main = document.getElementById('main');
                  return !!(desk && getComputedStyle(desk).display === 'grid'
                    && nav && getComputedStyle(nav).display !== 'none'
                    && main && !document.querySelector('.omn-vault-col')
                    && !document.getElementById('panel-vault')
                    && getComputedStyle(document.querySelector('.omn-tabs')).display === 'none');
                }"""),
            )
            pg.set_viewport_size({"width": 320, "height": 640})
            ok(
                "hub: 320px content clears bottom tabs without overflow",
                pg.evaluate("""() => {
                  const tabs = document.querySelector('.omn-tabs');
                  const main = document.getElementById('main');
                  const clear = main.getBoundingClientRect().bottom <= tabs.getBoundingClientRect().top + 1
                    || parseFloat(getComputedStyle(document.body).paddingBottom) >= tabs.getBoundingClientRect().height;
                  return clear && document.documentElement.scrollWidth <= window.innerWidth + 1;
                }"""),
            )
            pg.set_viewport_size({"width": 390, "height": 800})
            pg.click('[data-omn-panel-target="settings"]')
            pg.set_viewport_size({"width": 1000, "height": 800})
            ok(
                "hub: desktop resize keeps Settings when that was the active panel",
                pg.evaluate("""() => {
                  const settings = document.getElementById('panel-settings');
                  const today = document.getElementById('panel-today');
                  return settings && !settings.hidden && today && today.hidden;
                }"""),
            )
            pg.set_viewport_size({"width": 390, "height": 800})
            pg.evaluate("window.omnevumShowPanel('apps')")
            for width in VIEWPORTS:
                pg.set_viewport_size({"width": width, "height": 800})
                ok("hub: compact layout, zero overflow, and 44px launch targets at %d px" % width, pg.evaluate("""() => {
                    const g=document.querySelector('.groups').getBoundingClientRect();
                    const l=document.querySelector('[data-s=learning]').getBoundingClientRect();
                    const h=document.querySelector('[data-s=health-habits]').getBoundingClientRect();
                    const a=document.querySelector('[data-s=ai-tools]').getBoundingClientRect();
                    const targets=[...document.querySelectorAll('.groups .tile,.groups .pin')];
                    return document.documentElement.scrollWidth<=window.innerWidth &&
                        targets.every(e=>{const r=e.getBoundingClientRect();return r.width>=44&&r.height>=44}) &&
                        l.width>=g.width-1 && l.top>=a.bottom-1 &&
                        (innerWidth<1024||Math.abs(h.top-a.top)<2);
                }"""))
            pg.evaluate("window.omnevumShowPanel('apps')")
            pg.keyboard.type("m")
            ok(
                "hub: first-letter jumps within Apps",
                pg.evaluate("""() => {
                  const el = document.activeElement;
                  return !!(el && el.matches('a.tile') && /\\bm/i.test((el.querySelector('.nm')||el).textContent||''));
                }"""),
            )
            ok(
                "hub: tab panels are keyboard reachable",
                pg.evaluate("""() => {
                  const tabs = [...document.querySelectorAll('.omn-tab, [data-omn-panel-target]')];
                  return tabs.every(t => t.tabIndex >= 0 || t.tagName === 'BUTTON');
                }"""),
            )
            pg.evaluate("window.omnevumShowPanel('settings')")
            ok(
                "hub: restore cancel returns focus to Restore control",
                pg.evaluate("""async () => {
                  const btn = [...document.querySelectorAll('#rebuildVaultMount button')]
                    .find(b => /Restore/i.test(b.textContent));
                  if (!btn || typeof window.omnevumRestorePreflight !== 'function') return false;
                  btn.focus();
                  const prev = window.confirm;
                  window.confirm = () => false;
                  const fixture = JSON.stringify({format:'omnevum-vault',schemaVersion:1,exportedAt:'2026-12-11T00:00:00.000Z',records:[],meta:[],localStorage:{}});
                  await window.omnevumRestorePreflight(fixture);
                  window.confirm = prev;
                  return document.activeElement === btn;
                }"""),
            )
            pg.set_viewport_size({"width": 390, "height": 800})
            pg.evaluate("""() => localStorage.setItem('hub.yours.v1', JSON.stringify({
              schemaVersion:1,
              pins:['musingmug-journal','chartchomp-charts'],
              recent:[{id:'musingmug-journal',at:'2026-12-11T00:00:00.000Z'}]
            }))""")
            pg.reload(wait_until="networkidle")
            pg.evaluate("window.omnevumShowPanel('today')")
            ok(
                "hub: reorder handles are at least 44px",
                pg.evaluate("""() => {
                  const h = document.querySelector('.yours-drag');
                  if (!h) return false;
                  const r = h.getBoundingClientRect();
                  return r.width >= 44 && r.height >= 44;
                }"""),
            )
            pg.evaluate("window.reorderPin('musingmug-journal', 1)")
            ok(
                "hub: drag reorders pinned rows and persisted pins",
                pg.evaluate("""() => {
                  const pins = JSON.parse(localStorage.getItem('hub.yours.v1')).pins;
                  const ids = [...document.querySelectorAll('#yoursRows [data-id]')].map(e => e.getAttribute('data-id'));
                  return pins[0]==='chartchomp-charts' && pins[1]==='musingmug-journal'
                    && ids[0]==='chartchomp-charts';
                }"""),
            )
            pg.focus(".yours-drag")
            pg.keyboard.press("ArrowDown")
            ok(
                "hub: arrow keys reorder pins",
                pg.evaluate("() => JSON.parse(localStorage.getItem('hub.yours.v1')).pins[0]==='musingmug-journal'"),
            )
            p2 = ctx.new_page()
            p2.goto(pg.url, wait_until="networkidle")
            p2.evaluate("""() => {
              const y = JSON.parse(localStorage.getItem('hub.yours.v1'));
              y.recent = [{id:'chartchomp-charts',at:'2026-12-12T00:00:00.000Z'}].concat(y.recent||[]);
              localStorage.setItem('hub.yours.v1', JSON.stringify(y));
            }""")
            pg.evaluate("window.reorderPin('chartchomp-charts', 0)")
            ok(
                "hub: reorder preserves recent and prefs across two tabs",
                pg.evaluate("""() => {
                  const y = JSON.parse(localStorage.getItem('hub.yours.v1'));
                  return y.pins[0]==='chartchomp-charts'
                    && y.recent.some(r => r.id==='chartchomp-charts')
                    && y.recent.some(r => r.id==='musingmug-journal');
                }"""),
            )
            p2.close()
            pg.evaluate("localStorage.removeItem('hub.yours.v1')")
            pg.reload(wait_until="networkidle")
            prev_look = pg.get_attribute("html", "data-look") or "paper"
            pg.set_viewport_size({"width": 320, "height": 800})
            ok("hub: monochrome ink profile (ND-03) uses pure B/W, zero motion, no overflow at 320 px", pg.evaluate("""() => {
                document.documentElement.setAttribute('data-look', 'ink');
                const bs = getComputedStyle(document.body);
                const tile = document.querySelector('.groups a.tile');
                const ts = tile ? getComputedStyle(tile) : null;
                return bs.backgroundColor === 'rgb(255, 255, 255)' &&
                    bs.color === 'rgb(0, 0, 0)' &&
                    bs.animationName === 'none' &&
                    (!ts || (ts.transitionProperty === 'none' && ts.animationName === 'none')) &&
                    document.documentElement.scrollWidth <= window.innerWidth;
            }"""))
            pg.evaluate("(v) => document.documentElement.setAttribute('data-look', v)", prev_look)
            pg.set_viewport_size({"width": 390, "height": 800})
            pg.evaluate("window.omnevumShowPanel('today')")
            nudges = pg.locator(".nudge")
            pg.wait_for_selector("#tc:not([hidden])", timeout=TEST_TIMEOUT_MS)
            wait_visible(nudges.nth(0))
            ok(
                "hub: Today defaults to View all with all four pieces",
                all(nudges.nth(n).is_visible() for n in range(4))
                and pg.get_attribute("#va", "aria-pressed") == "true"
                and pg.evaluate("() => document.getElementById('today').classList.contains('all')"),
            )
            pg.click("#va")
            pg.wait_for_function(
                """() => {
                  const nodes = document.querySelectorAll('.slides>.nudge');
                  let visible = 0;
                  nodes.forEach((el) => {
                    const r = el.getBoundingClientRect();
                    const s = getComputedStyle(el);
                    if (r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && parseFloat(s.opacity) > 0.05) visible++;
                  });
                  return visible === 1 && document.getElementById('va').getAttribute('aria-pressed') === 'false';
                }""",
                timeout=TEST_TIMEOUT_MS,
            )
            ok(
                "hub: Return to one is saved in hub.today.v1",
                json.loads(pg.evaluate("localStorage.getItem('hub.today.v1')") or "{}").get("all") is False,
            )
            seen4 = []
            for n in range(4):
                pg.click("#d%d" % n)
                wait_visible(nudges.nth(n))
                pg.wait_for_function(
                    """(idx) => {
                      const nodes = document.querySelectorAll('.slides>.nudge');
                      let visible = 0, activeOk = false;
                      nodes.forEach((el, i) => {
                        const r = el.getBoundingClientRect();
                        const s = getComputedStyle(el);
                        const shown = r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && parseFloat(s.opacity) > 0.05;
                        if (shown) { visible++; if (i === idx) activeOk = true; }
                      });
                      return visible === 1 && activeOk;
                    }""",
                    arg=n,
                    timeout=TEST_TIMEOUT_MS,
                )
                seen4.append(
                    nudges.nth(n).is_visible()
                    and len(nudges.nth(n).inner_text().strip()) > 10
                )
            ok(
                "hub: Return to one shows one piece at a time and every piece is reachable from its indicator, each with text",
                nudges.count() == 4 and all(seen4),
            )
            ok(
                "hub: no Today piece is clipped (the card is as tall as the tallest)",
                pg.evaluate(
                    "(function(){var s=document.getElementById('slides').getBoundingClientRect().height;return [].every.call(document.querySelectorAll('.slides>.nudge'),function(n){return n.scrollHeight<=s+1})})()"
                ),
            )
            held = pg.get_attribute("#pp", "aria-label")
            pg.click("#pp")
            running = pg.get_attribute("#pp", "aria-label")
            pg.click("#pp")
            ok(
                "hub: a chosen piece holds rotation; Play resumes; Pause offers Play and is remembered",
                held == "Play rotation"
                and running == "Pause rotation"
                and pg.get_attribute("#pp", "aria-label") == "Play rotation"
                and json.loads(pg.evaluate("localStorage.getItem('hub.today.v1')") or "{}").get("paused") is True
                and json.loads(pg.evaluate("localStorage.getItem('hub.today.v1')") or "{}").get("all") is False,
            )
            pg.reload(wait_until="load", timeout=TEST_TIMEOUT_MS)
            pg.wait_for_selector("#tc:not([hidden])", timeout=TEST_TIMEOUT_MS)
            nudges = pg.locator(".nudge")
            pg.wait_for_function(
                """() => {
                  const nodes = document.querySelectorAll('.slides>.nudge');
                  let visible = 0;
                  nodes.forEach((el) => {
                    const r = el.getBoundingClientRect();
                    const s = getComputedStyle(el);
                    if (r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && parseFloat(s.opacity) > 0.05) visible++;
                  });
                  return visible === 1 && document.getElementById('va').getAttribute('aria-pressed') === 'false';
                }""",
                timeout=TEST_TIMEOUT_MS,
            )
            ok(
                "hub: collapsed Today (Return to one) survives refresh",
                pg.get_attribute("#va", "aria-pressed") == "false"
                and not pg.evaluate("() => document.getElementById('today').classList.contains('all')")
                and json.loads(pg.evaluate("localStorage.getItem('hub.today.v1')") or "{}").get("paused") is True,
            )
            pg.click("#va")
            wait_visible(nudges.nth(0))
            ok(
                "hub: View all again shows all four pieces",
                all(nudges.nth(n).is_visible() for n in range(4)) and pg.get_attribute("#va", "aria-pressed") == "true",
            )
            ok(
                "hub: View all is saved in hub.today.v1",
                json.loads(pg.evaluate("localStorage.getItem('hub.today.v1')") or "{}").get("all") is True,
            )
            nj = b.new_context(viewport={"width": 390, "height": 800}, java_script_enabled=False).new_page()
            nj.goto(B, wait_until="load", timeout=TEST_TIMEOUT_MS)
            ok(
                "hub: without script all four pieces and their date still read in full",
                all(nj.locator(".nudge").nth(n).is_visible() for n in range(4)) and len(nj.inner_text("#dt").strip()) > 8,
            )
            nj.context.close()
            ok(
                "hub: the Today card sits above the topic sections",
                pg.evaluate(
                    "(function(){var t=document.getElementById('today'),s=document.querySelector('main .groups .sec');return !!t&&!!s&&(t.compareDocumentPosition(s)&Node.DOCUMENT_POSITION_FOLLOWING)!==0})()"
                ),
            )
            ok(
                "hub: Today uses omn-today without legacy today class",
                pg.evaluate("""() => {
                  const t = document.getElementById('today');
                  return t && t.classList.contains('omn-today') && !t.classList.contains('today');
                }"""),
            )
            ok(
                "hub: offline status uses omn-pill",
                pg.evaluate("() => document.getElementById('off').classList.contains('omn-pill')"),
            )
            ctx_vt = b.new_context(viewport={"width": 390, "height": 800})
            ctx_vt.add_init_script(
                """document.startViewTransition = (cb) => { window.__vtCalls = (window.__vtCalls||0)+1; cb(); return { finished: Promise.resolve() }; };"""
            )
            pvt = ctx_vt.new_page()
            pvt.goto(B, wait_until="networkidle")
            pvt.evaluate("window.omnevumShowPanel('today')")
            pvt.wait_for_selector("#tc:not([hidden])", timeout=TEST_TIMEOUT_MS)
            pvt.click("#va")
            wait_visible(pvt.locator(".dot").nth(1))
            pvt.click(".dot >> nth=1")
            ok("hub: normal slide navigation starts one view transition", pvt.evaluate("() => window.__vtCalls >= 1"))
            ctx_rm = b.new_context(viewport={"width": 390, "height": 800}, reduced_motion="reduce")
            ctx_rm.add_init_script(
                """document.startViewTransition = (cb) => { window.__vtCalls = (window.__vtCalls||0)+1; cb(); return { finished: Promise.resolve() }; };"""
            )
            prm = ctx_rm.new_page()
            prm.goto(B, wait_until="networkidle")
            prm.wait_for_selector("#tc:not([hidden])", timeout=TEST_TIMEOUT_MS)
            prm.click("#va")
            wait_visible(prm.locator(".dot").nth(1))
            prm.click(".dot >> nth=1")
            ok("hub: reduced motion bypasses view transitions", prm.evaluate("() => (window.__vtCalls||0) === 0"))
            pvt.evaluate("document.documentElement.setAttribute('data-look','ink'); window.__vtCalls=0")
            wait_visible(pvt.locator(".dot").nth(2))
            pvt.click(".dot >> nth=2")
            ok("hub: Ink bypasses view transitions", pvt.evaluate("() => (window.__vtCalls||0) === 0"))
            ctx_vt.close()
            ctx_rm.close()
            ctx_b = b.new_context(viewport={"width": 390, "height": 800})
            ctx_b.add_init_script(
                """window.__badge = []; navigator.setAppBadge = (n) => { window.__badge.push(['set', n]); return Promise.resolve(); }; navigator.clearAppBadge = () => { window.__badge.push(['clear']); return Promise.resolve(); };"""
            )
            pb = ctx_b.new_page()
            pb.goto(B, wait_until="networkidle")
            pb.evaluate("window.setWaitingBadge(true)")
            pb.evaluate("window.setWaitingBadge(false)")
            ok(
                "hub: waiting worker sets badge and controller change clears it",
                pb.evaluate("() => JSON.stringify(window.__badge) === JSON.stringify([['set',1],['clear']])"),
            )
            ctx_b.close()
            ok("hub: Yours stays hidden until something is saved", pg.evaluate("document.getElementById('yours').hidden") is True)
            pg.evaluate("localStorage.setItem('hub.yours.v1',JSON.stringify({schemaVersion:1,pins:['widgetwhisperer-care-guides'],recent:[]}))")
            pg.reload(wait_until="load")
            ok(
                "hub: Yours shows pinned apps",
                pg.evaluate("!document.getElementById('yours').hidden") and pg.locator("#yoursRows a.tile").count() == 1,
            )
            pg.evaluate("localStorage.removeItem('hub.yours.v1')")
            pg.reload(wait_until="networkidle")
            ok(
                "hub: empty yours still switches Today Apps Settings tabs",
                pg.evaluate("""() => {
                  if (document.getElementById('suggestNext')) return false;
                  const targets = ['today', 'apps', 'settings'];
                  for (const t of targets) {
                    const btn = document.querySelector('[data-omn-panel-target="' + t + '"]');
                    if (!btn) return false;
                    btn.click();
                  }
                  return !document.querySelector('[data-omn-panel-target="vault"]');
                }"""),
            )
            pg.evaluate(
                "localStorage.setItem('hub.yours.v1', JSON.stringify({schemaVersion:1,pins:[],recent:["
                "{id:'musingmug-journal',at:'2026-12-11T00:00:00.000Z'}]}))"
            )
            pg.reload(wait_until="networkidle")
            ok(
                "hub: recent apps surface in Yours only, not a Suggest card",
                pg.evaluate("""() => {
                  if (document.getElementById('suggestNext') || document.querySelector('.omn-suggest')) return false;
                  const yours = document.getElementById('yours');
                  const tile = document.querySelector('#yoursRows a.tile[data-id="musingmug-journal"]');
                  return !!(yours && !yours.hidden && tile);
                }"""),
            )
            ok(
                "hub: the pronunciation stays on one line",
                pg.evaluate("(function(){var r=document.querySelector('.say').getBoundingClientRect();return r.height<44})()"),
            )
            pg.set_viewport_size({"width": 320, "height": 800})
            pg.wait_for_function("window.innerWidth === 320", timeout=TEST_TIMEOUT_MS)
            ok(
                "hub: at 320 px the name never runs under the header buttons",
                pg.evaluate(
                    "(function(){var b=document.querySelector('.brand').getBoundingClientRect(),w=document.querySelector('.brand b');return w.scrollWidth<=w.clientWidth+1&&[].every.call(document.querySelectorAll('header .hdr-tools .ib'),function(x){var r=x.getBoundingClientRect();return !x.offsetParent||r.left>=b.right-1||r.top>=b.bottom-1})})()"
                ),
            )
            pg.set_viewport_size({"width": 390, "height": 800})
            clip = pg.evaluate(
                """(function(){var bad=[];document.querySelectorAll('.tile,.ib,summary').forEach(function(el){var p=el.parentElement;while(p&&p!==document.body){var c=getComputedStyle(p);if(/paint|strict|content/.test(c.contain)||c.contentVisibility==='auto'||(c.overflowX!=='visible'&&p.tagName!=='MAIN')||(c.overflowY!=='visible'&&p.tagName!=='MAIN')){bad.push((el.id||el.className)+' inside '+(p.id||p.className||p.tagName));break}p=p.parentElement}});return bad.slice(0,3)})()"""
            )
            ok("hub: no focus or selection outline can be clipped %s" % clip, not clip)
            pg.evaluate("window.omnevumShowPanel('settings')")
            pg.click('input[name=omnLook][value="charcoal"]')
            ok(
                "hub: Settings Look sets data-look",
                pg.get_attribute("html", "data-look") == "charcoal",
            )
            pg.click('[data-omn-theme-pick="isometric"]')
            ok(
                "hub: Settings Theme sets data-omn-theme",
                pg.get_attribute("html", "data-omn-theme") == "isometric"
                and pg.evaluate("""() => {
                  const p = JSON.parse(localStorage.getItem('hub.prefs.v1')||'{}');
                  return p.theme === 'isometric' && p.look === 'charcoal';
                }"""),
            )
            ok("hub: a toast names the theme", "Theme: Isometric" in pg.inner_text("#toast"))
            pg.click('input[name=omnLook][value="auto"]')
            ok("hub: a toast names the look", pg.inner_text("#toast").startswith("Look: Auto"))
            for k in kinds:
                pg.goto(B + k + "/", wait_until="load", timeout=TEST_TIMEOUT_MS)
                n = pg.locator("a.tile").count()
                ok("group %s lists %d" % (k, n), n == sum(1 for x, _, _ in all_pages if x == k) and pg.get_attribute("a.ib", "href") == "../")

            shard_visit = visit if shards > 1 else all_pages
            visit_pages(ctx, "every page: 200, no errors, home link", shard_visit)

            k, rel, slug = (all_pages)[0]
            pg.goto(B + rel + "/", wait_until="load", timeout=TEST_TIMEOUT_MS)
            pg.locator('a[href="../../"]').first.click()
            pg.wait_for_load_state("load", timeout=TEST_TIMEOUT_MS)
            ok("home link lands on the hub", pg.url.rstrip("/") + "/" == B.rstrip("/") + "/")
            n404 = len(errs)
            pg.goto(B + slug + "/", wait_until="load", timeout=TEST_TIMEOUT_MS)
            pg.wait_for_url(B + rel + "/", timeout=TEST_TIMEOUT_MS)
            ok("old flat address forwards", True)
            fwd = json.loads(re.search(r"var m=(\{.*?\}),h=", open(os.path.join(ROOT, "404.html"), encoding="utf-8").read(), re.S).group(1))
            olds = [(k, v) for k, v in fwd.items() if "/" in k and k != v][:3]
            for k, v in olds:
                pg.goto(B + k + "/", wait_until="load", timeout=TEST_TIMEOUT_MS)
                pg.wait_for_url(B + v + "/", timeout=TEST_TIMEOUT_MS)
            ok("%d renamed addresses forward to the new ones" % len(olds), True)
            pg.goto(B + "no-such-page-xyz/", wait_until="load", timeout=TEST_TIMEOUT_MS)
            ok("unknown address shows the 404 page", pg.locator('a[href="/"]').count() == 1)
            for k, rel, slug in all_pages:
                if rel.endswith("sourcesifter-github-catalogue"):
                    pg.goto(B + rel + "/", wait_until="load", timeout=TEST_TIMEOUT_MS)
                    pg.evaluate("document.getElementById('verify').click()")
                    pg.wait_for_function("document.getElementById('verifyStatus').textContent.length > 0", timeout=TEST_TIMEOUT_MS)
                    v = pg.inner_text("#verifyStatus")
                    ok("SourceSifter Verify passes on the built page (%s)" % v[:60], v.startswith("PASS"))
            errs[n404:] = [e for e in errs[n404:] if not e.startswith("404 ") and "Failed to load resource" not in e]
            pg.goto(B, wait_until="load", timeout=TEST_TIMEOUT_MS)
            pg.wait_for_function("!!navigator.serviceWorker.controller", timeout=TEST_TIMEOUT_MS)
            pg.reload(wait_until="load")
            pg.wait_for_function("!!navigator.serviceWorker.controller", timeout=TEST_TIMEOUT_MS)
            ok("offline worker controls the page", pg.evaluate("!!navigator.serviceWorker.controller"))
            pg.evaluate("navigator.serviceWorker.ready.then(function(r){r.active.postMessage({type:'precache',big:true})})")
            precache_wait = 150 if os.environ.get("CI") else 180
            try:
                wait_state(pg, ("ready",), precache_wait)
                ok("every page is saved for offline", True)
            except Exception:
                ok("every page is saved for offline (state: %s)" % pg.get_attribute("#off", "data-s"), False)
            ctx.set_offline(True)
            pg.goto(B, wait_until="load", timeout=TEST_TIMEOUT_MS)
            ok("hub works offline", pg.title() == BN)
            pg.goto(B + kinds[0] + "/", wait_until="domcontentloaded", timeout=TEST_TIMEOUT_MS)
            ok("group page works offline", pg.locator("a.tile").count() >= 1)
            lost = []
            for k, rel, slug in all_pages:
                q = ctx.new_page()
                try:
                    q.goto(B + rel + "/", wait_until="domcontentloaded", timeout=TEST_TIMEOUT_MS)
                    if q.title() in ("", BN) or len(q.content()) < 3000:
                        lost.append(rel)
                except Exception:
                    lost.append(rel)
                q.close()
            ok("all %d pages open offline (%s)" % (len(all_pages), ", ".join(lost) or "none missing"), not lost)
            ok("offline status shows offline", (pg.goto(B, wait_until="load", timeout=TEST_TIMEOUT_MS), pg.get_attribute("#off", "data-s"))[1] == "out")
            ctx.set_offline(False)
            mf = json.loads(open(os.path.join(ROOT, "manifest.webmanifest"), encoding="utf-8").read())
            ok(
                "manifest: name, standalone, 192 and 512 icons, maskable, shortcuts",
                mf["display"] == "standalone"
                and {"192x192", "512x512"} <= {i["sizes"] for i in mf["icons"]}
                and any(i["purpose"] == "maskable" for i in mf["icons"])
                and len(mf["shortcuts"]) >= 1,
            )
            try:
                cdp = ctx.new_cdp_session(pg)
                pg.goto(B, wait_until="load", timeout=TEST_TIMEOUT_MS)
                errs_inst = cdp.send("Page.getInstallabilityErrors").get("installabilityErrors", [])
                ok("browser reports no install problems %s" % [e["errorId"] for e in errs_inst][:3], not errs_inst)
            except Exception as e:
                print("SKIP installability check (%s)" % str(e)[:60])
            ctx.set_offline(True)
            ok("no console errors %s" % errs[:2], not errs)
            b.close()
    finally:
        srv.shutdown()

    failed = [n for c, n in out if not c]
    print("browser tests: %d passed, %d failed" % (len(out) - len(failed), len(failed)))
    print("browser wall time: %.1fs shard %d/%d" % (time.time() - t0, shard + 1, shards))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(run_with_retry(run_suite))