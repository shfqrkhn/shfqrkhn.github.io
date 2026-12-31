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

    _reg_path = os.path.join(ROOT, "..", "builder", "registry.json")
    PINNED = set()
    if os.path.isfile(_reg_path):
        PINNED = {"%s/%s" % (p["kind"], p["slug"]) for p in json.load(open(_reg_path, encoding="utf-8"))["pages"] if p.get("standalone_sha256")}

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
            if rel in PINNED:
                e = [x for x in e if not any(t in x for t in ("Failed to load resource", "net::", "CORS policy", "Refused to connect", "ERR_", "Access to fetch at", "Access to XMLHttpRequest at", "Access to script at"))]
            ok_visit = bool(r) and r.status == 200 and not e and (rel in PINNED or q.locator('a[href="../../"]').count() >= 1)
            if not ok_visit:
                bad.append("%s (status=%s, errs=%s)" % (rel, r.status if r else None, e[:3]))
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
            ok(
                "hub: brand mark is ō blended as ōmnevum",
                pg.evaluate("""() => {
                  const b = document.querySelector('.brand b');
                  if (!b) return false;
                  const mark = getComputedStyle(b, '::before').content.replace(/["']/g, '');
                  return b.getAttribute('aria-label') === 'Omnevum'
                    && mark === 'ō'
                    && b.textContent.trim().toLowerCase() === 'mnevum';
                }"""),
            )
            pg.wait_for_selector("#today:not([hidden])", timeout=TEST_TIMEOUT_MS)
            expected_active = sorted(
                [a["id"] for a in cat["apps"] if not a["archived"] and not a["sensitive"] and a.get("kind") != "courses"]
                + (["course-library"] if any(a.get("kind") == "courses" and not a["archived"] and not a["sensitive"] for a in cat["apps"]) else [])
            )
            actual_active = sorted(pg.locator(".groups a.tile[data-id]").evaluate_all("(els) => els.map(e => e.dataset.id)"))
            expected_arch = sorted(a["id"] for a in cat["apps"] if a["archived"] and not a["sensitive"])
            actual_arch = sorted(pg.locator(".arch a.tile[data-id]").evaluate_all("(els) => els.map(e => e.dataset.id)"))
            ok(
                "hub: consolidated ScrollShed tile replaces course flood, no search box and no filter chips",
                pg.locator(".groups a.tile, .arch a.tile").count() == len(expected_active) + len(expected_arch)
                and pg.locator("#q, .kinds, .find").count() == 0,
            )
            ok(
                "hub: active and archived membership match the catalog with consolidated ScrollShed, archive collapsed by default",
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
                "hub: Settings owns backup and restore",
                pg.evaluate("""() => {
                  const settings = document.getElementById('panel-settings');
                  const m = document.getElementById('omnHubData');
                  const labels = (m && m.textContent) || '';
                  return !!(settings && !settings.hidden && m && settings.contains(m)
                    && labels.indexOf('Back up all apps') >= 0 && labels.indexOf('Restore backup') >= 0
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
                "hub: header owns Look toggle and Settings has no duplicate appearance radios",
                pg.evaluate("""() => {
                  const order = [...document.querySelectorAll('#panel-settings > .omn-settings-block')]
                    .map(el => el.id);
                  const lookBtn = document.getElementById('look');
                  return !!(lookBtn
                    && lookBtn.closest('header .hdr-tools')
                    && !document.getElementById('omnAppearance')
                    && !document.querySelector('input[name=omnLook]')
                    && !document.getElementById('omnAppearReset')
                    && !document.getElementById('omnThemeGrid')
                    && !document.querySelector('[data-omn-theme-pick]')
                    && !document.getElementById('omnHue')
                    && !document.querySelector('input[name=omnSize]')
                    && !document.getElementById('omnResetPrefs')
                    && !document.getElementById('pz')
                    && !document.getElementById('pzd')
                    && order.join() === 'omnPointers');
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
            lost = pg.evaluate("""() => {
              const bad = [];
              for (const letter of 'abcdefghijklmnopqrstuvwxyz') {
                for (let i = 0; i < 3; i++) {
                  document.dispatchEvent(new KeyboardEvent('keydown', {key: letter, bubbles: true}));
                  const at = document.activeElement;
                  if (at && at.matches('a.tile') && at.closest('details:not([open])')) bad.push(letter);
                }
              }
              const open = [...document.querySelectorAll('#panel-apps a.tile')].filter(t => !t.closest('details:not([open])') && t.getClientRects().length);
              const m = open.filter(t => (t.querySelector('.nm') || t).textContent.trim()[0].toLowerCase() === 'm');
              m[m.length - 1].focus();
              document.dispatchEvent(new KeyboardEvent('keydown', {key: 'm', bubbles: true}));
              if (document.activeElement !== m[0]) bad.push('m does not wrap');
              return bad;
            }""")
            ok("hub: letter keys skip closed sections and wrap %s" % lost, not lost)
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
                  const btn = document.getElementById('omnImportData');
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
            restored = pg.evaluate("""async () => {
              const keys = ['accounting-calculators-526c.progress', 'accounting-calculators-526c.look',
                'sbca-3fad.progress', 'cc.view.v1', 'modeltab-view', 'wc26_annex_c', 'wc26_weather',
                'omn.tools.intelinsight-workbench.v1.previous'];
              keys.forEach(k => localStorage.setItem(k, 'kept'));
              await OmnevumVault.setMeta({lastBackup: 'from-file'});
              const file = await OmnevumReset.exportVaultComplete();
              keys.forEach(k => localStorage.removeItem(k));
              await OmnevumVault.setMeta({lastBackup: 'later'});
              const prev = window.confirm;
              window.confirm = () => true;
              const first = await window.omnevumRestorePreflight(file);
              const out = {first, missing: keys.filter(k => localStorage.getItem(k) !== 'kept'),
                           meta: await OmnevumVault.getMeta()};
              await OmnevumVault.set('hub', 'restore-probe', 'newer');
              const newer = JSON.stringify(Object.assign(JSON.parse(file), {schemaVersion: 999}));
              out.future = await window.omnevumRestorePreflight(newer);
              out.direct = await OmnevumVault.importBackup(newer, {replace: true}).then(() => 'taken', () => 'refused');
              out.kept = await OmnevumVault.get('hub', 'restore-probe');
              window.confirm = prev;
              keys.forEach(k => localStorage.removeItem(k));
              await OmnevumVault.remove('hub', 'restore-probe');
              return out;
            }""")
            ok("hub: vault restore returns reader and app keys %s" % restored["missing"],
               restored["first"] == "imported" and not restored["missing"])
            ok("hub: vault restore returns vault metadata %s" % restored["meta"],
               restored["meta"] == {"lastBackup": "from-file"})
            ok("hub: vault restore refuses a newer file version %s" % [restored["future"], restored["direct"], restored["kept"]],
               [restored["future"], restored["direct"], restored["kept"]] == ["invalid", "refused", "newer"])
            db = pg.evaluate("""async () => {
              const app = 'stashsensei-budget', done = r => new Promise((ok, no) => { r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error); });
              const make = indexedDB.open('FrugalFerretDB', 3);
              make.onupgradeneeded = () => {
                const a = make.result.createObjectStore('accounts', {keyPath: 'id', autoIncrement: true});
                a.createIndex('name', 'name', {unique: true});
                make.result.createObjectStore('settings', {keyPath: 'key'});
                make.result.createObjectStore('loose');
              };
              let d = await done(make);
              let t = d.transaction(['accounts', 'settings', 'loose'], 'readwrite');
              t.objectStore('accounts').put({id: 4, name: 'Cash', opened: new Date(0), raw: new Uint8Array([1, 250])});
              t.objectStore('settings').put({key: 'geminiApiKey', value: 'probe-secret'});
              t.objectStore('loose').put({tags: ['x']}, 7);
              await new Promise(ok => t.oncomplete = ok); d.close();
              const read = async () => {
                const d = await done(indexedDB.open('FrugalFerretDB'));
                const t = d.transaction(['accounts', 'settings', 'loose']);
                const a = await done(t.objectStore('accounts').getAll()), s = await done(t.objectStore('settings').getAll()),
                      l = await done(t.objectStore('loose').get(7));
                const out = {version: d.version, rows: a.length, loose: l && l.tags[0],
                  date: a[0] && a[0].opened instanceof Date && a[0].opened.getTime(),
                  bytes: a[0] && a[0].raw instanceof Uint8Array && a[0].raw[1], secrets: s.length,
                  index: d.transaction('accounts').objectStore('accounts').indexNames.contains('name')};
                d.close(); return out;
              };
              const file = await OmnevumReset.exportAppData(app);
              const full = await OmnevumReset.exportVaultComplete();
              await OmnevumReset.resetApp(app);
              const gone = !(await indexedDB.databases()).some(x => x.name === 'FrugalFerretDB');
              const result = await OmnevumReset.importData(file, () => true);
              const after = await read();
              await OmnevumReset.resetApp(app);
              const prev = window.confirm; window.confirm = () => true;
              const fullResult = await window.omnevumRestorePreflight(full);
              window.confirm = prev;
              const afterFull = await read();
              await OmnevumReset.resetApp(app);
              return {gone, result: result.result, after, fullResult, afterFull,
                      leaked: (file + full).includes('probe-secret')};
            }""")
            want = {"version": 3, "rows": 1, "loose": "x", "date": 0, "bytes": 250, "secrets": 0, "index": True}
            ok("hub: app export restores its database %s" % db,
               db["gone"] and db["result"] == "imported" and db["after"] == want)
            ok("hub: vault backup restores app databases", db["fullResult"] == "imported" and db["afterFull"] == want)
            ok("hub: database export leaves out API keys", not db["leaked"])
            pg.set_viewport_size({"width": 390, "height": 800})
            pg.evaluate("""() => localStorage.setItem('hub.yours.v1', JSON.stringify({
              schemaVersion:1,
              pins:['musingmug-journal','stashsensei-budget'],
              recent:[{id:'musingmug-journal',at:'2026-12-11T00:00:00.000Z'}]
            }))""")
            pg.reload(wait_until="networkidle")
            pg.evaluate("window.omnevumShowPanel('today')")
            ok(
                "hub: move controls are at least 44px wide",
                pg.evaluate("""() => {
                  const h = document.querySelector('.yours-move');
                  if (!h) return false;
                  const r = h.getBoundingClientRect();
                  return r.width >= 44;
                }"""),
            )
            pg.evaluate("window.reorderPin('musingmug-journal', 1)")
            ok(
                "hub: move reorders pinned rows and persisted pins",
                pg.evaluate("""() => {
                  const pins = JSON.parse(localStorage.getItem('hub.yours.v1')).pins;
                  const ids = [...document.querySelectorAll('#yoursRows [data-id]')].map(e => e.getAttribute('data-id'));
                  return pins[0]==='stashsensei-budget' && pins[1]==='musingmug-journal'
                    && ids[0]==='stashsensei-budget';
                }"""),
            )
            pg.click('.yours-move[data-dir="down"]')
            ok(
                "hub: move-down button reorders pins",
                pg.evaluate("() => JSON.parse(localStorage.getItem('hub.yours.v1')).pins[0]==='musingmug-journal'"),
            )
            p2 = ctx.new_page()
            p2.goto(pg.url, wait_until="networkidle")
            p2.evaluate("""() => {
              const y = JSON.parse(localStorage.getItem('hub.yours.v1'));
              y.recent = [{id:'stashsensei-budget',at:'2026-12-12T00:00:00.000Z'}].concat(y.recent||[]);
              localStorage.setItem('hub.yours.v1', JSON.stringify(y));
            }""")
            pg.evaluate("window.reorderPin('stashsensei-budget', 0)")
            ok(
                "hub: reorder preserves recent and prefs across two tabs",
                pg.evaluate("""() => {
                  const y = JSON.parse(localStorage.getItem('hub.yours.v1'));
                  return y.pins[0]==='stashsensei-budget'
                    && y.recent.some(r => r.id==='stashsensei-budget')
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
            pg.wait_for_selector("#pv:not([hidden])", timeout=TEST_TIMEOUT_MS)
            wait_visible(nudges.nth(0))
            ok(
                "hub: Today shows all four pieces with no rotation controls",
                all(nudges.nth(n).is_visible() for n in range(4))
                and pg.evaluate("""() => {
                  const t = document.getElementById('today');
                  return !!(t && t.classList.contains('all')
                    && !document.getElementById('va')
                    && !document.getElementById('pp')
                    && !document.getElementById('tc')
                    && !document.querySelector('.dot'));
                }"""),
            )
            ok(
                "hub: every Today piece has readable text",
                nudges.count() == 4
                and all(len(nudges.nth(n).inner_text().strip()) > 10 for n in range(4)),
            )
            ok(
                "hub: pins are rectangular",
                pg.evaluate("""() => {
                  const p = document.querySelector('button.pin');
                  if (!p) return false;
                  const r = getComputedStyle(p).borderRadius;
                  return r === '0px' || r === '0';
                }"""),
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
            ok(
                "hub: Yours sits below Today daily sections",
                pg.evaluate("""() => {
                  const t = document.getElementById('today'), y = document.getElementById('yours');
                  if (!t || !y || y.hidden) return false;
                  return (t.compareDocumentPosition(y) & Node.DOCUMENT_POSITION_FOLLOWING) !== 0
                    && y.getBoundingClientRect().top >= t.getBoundingClientRect().bottom - 1;
                }"""),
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
                pg.evaluate("(function(){var s=document.querySelector('.say'),t=s&&s.querySelector('span'),tr=t&&t.getBoundingClientRect(),sr=s&&s.getBoundingClientRect();return !!(s&&t&&t.getClientRects().length===1&&tr.height<44&&sr.height<=48)})()"),
            )
            pg.set_viewport_size({"width": 320, "height": 800})
            pg.wait_for_function("() => window.innerWidth === 320", timeout=TEST_TIMEOUT_MS)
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
            pg.click('#look')
            ok(
                "hub: header Look button toggles data-look to charcoal",
                pg.get_attribute("html", "data-look") == "charcoal",
            )
            ok(
                "hub: theme stays Precision slab with Look charcoal",
                pg.get_attribute("html", "data-omn-theme") == "precision-slab"
                and pg.evaluate("""() => {
                  const p = JSON.parse(localStorage.getItem('hub.prefs.v1')||'{}');
                  return p.theme === 'precision-slab' && p.look === 'charcoal';
                }"""),
            )
            ok("hub: a toast names the Dark look", pg.inner_text("#toast").startswith("Look: Dark"))
            pg.reload(wait_until="load", timeout=TEST_TIMEOUT_MS)
            ok("hub: saved charcoal survives refresh", pg.get_attribute("html", "data-look") == "charcoal")
            pg.click('#look')
            ok("hub: header Look button toggles back to paper", pg.get_attribute("html", "data-look") == "paper")
            ok("hub: a toast names the Light look", pg.inner_text("#toast").startswith("Look: Light"))
            for k in kinds:
                pg.goto(B + k + "/", wait_until="load", timeout=TEST_TIMEOUT_MS)
                if k == "courses":
                    # The course shelf is part of the Library; its old address moves on there.
                    pg.wait_for_url(B + "library/#courses", timeout=TEST_TIMEOUT_MS)
                    n = pg.evaluate("new Set([...document.querySelectorAll('#courses a[href*=\\'courses/\\']')].map(a => a.href.split('#')[0])).size")
                    ok("group %s lists %d in the Library and has header Look toggle" % (k, n), n == sum(1 for a in cat["apps"] if a["kind"] == k and not a["sensitive"]) and pg.get_attribute("a.ib", "href") == "../" and pg.locator("#look").count() == 1)
                    continue
                n = pg.locator("a.tile").count()
                ok("group %s lists %d and has header Look toggle" % (k, n), n == sum(1 for a in cat["apps"] if a["kind"] == k and not a["sensitive"]) and pg.get_attribute("a.ib", "href") == "../" and pg.locator("#look").count() == 1)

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
                    pg.wait_for_function("() => document.getElementById('verifyStatus').textContent.length > 0", timeout=TEST_TIMEOUT_MS)
                    v = pg.text_content("#verifyStatus")  # it sits under a closed "More"
                    ok("SourceSifter Verify passes on the built page (%s)" % v[:60], v.startswith("PASS"))
            errs[n404:] = [e for e in errs[n404:] if not e.startswith("404 ") and "Failed to load resource" not in e]
            pg.goto(B, wait_until="load", timeout=TEST_TIMEOUT_MS)
            pg.wait_for_function("() => !!navigator.serviceWorker.controller", timeout=TEST_TIMEOUT_MS)
            pg.reload(wait_until="load")
            pg.wait_for_function("() => !!navigator.serviceWorker.controller", timeout=TEST_TIMEOUT_MS)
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