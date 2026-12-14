"""Playwright harness for MeetingMediator. Usage: python test_meetingmediator.py [--url URL]
Default URL is a CSP-stripped scratch copy served on port 8835."""
import sys, os, glob, json, argparse
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ap = argparse.ArgumentParser()
ap.add_argument("--url")
ap.add_argument("--port", type=int, default=8835)
ap.add_argument("--src")
_args = ap.parse_args()
srv = None
if _args.url:
    URL = _args.url
else:
    sys.path.insert(0, os.path.join(HERE, "..", "FlexxFiles"))
    from serve_page import prepare
    src = _args.src or sorted(glob.glob(os.path.join(ROOT, "sources", "apps", "APPS-WORK-AgendaAnchor-v*.html")))[-1]
    srv, URL = prepare(src, _args.port)
res = []


def check(name, ok, info=""):
    res.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + (" | " + str(info) if info else ""))


def setup(pg):
    pg.goto(URL); pg.wait_for_timeout(800)
    pg.fill("#ws-name", "WS"); pg.fill("#ws-owner", "Fac")
    pg.click("text=Create Workspace"); pg.wait_for_timeout(800)
    pg.click("button:has-text('Create Matter')"); pg.wait_for_timeout(300)
    pg.fill("#m-title", "M1")
    pg.click("button:has-text('Create Matter') >> nth=-1"); pg.wait_for_timeout(800)


def to_matter(pg):
    pg.click("text=Open"); pg.wait_for_timeout(500)
    pg.evaluate("()=>{document.querySelectorAll('input[type=radio]').forEach(r=>{if(r.value==='yes')r.click()})}")
    pg.fill("textarea", "ok"); pg.select_option("#s-outcome", "suitable")
    pg.click("#s-save"); pg.wait_for_timeout(800)


def add_p(pg, name):
    pg.click("[data-action=add-participant] >> nth=0"); pg.wait_for_timeout(200)
    pg.fill("#modal-participant-name", name)
    pg.click("[data-action=modal-save-participant]"); pg.wait_for_timeout(500)


def notice(pg):
    return pg.evaluate("document.querySelector('#global-notice')?.innerText||''")


def idb_count(pg, store):
    return pg.evaluate("""s=>new Promise(r=>{const q=indexedDB.open('commonground-suite');q.onsuccess=()=>{const d=q.result;
      const g=d.transaction(s).objectStore(s).count();g.onsuccess=()=>{d.close();r(g.result)}}})""", store)


