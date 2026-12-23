"""Smoke for hub 1.4.3 P2 rows: "Last full export" line with a gentle 30-day reminder (key hub.lastexport.v1),
and a ring on each tile the worker has not saved for offline (worker status now lists `missing` page keys).
Part 1 fakes a worker status message (deterministic); part 2 waits for the real worker: after the
background save only pages marked big keep a ring. Served over http on 390 px."""
import datetime, json, pathlib, re, socket, subprocess, sys, time
from playwright.sync_api import sync_playwright

site = pathlib.Path(__file__).resolve().parents[3] / "site"
port = 8852
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"], cwd=str(site),
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
for _ in range(50):
    try:
        socket.create_connection(("127.0.0.1", port), 0.2).close(); break
    except OSError:
        time.sleep(0.1)
sw = (site / "sw.js").read_text(encoding="utf-8")
pages = json.loads(re.search(r"const PAGES = (\{.*?\n\});", sw, re.S).group(1))
big = sorted(k for k, v in pages.items() if v.get("big"))
errors, fails = [], []
def ok(c, m):
    print(("PASS " if c else "FAIL ") + m); (None if c else fails.append(m))
today = datetime.date.today()
try:
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 390, "height": 844}, accept_downloads=True)
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("dialog", lambda d: d.accept())
        url = "http://127.0.0.1:%d/" % port
        pg.goto(url)
        def settings():
            pg.evaluate("window.omnevumShowPanel && window.omnevumShowPanel('settings')")
            pg.wait_for_selector("#omnLastExport")
            return pg.inner_text("#omnLastExport")
        t = settings()
        ok(t == "Last full export: none on this device.", "empty: no nudge without app data: " + t)
        for val, label in [("{bad", "broken JSON"), ('{"day":"2026-02-31"}', "impossible date"), ('{"day":5}', "wrong type")]:
            pg.evaluate("([k,v])=>{localStorage.setItem(k,v);localStorage.setItem('pmquiz.save','{}')}", ["hub.lastexport.v1", val])
            pg.reload(); t = settings()
            ok(t.startswith("Last full export: none on this device. Back up all apps"), label + " read as none, nudge shown: " + t)
        old = (today - datetime.timedelta(days=40)).isoformat()
        pg.evaluate("v=>localStorage.setItem('hub.lastexport.v1',v)", json.dumps({"schemaVersion": 1, "day": old}))
        pg.reload(); t = settings()
        ok(old in t and "(40 days ago)" in t and "over 30 days" in t, "40 days: reminder: " + t)
        recent = (today - datetime.timedelta(days=3)).isoformat()
        pg.evaluate("v=>localStorage.setItem('hub.lastexport.v1',v)", json.dumps({"schemaVersion": 1, "day": recent}))
        pg.reload(); t = settings()
        ok(t == "Last full export: %s (3 days ago)." % recent, "3 days: no reminder: " + t)
        with pg.expect_download() as dl:
            pg.get_by_role("button", name="Back up all apps").click()
        data = json.loads(pathlib.Path(dl.value.path()).read_text(encoding="utf-8"))
        ok(data.get("format") in ("omnevum-export", "omnevum-vault") and isinstance(data.get("localStorage"), dict), "export file parses: %s" % data.get("format"))
        pg.wait_for_timeout(300); t = pg.inner_text("#omnLastExport")
        ok(t == "Last full export: %s (today)." % today.isoformat(), "export updates the line: " + t)
        saved = json.loads(pg.evaluate("localStorage.getItem('hub.lastexport.v1')"))
        ok(saved == {"schemaVersion": 1, "day": today.isoformat()}, "stored day: %s" % saved)
        ok(pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0, "no sideways overflow (settings)")
        # Part 1: fake worker status with a missing list
        pg.evaluate("window.omnevumShowPanel && window.omnevumShowPanel('apps')")
        keys = sorted(pages)[:2]
        pg.context.set_offline(True)  # the rings are shown only while offline
        pg.evaluate("""m=>navigator.serviceWorker.dispatchEvent(new MessageEvent('message',{data:{type:'offline',done:1,total:3,bigPending:0,failed:0,running:false,missing:m}}))""", keys)
        rings = pg.evaluate("[...document.querySelectorAll('a.tile .nos')].map(n=>n.parentElement.getAttribute('href'))")
        ok(sorted(r[2:].rstrip('/') for r in rings) == keys, "rings on the two missing tiles: %s" % rings)
        ok(pg.evaluate("document.getElementById('offTxt').textContent") == "Offline. Saved pages work.", "offline status")
        ok(pg.evaluate("document.querySelector('a.tile .nos .vh').textContent").strip() == "(not saved for offline yet)", "screen-reader text")
        pg.evaluate("""()=>navigator.serviceWorker.dispatchEvent(new MessageEvent('message',{data:{type:'offline',done:3,total:3,bigPending:0,failed:0,running:false,missing:[]}}))""")
        ok(pg.evaluate("document.querySelectorAll('a.tile .nos').length") == 0, "rings removed when saved")
        pg.evaluate("""()=>navigator.serviceWorker.dispatchEvent(new MessageEvent('message',{data:{type:'offline',done:3,total:3,bigPending:0,failed:0,running:false}}))""")
        ok(pg.evaluate("document.querySelectorAll('a.tile .nos').length") == 0, "older worker without a list: no rings")
        # Part 2: real worker. Nothing was visited or chosen, so nothing is saved and every page tile is marked once offline.
        pg.context.set_offline(False)
        pg.reload()
        end = time.time() + 150
        while time.time() < end and pg.evaluate("document.getElementById('off').getAttribute('data-s')") not in ("idle", "ready"):
            time.sleep(1)
        ok(pg.evaluate("document.querySelectorAll('a.tile .nos').length") == 0, "online: no rings")
        pg.context.set_offline(True)
        pg.wait_for_timeout(500)
        rings = sorted(r[2:].rstrip('/') for r in pg.evaluate("[...document.querySelectorAll('a.tile .nos')].map(n=>n.parentElement.getAttribute('href'))"))
        tile_keys = set(r[2:].rstrip('/') for r in pg.evaluate("[...document.querySelectorAll(\"a.tile[href^='./']\")].map(a=>a.getAttribute('href'))"))
        ok(rings == sorted(k for k in pages if k in tile_keys), "real worker, offline: rings on unsaved pages: %s" % rings)
        pg.locator("main").screenshot(path=str(pathlib.Path(__import__("tempfile").gettempdir()) / "hub-rings.png"))
        b.close()
finally:
    srv.terminate(); srv.wait()
ok(not errors, "no page errors " + str(errors[:3]))
print("FAILED" if fails else "OK"); sys.exit(1 if fails else 0)
