"""FlexxFiles P2 rows: source filter, records, volume, weekly goal, own exercises, plate memory, staged import matching.
Runs on the built site (site/apps/flexxfiles-workout-log/index.html). Set P2_URL to test another served copy."""
import os, sys, json, csv, io, pathlib, tempfile
from playwright.sync_api import sync_playwright

page = pathlib.Path(__file__).resolve().parents[3] / "site/apps/flexxfiles-workout-log/index.html"
url = os.environ.get("P2_URL") or page.as_uri()
TMP = tempfile.mkdtemp(prefix="ffp2_")
ok, errors = [], []
def check(name, cond, detail=""):
    ok.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name + ("" if cond or not detail else "  [" + str(detail)[:200] + "]"))

STORED = """async()=>{const r=await new Promise((res,rej)=>{const q=indexedDB.open('strength_tracker_v2');q.onsuccess=()=>res(q.result);q.onerror=()=>rej(q.error)});
const v=await new Promise(res=>{const q=r.transaction('state').objectStore('state').get('current');q.onsuccess=()=>res(q.result||null)});r.close();return v}"""
def stored(pg): return pg.evaluate(STORED)
def open_app(ctx):
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    pg.goto(url); pg.wait_for_selector("body.ready"); pg.wait_for_timeout(1200)
    return pg
def no_overflow(pg): return pg.evaluate("document.documentElement.scrollWidth<=document.documentElement.clientWidth+1")
def confirm_yes(pg):
    pg.wait_for_selector("[data-action=confirm-yes]"); pg.click("[data-action=confirm-yes]"); pg.wait_for_selector("#modal.show", state="hidden"); pg.wait_for_timeout(700)
def import_csv(pg, text, name="hevy.csv"):
    pg.evaluate("showView('data')"); pg.wait_for_timeout(300)
    pg.set_input_files("#lift-csv", files=[{"name": name, "mimeType": "text/csv", "buffer": text.encode()}]); pg.wait_for_timeout(600)

