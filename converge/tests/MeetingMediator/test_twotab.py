"""Two-tab tests for MeetingMediator: lost update, stale edit, delete, refresh, import, reset.
Usage: python test_twotab.py [--url URL]. Without --url it serves its own CSP-stripped scratch copy."""
import sys, json, argparse
from playwright.sync_api import sync_playwright
ap = argparse.ArgumentParser()
ap.add_argument("--url", default="")
URL = ap.parse_args().url
if not URL:
    import os
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    from _serve import serve_until_exit
    URL = serve_until_exit("APPS-WORK-AgendaAnchor-v*.html")
res = []
NOBC = "try{delete window.BroadcastChannel;window.BroadcastChannel=undefined}catch(e){}"


def check(name, ok, info=""):
    res.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + (" | " + str(info) if info else ""), flush=True)


def W(pg, ms=400): pg.wait_for_timeout(ms)


def notice(pg): return pg.evaluate("document.querySelector('#global-notice')?.innerText||''")


def rows(pg, store):
    return pg.evaluate("""s=>new Promise(r=>{const q=indexedDB.open('commonground-suite');q.onsuccess=()=>{const d=q.result;
      if(!d.objectStoreNames.contains(s)){d.close();r([]);return}
      const g=d.transaction(s).objectStore(s).getAll();g.onsuccess=()=>{d.close();r(g.result)}}})""", store)


def route(pg, r):
    pg.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)")
    ok = pg.evaluate("r=>{const b=document.querySelector('button[data-route='+r+']');if(b){b.click();return true}return false}", r)
    if not ok and r != "matter-detail":
        pg.evaluate("()=>{const b=document.querySelector('button[data-route=matter-detail]');b&&b.click()}"); W(pg)
        pg.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)")
        ok = pg.evaluate("r=>{const b=document.querySelector('button[data-route='+r+']');if(b){b.click();return true}return false}", r)
    if not ok: print("  (no route button for", r, ")")
    W(pg)


def setup(pg):
    pg.goto(URL); W(pg, 800)
    pg.fill("#ws-name", "WS"); pg.fill("#ws-owner", "Fac")
    pg.click("text=Create Workspace"); W(pg, 800)
    pg.click("button:has-text('Create Matter')"); W(pg, 300)
    pg.fill("#m-title", "M1")
    pg.click("button:has-text('Create Matter') >> nth=-1"); W(pg, 800)


def lock(pg):
    pg.evaluate("()=>{document.querySelectorAll('input[type=radio]').forEach(r=>{if(r.value==='yes')r.click()})}")
    pg.fill("#s-notes", "ok"); pg.select_option("#s-outcome", "suitable")
    pg.click("#s-save"); W(pg, 800)


def open_m(pg, nth=0):
    pg.click(f"text=Open >> nth={nth}"); W(pg, 600)


def add_issue(pg, label, notes):
    pg.query_selector("#issue-label") or route(pg, "issue-map"); pg.fill("#issue-label", label); pg.fill("#issue-notes", notes)
    pg.click("button:has-text('Add Issue')"); W(pg)


def edit_issue(pg, label=None, notes=None, save=True):
    pg.click("[data-action=edit-issue] >> nth=0"); W(pg, 300)
    if label is not None: pg.fill("#modal-issue-label", label)
    if notes is not None: pg.fill("#modal-issue-notes", notes)
    if save: pg.click("[data-action=modal-save-issue]"); W(pg, 500)


def modal_open(pg): return pg.evaluate("!!document.querySelector('.modal-card')")


def two(b, nobc=False, demo=False):
    c = b.new_context(); c.set_default_timeout(8000)
    if nobc: c.add_init_script(NOBC)
    A = c.new_page(); errs = []
    A.on("pageerror", lambda e: errs.append(str(e)))
    setup(A)
    if demo:
        route(A, "settings"); A.evaluate("document.querySelector('[data-action=populate-demo-data]').click()"); W(A, 1500)
    else:
        open_m(A); lock(A)
    B = c.new_page(); B.on("pageerror", lambda e: errs.append(str(e)))
    B.goto(URL); W(B, 900)
    return c, A, B, errs


