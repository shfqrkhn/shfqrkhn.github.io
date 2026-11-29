"""Playwright harness for MeetingMediator. Usage: python test_meetingmediator.py [--url URL]
Default URL is a CSP-stripped scratch copy served on port 8835."""
import sys, json, argparse
from playwright.sync_api import sync_playwright
ap = argparse.ArgumentParser()
ap.add_argument("--url", default="http://127.0.0.1:8835/APPS-WORK-MeetingMediator-v0.5.3.html")
URL = ap.parse_args().url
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
    pg.click("text=Complete & Lock Assessment"); pg.wait_for_timeout(800)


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
    pg.click("text=Open"); pg.wait_for_timeout(500)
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
    pg2.click("text=Open"); pg2.wait_for_timeout(600)
    add_p(pg2, "Cy")
    pg.reload(); pg.wait_for_timeout(1000); pg.click("text=Open"); pg.wait_for_timeout(500)
    add_p(pg, "Di")
    check("two tabs adding both kept", idb_count(pg, "participants") == 3)
    # delete in tab 2 while tab 1 has the add dialog open, then stale add in tab 1
    pg2.reload(); pg2.wait_for_timeout(1000); pg2.click("text=Open"); pg2.wait_for_timeout(500)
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
                     "participants": [{"id": "p1", "matterId": "m1", "displayName": "Zed", "role": "party"}],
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
    b.close()
# two-tab cases (lost update, stale edit, refresh, import, reset) live in test_twotab.py
import os, subprocess
rc = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_twotab.py"), "--url", URL]).returncode
check("two-tab suite (test_twotab.py)", rc == 0)
print("RESULT", "ALL PASS" if all(res) else "FAILURES", sum(res), "/", len(res))
sys.exit(0 if all(res) else 1)