HEVY = ('title,start_time,end_time,exercise_title,exercise_notes,set_index,set_type,weight_kg,reps,duration_seconds,rpe\n'
        '"Push A","%s 07:00","%s 08:00","Zzz Mystery Lift","",0,normal,60,5,,\n'
        '"Push A","%s 07:00","%s 08:00","Zzz Mystery Lift","",1,normal,62.5,5,,\n')

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 390, "height": 844}, accept_downloads=True)
    pg = open_app(ctx)

    # row 10: plate inventory is kept
    pg.click("#plate-math summary"); pg.fill("#pm-bar", "22"); pg.fill("#pm-plates", "20, 10, 5, 2.5")
    pg.wait_for_timeout(1500)
    st = stored(pg); pl = ((st or {}).get("prefs") or {}).get("plates") or {}
    check("plates stored for the unit", pl.get("lb", {}).get("bar") == 22 and pl["lb"]["list"] == [20, 10, 5, 2.5], pl)
    pg.reload(); pg.wait_for_selector("body.ready"); pg.wait_for_timeout(1200)
    pg.click("#plate-math summary")
    check("plates restored after reload", pg.input_value("#pm-bar") == "22" and pg.input_value("#pm-plates") == "20, 10, 5, 2.5")
    pg.click("#pm-reset"); pg.wait_for_timeout(1500)
    check("reset restores standard plates", pg.input_value("#pm-plates").startswith("45") and not ((stored(pg)["prefs"].get("plates") or {}).get("lb")))

    # row 7: own exercise
    pg.evaluate("showView('data')"); pg.wait_for_timeout(300)
    pg.fill("#cx-name", "Zercher Squat Test"); pg.select_option("#cx-equip", "barbell"); pg.fill("#cx-muscle", "quadriceps")
    pg.click("[data-action=add-custom-ex]"); pg.wait_for_timeout(900)
    cx = (stored(pg)["prefs"].get("customEx")) or []
    check("own exercise stored", len(cx) == 1 and cx[0]["name"] == "Zercher Squat Test" and cx[0]["equipment"] == "barbell", cx)
    check("own exercise listed", "Zercher Squat Test" in pg.inner_text("#view-data"))
    pg.fill("#cx-name", "zercher squat test"); pg.click("[data-action=add-custom-ex]"); pg.wait_for_timeout(500)
    check("duplicate name refused", len(stored(pg)["prefs"]["customEx"]) == 1 and "already" in pg.inner_text("#toast"))
    pg.evaluate("showView('train')"); pg.click("[data-action=start-workout]"); pg.wait_for_timeout(600)
    pg.evaluate("openLibrary(db.draft.exercises[0].id)"); pg.fill("#exlib-q", "zercher"); pg.wait_for_timeout(300)
    check("own exercise found in library search", "Zercher Squat Test" in pg.inner_text("#exlib-out") and "my exercise" in pg.inner_text("#exlib-out"))
    pg.click("[data-action=use-lib]"); pg.wait_for_timeout(900); confirm_yes(pg)
    check("own exercise usable in workout", pg.evaluate("db.draft.exercises[0].variant") == "Zercher Squat Test")
    # a set at 50 x 8, finish as partial, then treat it as complete in memory for records
    pg.fill("input[data-input=set-load][data-index='0']", "50"); pg.fill("input[data-input=set-reps][data-index='0']", "8")
    pg.click("button[data-action=toggle-set][data-index='0']"); pg.wait_for_timeout(700)
    pg.evaluate("finishSession('partial')"); pg.wait_for_timeout(900)
    check("session saved", len(stored(pg)["sessions"]) == 1)
    # rows 4 and 2: volume in the log
    pg.evaluate("showView('log')"); pg.wait_for_timeout(300)
    check("session volume shown in log", "400 lb volume" in pg.inner_text("#view-log"), pg.inner_text("#view-log")[:300])
    check("no source filter without imports", pg.locator("#log-source").count() == 0)
    # row 5: weekly goal
    pg.evaluate("showView('progress')"); pg.wait_for_timeout(300)
    check("goal off shows a hint", "Set a goal" in pg.inner_text("#view-progress"))
    pg.select_option("#week-goal", "3"); pg.wait_for_timeout(900)
    check("goal stored", stored(pg)["prefs"].get("weekGoal") == 3)
    t = pg.inner_text("#view-progress"); check("goal text for the week", "1 of 3 sessions" in t and "2 to go" in t, t[:400])
    check("volume row for this week", "(this week): 1 session, 400 lb" in t)
    # streak with rest days: fake earlier weeks in memory only
    res = pg.evaluate("""()=>{const cur=weekKey(localCivilDate()),mk=(k)=>({status:'complete',civilDate:k,date:k+'T10:00:00.000Z',exercises:[{loadMode:'total',sets:[{done:true,reps:5,load:'50',loadKg:22.7}]}]});
      const keep=db.sessions,goal=db.prefs.weekGoal;db.prefs.weekGoal=1;db.sessions=[mk(weekShift(cur,-1)),mk(weekShift(cur,-1)),mk(weekShift(cur,-2)),mk(weekShift(cur,-4))];
      const h=trainingCardHtml();db.sessions=keep;db.prefs.weekGoal=goal;return h}""")
    check("streak counts weeks, a gap ends it", "Streak: 2 weeks in a row" in res, res[:300])
    # row 3: records
    rec = pg.evaluate("""()=>{db.sessions[0].status='complete';const r=recordsList();return r}""")
    check("records list has the lift", any(r["name"] == "Zercher Squat Test" and r["load"] == 50 for r in rec), rec)
    check("records card text", "Zercher Squat Test" in pg.evaluate("recordsCardHtml()") and "Best load 50 lb" in pg.evaluate("recordsCardHtml()"))
    check("progress fits 390px", no_overflow(pg))

    # Discard the synthetic completion before importing. An incomplete workout cannot be saved as complete.
    pg.evaluate("db.sessions[0].status = 'partial'")
    check("real workout restored", pg.evaluate("validateDB(db) && db.sessions[0].status === 'partial'"))
    # rows 2 and 17: import with staged matching
    import_csv(pg, HEVY % (("2026-03-02",) * 4))
    check("staged match dialog opens", "Match exercise names" in pg.inner_text("#modal-content"), pg.inner_text("#modal-content")[:200])
    check("dialog fits 390px", no_overflow(pg))
    lib_name = pg.evaluate("exLib()[0].name")
    pg.fill("#lm-0", lib_name); pg.click("[data-action=lift-map-go]"); pg.wait_for_selector("[data-action=confirm-yes]")
    check("preview says a name was matched", "1 exercise name matched" in pg.inner_text("#modal-content"), pg.inner_text("#modal-content")[:300])
    confirm_yes(pg)
    st = stored(pg); lh = st.get("liftHistory", [])
    check("imported lift uses the matched name", len(lh) == 1 and {z["exercise"] for z in lh[0]["sets"]} == {lib_name}, lh)
    check("match remembered", st["prefs"].get("importMap") == {"zzz mystery lift": lib_name}, st["prefs"].get("importMap"))
    import_csv(pg, HEVY % (("2026-03-09",) * 4))
    check("remembered name needs no dialog", "Match exercise names" not in pg.inner_text("#modal-content") and pg.is_visible("[data-action=confirm-yes]"))
    confirm_yes(pg)
    check("second import stored matched", len(stored(pg)["liftHistory"]) == 2)
    pg.evaluate("showView('log')"); pg.wait_for_timeout(300)
    opts = pg.locator("#log-source option").all_inner_texts()
    check("source counts", opts == ["All sources (3)", "Workout log (1)", "Strong (0)", "Hevy (2)", "Flexx Files (0)"], opts)
    check("note about progression", "do not change progression" in pg.inner_text("#view-log"))
    pg.select_option("#log-source", "Hevy"); pg.wait_for_timeout(300)
    t = pg.inner_text("#view-log"); check("hevy filter hides own workouts", "Imported lift history" in t and "Zercher" not in t and "partial" not in t.lower(), t[:300])
    sm = pg.locator("#view-log .log-item summary").first.inner_text()
    check("imported row parts are separated by a middle dot", " \u00b7 Push A \u00b7 Hevy" in sm, sm)
    pg.select_option("#log-source", "log"); pg.wait_for_timeout(300)
    check("own filter hides imports", "Imported lift history" not in pg.inner_text("#view-log"))
    check("filter keeps focus", pg.evaluate("document.activeElement.id") == "log-source")
    check("log fits 390px", no_overflow(pg))

    pg.reload()
    pg.wait_for_selector("body.ready")
    check("workouts and mappings survive reload", pg.evaluate("db.sessions.length===1 && db.liftHistory.length===2 && !!db.prefs.importMap"), pg.evaluate("[storageMode, storageFault?.reason, document.querySelector('#toast').innerText]"))
    # export files parse
    pg.evaluate("showView('data')")
    with pg.expect_download() as d: pg.click("#btn-export-backup")
    path = os.path.join(TMP, "backup.json"); d.value.save_as(path)
    bk = json.load(open(path, encoding="utf-8")); pr = bk["data"]["prefs"]
    check("backup holds new prefs", pr.get("weekGoal") == 3 and pr.get("customEx") and pr.get("importMap"), list(pr))
    check("backup validates", pg.evaluate("d=>validateDB(d)", bk["data"]))
    bad = json.loads(json.dumps(bk["data"])); bad["prefs"]["weekGoal"] = 99
    check("bad goal refused", not pg.evaluate("d=>validateDB(d)", bad))
    bad = json.loads(json.dumps(bk["data"])); bad["prefs"]["customEx"] = [{"name": "x", "equipment": "nope"}]
    check("bad own exercise refused", not pg.evaluate("d=>validateDB(d)", bad))
    old = json.loads(json.dumps(bk["data"]))
    for k in ("weekGoal", "customEx", "importMap", "plates"): old["prefs"].pop(k, None)
    check("old data without the new fields still valid", pg.evaluate("d=>validateDB(d)", old))
    with pg.expect_download() as d: pg.evaluate("exportCSV()")
    body = open(d.value.path(), encoding="utf-8-sig").read()
    rows = list(csv.reader(io.StringIO(body)))
    check("csv parses with equal widths", len({len(r) for r in rows}) == 1 and len(rows) > 3)
    pg.click("[data-action=remove-custom-ex]"); confirm_yes(pg)
    check("own exercise removed", not stored(pg)["prefs"].get("customEx"))
    pg.screenshot(path=str(pathlib.Path(TMP) / "flexxfiles-p2.png"), full_page=True)
    pg.evaluate("async n => new Promise((res, rej) => { const r = indexedDB.open(n, 2); r.onsuccess = () => { r.result.close(); res(); }; r.onerror = () => rej(r.error); })", pg.evaluate("APP.dbName")); pg.wait_for_timeout(300)
    check("another tab's upgrade asks for a reload", "Reload this page" in pg.inner_text("#toast"))
    b.close()
check("no page errors", not errors); print(errors)
n = sum(1 for _, c in ok if c); print(f"{n}/{len(ok)} PASS"); sys.exit(0 if n == len(ok) else 1)