with sync_playwright() as p:
    b = p.chromium.launch()

    # 1 single tab: edit same issue twice in a row
    c, A, B, errs = two(b); B.close()
    add_issue(A, "Boundary", "initial")
    edit_issue(A, label="L1"); edit_issue(A, notes="N2")
    r = rows(A, "issueNodes")
    check("single tab: two edits in a row both saved", len(r) == 1 and r[0]["label"] == "L1" and r[0]["notes"] == "N2" and not modal_open(A), [(x["label"], x["notes"]) for x in r])
    check("single tab: no error notice", "Not saved" not in notice(A), notice(A))
    edit_issue(A)  # no change
    check("single tab: save with no change closes, no write", not modal_open(A) and rows(A, "issueNodes")[0]["updatedAt"] == r[0]["updatedAt"])
    A.reload(); W(A, 1000)
    check("reload keeps edits", rows(A, "issueNodes")[0]["notes"] == "N2")
    check("single tab: no page errors", not errs, errs[:2]); c.close()

    # 2 lost update: B dialog open, A saves notes, B saves label
    c, A, B, errs = two(b)
    add_issue(A, "Boundary", "initial")
    open_m(B); route(B, "issue-map"); edit_issue(B, label="Label from B", save=False)
    edit_issue(A, notes="NOTES FROM A")
    B.click("[data-action=modal-save-issue]"); W(B, 600)
    r = rows(A, "issueNodes")
    check("lost update: A's notes kept", r[0]["notes"] == "NOTES FROM A" and r[0]["label"] == "Boundary", [(x["label"], x["notes"]) for x in r])
    check("lost update: B told Not saved, dialog kept with typed text",
          modal_open(B) and B.input_value("#modal-issue-label") == "Label from B" and "Not saved" in B.inner_text(".modal-card"), notice(B))
    check("lost update: no success notice in B", "Not saved" in notice(B), notice(B))
    B.click("[data-action=modal-cancel]"); W(B, 600)
    check("after cancel B list shows latest", "NOTES FROM A" in B.inner_text("#route-outlet"))
    edit_issue(B, label="Label from B")
    r = rows(A, "issueNodes")
    check("B retry after refresh merges both", r[0]["label"] == "Label from B" and r[0]["notes"] == "NOTES FROM A" and not modal_open(B), [(x["label"], x["notes"]) for x in r])
    check("no page errors", not errs, errs[:2]); c.close()

    # 3 same without BroadcastChannel (stale list, dialog opened after A saved)
    c, A, B, errs = two(b, nobc=True)
    add_issue(A, "Boundary", "initial")
    open_m(B); route(B, "issue-map")
    edit_issue(A, notes="NOTES FROM A")
    edit_issue(B, label="Label from B")
    r = rows(A, "issueNodes")
    check("no BC: stale edit blocked, A's notes kept", r[0]["notes"] == "NOTES FROM A" and r[0]["label"] == "Boundary" and modal_open(B), [(x["label"], x["notes"]) for x in r])
    # visibilitychange refresh
    B.click("[data-action=modal-cancel]"); W(B, 300)
    B.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); W(B, 600)
    check("no BC: visibilitychange refreshes list", "NOTES FROM A" in B.inner_text("#route-outlet"))
    # 4 delete in A, stale edit in B
    A.click("[data-action=delete-issue] >> nth=0"); W(A, 300); A.click("[data-action=modal-confirm-delete]"); W(A, 500)
    edit_issue(B, notes="stale notes")
    check("deleted then stale edit: not recreated, honest message", len(rows(A, "issueNodes")) == 0 and "Not saved" in notice(B) and modal_open(B), notice(B))
    B.click("[data-action=modal-cancel]"); W(B, 300)
    # 5 priority select on deleted issue
    add_issue(A, "Second", "x")
    B.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); W(B, 600)
    A.click("[data-action=delete-issue] >> nth=0"); W(A, 300); A.click("[data-action=modal-confirm-delete]"); W(A, 500)
    sel = B.query_selector("[data-action=set-priority]")
    if sel:
        opts = sel.evaluate("s=>[...s.options].map(o=>o.value).filter(v=>v!==s.value)")
        sel.select_option(opts[0]); W(B, 600)
        check("priority on deleted issue: not recreated, honest message", len(rows(A, "issueNodes")) == 0 and "Not saved" in notice(B), notice(B))
    else:
        check("priority select present", False)
    check("no page errors", not errs, errs[:2]); c.close()

    # 6 broadcast refresh: idle B sees A's new issue; typing B keeps text
    c, A, B, errs = two(b)
    open_m(B); route(B, "issue-map")
    add_issue(A, "Fresh", "one"); W(B, 500)
    check("BC: idle tab refreshes list", "Fresh" in B.inner_text("#route-outlet"))
    B.fill("#issue-label", "typing in B")
    add_issue(A, "Another", "two"); W(B, 500)
    check("BC: typing kept in other tab", B.input_value("#issue-label") == "typing in B", notice(B))
    B.fill("#issue-notes", "b notes"); B.click("button:has-text('Add Issue')"); W(B, 500)
    lab = sorted(x["label"] for x in rows(A, "issueNodes"))
    check("two tabs adding different issues: all kept, no duplicates", lab == ["Another", "Fresh", "typing in B"], lab)
    check("no page errors", not errs, errs[:2]); c.close()

    # 7 intake conflict
    c, A, B, errs = two(b)
    A.click("[data-action=add-participant] >> nth=0"); W(A, 200); A.fill("#modal-participant-name", "Ann"); A.click("[data-action=modal-save-participant]"); W(A, 500)
    open_m(B); route(B, "intake"); B.fill("#notes", "B intake notes")
    route(A, "intake"); A.fill("#notes", "A intake notes"); A.click("#intake-form button[type=submit]"); W(A, 600)
    B.click("#intake-form button[type=submit]"); W(B, 600)
    ir = rows(A, "intakeRecords")
    check("intake: A's record kept, one record", len(ir) == 1 and ir[0]["responses"]["notes"] == "A intake notes", [x["responses"]["notes"] for x in ir])
    err = B.evaluate("document.querySelector('#intake-error')?.innerText||''")
    check("intake: B told Not saved, form kept", "Not saved" in err and B.input_value("#notes") == "B intake notes", err)
    # single tab: A saves intake twice
    route(A, "intake"); A.fill("#notes", "A second"); A.click("#intake-form button[type=submit]"); W(A, 600)
    route(A, "intake"); A.fill("#notes", "A third"); A.click("#intake-form button[type=submit]"); W(A, 600)
    ir = rows(A, "intakeRecords")
    check("intake: same tab saves twice", len(ir) == 1 and ir[0]["responses"]["notes"] == "A third", [x["responses"]["notes"] for x in ir])
    check("no page errors", not errs, errs[:2]); c.close()

    # 8 suitability conflict (fresh matter, both tabs on the form)
    c = b.new_context(); A = c.new_page(); setup(A); open_m(A)
    B = c.new_page(); B.goto(URL); W(B, 900); open_m(B)
    B.evaluate("()=>{document.querySelectorAll('input[type=radio]').forEach(r=>{if(r.value==='yes')r.click()})}")
    B.fill("#s-notes", "B notes")
    A.evaluate("()=>{document.querySelectorAll('input[type=radio]').forEach(r=>{if(r.value==='yes')r.click()})}")
    A.fill("#s-notes", "A notes"); A.select_option("#s-outcome", "suitable"); A.click("#s-save"); W(A, 800)
    B.select_option("#s-outcome", "not-suitable") if B.query_selector("#s-outcome option[value=not-suitable]") else None
    B.click("#s-save"); W(B, 800)
    m = rows(A, "matters")[0]
    err = B.evaluate("document.querySelector('#suitability-error')?.innerText||''")
    check("suitability: A's assessment kept, B told Not saved", m["suitabilityState"] == "suitable" and "Not saved" in err, (m["suitabilityState"], err))
    c.close()

    # 9 follow-up and commitment status on demo data
    c, A, B, errs = two(b, nobc=True, demo=True)
    B.evaluate("()=>{for(const b of document.querySelectorAll('button')){if(b.innerText.trim()!=='Open')continue;let e=b;while(e.parentElement&&e.parentElement.querySelectorAll('button').length<3&&!e.innerText.includes('Demo:'))e=e.parentElement;if(e.innerText.includes('Team Alignment')){b.click();return}}}"); W(B, 600)
    route(A, "follow-up"); route(B, "follow-up")
    B.locator("[data-action=complete-followup]").first.click(); W(B, 300); B.fill("#modal-followup-result", "B result")
    A.locator("[data-action=complete-followup]").first.click(); W(A, 300); A.fill("#modal-followup-result", "A result"); A.click("[data-action=modal-save-followup-result]"); W(A, 600)
    B.click("[data-action=modal-save-followup-result]"); W(B, 600)
    res_ = sorted(str(x.get("result")) for x in rows(A, "followUps"))
    check("follow-up: A's result kept, B blocked with text kept", "A result" in res_ and "B result" not in res_ and modal_open(B) and B.input_value("#modal-followup-result") == "B result", res_)
    B.click("[data-action=modal-cancel]"); W(B, 500)
    route(A, "commitments"); route(B, "commitments")
    cid = A.locator("[data-action=delete-commitment]").first.get_attribute("data-commitment-id")
    A.locator("[data-action=delete-commitment]").first.click(); W(A, 300); A.click("[data-action=modal-confirm-delete]"); W(A, 600)
    B.evaluate("""id=>{const s=document.querySelector('[data-action=set-commitment-status][data-commitment-id="'+id+'"]');if(s){s.value=s.value==='complete'?'not-started':'complete';s.dispatchEvent(new Event('change'))}}""", cid); W(B, 600)
    ids = [x["id"] for x in rows(A, "commitments")]
    check("commitment status on deleted: not recreated, honest message", cid not in ids and "Not saved" in notice(B), (notice(B), ids))
    # session delete unlinks commitments read fresh (soft update skips ones deleted elsewhere)
    A.evaluate("()=>new Promise(r=>{const q=indexedDB.open('commonground-suite');q.onsuccess=()=>{const d=q.result,t=d.transaction(['sessions','commitments'],'readwrite');t.objectStore('sessions').getAll().onsuccess=e=>{const sid=e.target.result[0].id;t.objectStore('commitments').getAll().onsuccess=f=>{f.target.result.forEach(c=>{c.sessionId=sid;t.objectStore('commitments').put(c)})}};t.oncomplete=()=>{d.close();r()}}})")
    route(A, "session"); n0 = len(rows(A, "sessions"))
    A.locator("[data-action=delete-session]").first.click(); W(A, 300); A.click("[data-action=modal-confirm-delete]"); W(A, 700)
    cm = rows(A, "commitments")
    check("session delete: removed and commitments unlinked", len(rows(A, "sessions")) == n0 - 1 and all(not x.get("sessionId") for x in cm) and len(cm) == 1, (n0, [x.get("sessionId") for x in cm], notice(A)))
    check("no page errors", not errs, errs[:2]); c.close()

    # 9b matter deleted in A: idle B is moved to the list; stale consent in a no-BC tab fails honestly
    c, A, B, errs = two(b)
    A.click("[data-action=add-participant] >> nth=0"); W(A, 200); A.fill("#modal-participant-name", "Ann"); A.click("[data-action=modal-save-participant]"); W(A, 500)
    open_m(B)
    A.evaluate("document.querySelector('[data-action=delete-matter]').click()"); W(A, 300)
    A.fill("#modal-delete-phrase", "DELETE"); A.click("[data-action=modal-confirm-matter-delete]"); W(A, 900)
    check("matter deleted: idle tab moved to list with message", "deleted in another tab" in notice(B) and B.query_selector("[data-action=add-participant]") is None, notice(B))
    check("no page errors", not errs, errs[:2]); c.close()
    c, A, B, errs = two(b, nobc=True)
    A.click("[data-action=add-participant] >> nth=0"); W(A, 200); A.fill("#modal-participant-name", "Ann"); A.click("[data-action=modal-save-participant]"); W(A, 500)
    open_m(B)
    A.evaluate("document.querySelector('[data-action=delete-matter]').click()"); W(A, 300)
    A.fill("#modal-delete-phrase", "DELETE"); A.click("[data-action=modal-confirm-matter-delete]"); W(A, 900)
    B.locator("[data-action=capture-consent]").first.click(); W(B, 300)
    B.evaluate("()=>document.querySelectorAll('.modal-card input[type=checkbox]').forEach(x=>{x.checked=true;x.dispatchEvent(new Event('change',{bubbles:true}))})")
    B.click("[data-action=modal-confirm-consent]"); W(B, 600)
    check("stale consent after matter delete: not recreated, honest message", len(rows(A, "participants")) == 0 and "Not saved" in notice(B), notice(B))
    check("no page errors", not errs, errs[:2]); c.close()

    # 10 import in A while B open; matter delete in A while B idle
    c, A, B, errs = two(b)
    route(B, "matters") if B.query_selector("button[data-route=matters]") else None
    bundle = {"app": "commonground-suite", "exportVersion": 1, "schemaVersion": 1, "exportedAt": "2026-01-01T00:00:00.000Z",
              "data": {"matterId": "m1", "matter": {"id": "m1", "title": "Imp", "type": "conflict-resolution", "status": "draft",
                                                    "suitabilityState": "pending", "currentPhase": "preparation"},
                       "participants": [{"id": "p1", "matterId": "m1", "displayName": "Zed", "role": "party",
                                        "consent": {"processConsent": True, "recordConsent": True, "shareConsent": True}}],
                       "sessions": [], "commitments": [], "issueNodes": [], "followUps": [], "exportArtifacts": []}}
    route(A, "settings")
    with A.expect_file_chooser() as fc:
        A.evaluate("document.querySelector('#import-btn').click()")
    fc.value.set_files(files=[{"name": "x.json", "mimeType": "application/json", "buffer": json.dumps(bundle).encode()}]); W(A, 1200)
    check("import in A works", "Import complete" in notice(A), notice(A))
    check("import: other tab list refreshed", "Imp (Imported)" in B.inner_text("#app") or "Imp (Imported)" in B.content())
    check("import: one copy only", sum(1 for x in rows(A, "matters") if "Imported" in x["title"]) == 1)
    check("no page errors", not errs, errs[:2]); c.close()

    # 11 factory reset in A while B open (idle), then B creates a workspace
    c, A, B, errs = two(b)
    add_issue(A, "X", "y"); open_m(B); route(B, "issue-map")
    route(A, "settings"); A.evaluate("document.querySelector('[data-action=factory-reset]').click()"); W(A, 300)
    A.fill("#modal-factory-reset-phrase", "DELETE"); A.click("[data-action=modal-confirm-factory-reset]"); W(A, 1500)
    check("reset in A: done", "deleted" in notice(A).lower(), notice(A))
    W(B, 800)
    alert = "Your saved data was reset or replaced in another tab"
    check("reset: other tab is told to reload", alert in B.inner_text("body"), B.inner_text("body")[-200:])
    B.reload(); W(B, 1000)
    check("reset: after reload other tab shows create workspace", B.query_selector("#ws-name") is not None, notice(B))
    B.fill("#ws-name", "WS2"); B.fill("#ws-owner", "F2"); B.click("text=Create Workspace"); W(B, 800)
    A.reload(); W(A, 1000)
    check("reset: B can start again, one workspace", len(rows(A, "workspaces")) == 1 and len(rows(A, "issueNodes")) == 0)
    check("no page errors", not errs, errs[:2]); c.close()

    # 12 reset in A while B has edit dialog open: B save fails honestly, nothing recreated
    c, A, B, errs = two(b)
    add_issue(A, "X", "y"); open_m(B); route(B, "issue-map"); edit_issue(B, notes="keep me", save=False)
    route(A, "settings"); A.evaluate("document.querySelector('[data-action=factory-reset]').click()"); W(A, 300)
    A.fill("#modal-factory-reset-phrase", "DELETE"); A.click("[data-action=modal-confirm-factory-reset]"); W(A, 1500)
    B.click("[data-action=modal-save-issue]"); W(B, 800)
    check("reset then stale edit: honest message, text kept", "Not saved" in notice(B) and modal_open(B) and B.input_value("#modal-issue-notes") == "keep me", notice(B))
    check("reset then stale edit: nothing recreated", len(rows(B, "issueNodes")) == 0 and len(rows(B, "matters")) == 0)
    B.click("[data-action=modal-cancel]"); W(B, 800)
    B.reload(); W(B, 1000)
    check("reset: after cancel and reload B shows create workspace", B.query_selector("#ws-name") is not None, notice(B))
    check("no page errors", not errs, errs[:2]); c.close()

    # 13 two tabs on create workspace: no duplicate workspace
    c = b.new_context(); A = c.new_page(); B = c.new_page()
    A.goto(URL); B.goto(URL); W(A, 900); B.fill("#ws-name", "B ws"); B.fill("#ws-owner", "B")
    A.fill("#ws-name", "A ws"); A.fill("#ws-owner", "A"); A.click("text=Create Workspace"); W(A, 800)
    B.click("text=Create Workspace"); W(B, 800)
    ws = rows(A, "workspaces")
    check("create workspace in two tabs: one workspace", len(ws) == 1, [w["name"] for w in ws])
    check("second tab told and opened it", "already created" in notice(B), notice(B))
    c.close()

    # 14 failed write on update keeps old value, honest message
    c, A, B, errs = two(b); B.close()
    add_issue(A, "Boundary", "initial")
    A.evaluate("()=>{window.__p=IDBObjectStore.prototype.put;IDBObjectStore.prototype.put=function(){throw new DOMException('quota','QuotaExceededError')}}")
    edit_issue(A, notes="will fail")
    n = notice(A)
    A.evaluate("()=>{IDBObjectStore.prototype.put=window.__p}")
    check("failed update: Not saved, old value kept", "Not saved" in n and rows(A, "issueNodes")[0]["notes"] == "initial", n)
    c.close()

    # 15 newer schema in storage: app does not overwrite it
    c = b.new_context(); A = c.new_page(); A.goto(URL + "?x=1"); W(A, 500)
    A.evaluate("""()=>new Promise(r=>{indexedDB.deleteDatabase('commonground-suite').onsuccess=()=>{const q=indexedDB.open('commonground-suite',9);
      q.onupgradeneeded=()=>{q.result.createObjectStore('future')};q.onsuccess=()=>{q.result.close();r()}}})""")
    A.reload(); W(A, 1200)
    ver = A.evaluate("()=>new Promise(r=>{const q=indexedDB.open('commonground-suite');q.onsuccess=()=>{const v=q.result.version,s=[...q.result.objectStoreNames];q.result.close();r([v,s])}})")
    txt = A.inner_text("body")[:300]
    check("newer schema left untouched", ver[0] == 9 and ver[1] == ["future"], (ver, txt.replace("\n", " ")[:160]))
    c.close()
    b.close()
print("RESULT", "ALL PASS" if all(res) else "FAILURES", sum(res), "/", len(res))
sys.exit(0 if all(res) else 1)