with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(); pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    setup(pg); to_matter(pg)
    # blank names
    pg.click("[data-action=add-participant] >> nth=0"); pg.wait_for_timeout(200)
    for v in ["", "   "]:
        pg.fill("#modal-participant-name", v)
        pg.click("[data-action=modal-save-participant]"); pg.wait_for_timeout(300)
        txt = pg.evaluate("document.querySelector('.modal-card .form-error')?.innerText||''")
        check("blank name %r shows message" % v, "Enter a name." in txt, txt)
        check("focus kept on name input", pg.evaluate("document.activeElement.id") == "modal-participant-name")
        check("message is a live alert", pg.evaluate("document.querySelector('.modal-card .form-error')?.getAttribute('role')") == "alert")
    check("nothing stored for blank", idb_count(pg, "participants") == 0)
    pg.fill("#modal-participant-name", "Ann")
    pg.click("[data-action=modal-save-participant]"); pg.wait_for_timeout(500)
    check("valid add works", "Participant added" in notice(pg) and idb_count(pg, "participants") == 1)
    pg.reload(); pg.wait_for_timeout(1000)
    check("reload keeps data", idb_count(pg, "participants") == 1)
    # failed write
    if pg.locator("[data-action=add-participant]").count() == 0:
        pg.click("button:text-is('Open')"); pg.wait_for_timeout(500)
    pg.evaluate("()=>{const o=IDBObjectStore.prototype.add;window.__o=o;IDBObjectStore.prototype.add=function(){throw new DOMException('quota','QuotaExceededError')}}")
    pg.click("[data-action=add-participant] >> nth=0"); pg.wait_for_timeout(200)
    pg.fill("#modal-participant-name", "Bob")
    pg.click("[data-action=modal-save-participant]"); pg.wait_for_timeout(600)
    n = notice(pg)
    check("failed write shows Not saved, no success", "Not saved" in n and "added" not in n, n)
    check("failed write kept old store", idb_count(pg, "participants") == 1)
    pg.evaluate("()=>{IDBObjectStore.prototype.add=window.__o}")
    # two tabs adding different records
    pg2 = ctx.new_page(); pg2.goto(URL); pg2.wait_for_timeout(1000)
    pg2.click("button:text-is('Open')"); pg2.wait_for_timeout(600)
    add_p(pg2, "Cy")
    pg.reload(); pg.wait_for_timeout(1000)
    if pg.locator("[data-action=add-participant]").count() == 0:
        pg.click("button:text-is('Open')"); pg.wait_for_timeout(500)
    add_p(pg, "Di")
    check("two tabs adding both kept", idb_count(pg, "participants") == 3)
    # delete in tab 2 while tab 1 has the add dialog open, then stale add in tab 1
    pg2.reload(); pg2.wait_for_timeout(1000)
    if pg2.locator("[data-action=delete-matter]").count() == 0:
        pg2.click("button:text-is('Open')"); pg2.wait_for_timeout(500)
    pg.click("[data-action=add-participant] >> nth=0"); pg.wait_for_timeout(200)
    pg.fill("#modal-participant-name", "Stale")
    pg2.evaluate("document.querySelector('[data-action=delete-matter]').click()"); pg2.wait_for_timeout(300)
    pg2.fill("#modal-delete-phrase", "DELETE"); pg2.click("[data-action=modal-confirm-matter-delete]"); pg2.wait_for_timeout(800)
    pg.click("[data-action=modal-save-participant]"); pg.wait_for_timeout(500)
    n = notice(pg)
    check("stale add after delete: not resurrected, honest message",
          idb_count(pg, "participants") == 0 and ("no longer exists" in n or "Not saved" in n) and "added" not in n, n)
    # import validation
    pg.goto(URL); pg.wait_for_timeout(1000)
    base = {"app": "commonground-suite", "exportVersion": 1, "schemaVersion": 1, "exportedAt": "2026-01-01T00:00:00.000Z",
            "data": {"matterId": "m1", "matter": {"id": "m1", "title": "Imp", "type": "conflict-resolution", "status": "draft",
                                                  "suitabilityState": "pending", "currentPhase": "preparation"},
                     "participants": [{"id": "p1", "matterId": "m1", "displayName": "Zed", "role": "party",
                                      "consent": {"processConsent": True, "recordConsent": True, "shareConsent": True}}],
                     "sessions": [], "commitments": [], "issueNodes": [], "followUps": [], "exportArtifacts": []}}

    def do_import(obj):
        pg.click("text=Settings"); pg.wait_for_timeout(300)
        with pg.expect_file_chooser() as fc:
            pg.click("#import-btn")
        fc.value.set_files(files=[{"name": "x.json", "mimeType": "application/json", "buffer": json.dumps(obj).encode()}])
        pg.wait_for_timeout(1000)
        return notice(pg)

    def mut(f):
        o = json.loads(json.dumps(base)); f(o["data"]); return o

    cases = {
        "name number": lambda d: d["participants"][0].update(displayName=123),
        "title object": lambda d: d["matter"].update(title={"a": 1}),
        "date out of range": lambda d: d.update(sessions=[{"id": "s1", "matterId": "m1", "date": "+275760-09-13T00:00:01.000Z", "participantIds": ["p1"], "agenda": [], "notes": ""}]),
        "bad priority": lambda d: d.update(issueNodes=[{"id": "i1", "matterId": "m1", "label": "x", "notes": "", "priority": "urgent"}]),
        "agenda not array": lambda d: d.update(sessions=[{"id": "s1", "matterId": "m1", "date": "2026-01-01", "participantIds": ["p1"], "agenda": "x", "notes": ""}]),
        "huge string": lambda d: d["participants"][0].update(displayName="x" * 5000),
        "duplicate ids": lambda d: d["participants"].append(dict(d["participants"][0])),
    }
    for k, f in cases.items():
        n = do_import(mut(f))
        check("import rejects " + k, "Import blocked" in n, n[:120])
    n = do_import(base)
    check("valid import works", "Import complete" in n, n)
    check("imported participant stored", idb_count(pg, "participants") == 1)
    check("no page errors", not errs, errs[:2])
    # real export round trip
    ctx2 = b.new_context(accept_downloads=True); q = ctx2.new_page(); setup(q); to_matter(q); add_p(q, "Rae")
    q.click("text=Settings"); q.wait_for_timeout(300)
    with q.expect_download() as dl:
        q.click("#export-all-btn")
    exp = json.load(open(dl.value.path(), encoding="utf-8"))
    pg = q
    n = do_import(exp)
    check("real export re-imports", "Import complete" in n, n[:150])
    ctx2.close()

    # Hostile persisted participant labels are always rendered as text.
    xss_ctx = b.new_context(); xss_page = xss_ctx.new_page()
    setup(xss_page); to_matter(xss_page)
    hostile = '<img src=x onerror="window.__meetingXss=1">'
    add_p(xss_page, hostile)
    rendered = xss_page.evaluate("""hostile=>({text:document.querySelector('#route-outlet').textContent,
      images:document.querySelectorAll('#route-outlet img').length,ran:!!window.__meetingXss})""", hostile)
    check("hostile participant label stays text", hostile in rendered["text"] and rendered["images"] == 0 and not rendered["ran"], rendered)
    xss_ctx.close()

    # BYOAI saves only non-secret settings; a reload requires re-entering the key.
    key_ctx = b.new_context(); key_page = key_ctx.new_page()
    key_page.route("https://**/*", lambda route: route.abort())
    setup(key_page); to_matter(key_page); key_page.wait_for_selector("#byoai-toggle")
    key_page.click("#byoai-toggle"); key_page.wait_for_selector("#byoai-inp-key")
    secret = "test-key-never-persist"
    key_page.fill("#byoai-inp-key", secret)
    key_page.click("#byoai-btn-save"); key_page.wait_for_timeout(300)
    stored_cfg = key_page.evaluate("""()=>({cfg:JSON.parse(sessionStorage.getItem('byoai_config')||'null'),
      values:Object.keys(sessionStorage).map(k=>sessionStorage.getItem(k))})""")
    check("BYOAI configuration stores no API key", stored_cfg["cfg"] is not None and "apiKey" not in stored_cfg["cfg"] and all(secret not in (v or "") for v in stored_cfg["values"]), stored_cfg["cfg"])
    key_page.reload(); key_page.wait_for_timeout(800)
    stored_after_reload = key_page.evaluate("""()=>({cfg:JSON.parse(sessionStorage.getItem('byoai_config')||'null'),
      values:Object.keys(sessionStorage).map(k=>sessionStorage.getItem(k))})""")
    check("BYOAI key stays absent after reload", stored_after_reload["cfg"] is not None and "apiKey" not in stored_after_reload["cfg"] and all(secret not in (v or "") for v in stored_after_reload["values"]), stored_after_reload["cfg"])
    key_ctx.close()
    b.close()
# two-tab cases (lost update, stale edit, refresh, import, reset) live in test_twotab.py
import os, subprocess
rc = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_twotab.py"), "--url", URL]).returncode
if srv:
    srv.shutdown()
check("two-tab suite (test_twotab.py)", rc == 0)
print("RESULT", "ALL PASS" if all(res) else "FAILURES", sum(res), "/", len(res))
sys.exit(0 if all(res) else 1)
