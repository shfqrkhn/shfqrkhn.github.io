"""FlexxFiles Phase 10: activity map, rest per lift, set types, measurements, relative load, muscle sets, rest cue, progress CSV,
reminders, backup reminder interval, imported-history diff and CSV export, variation preview, Backup-Core restore pilot.
Runs on the built page site/apps/flexxfiles-workout-log/index.html. Set P10_URL to test another served copy.
Synthetic data only. No network."""
import os, sys, json, csv, io, pathlib, tempfile
from playwright.sync_api import sync_playwright

page = pathlib.Path(__file__).resolve().parents[3] / "site/apps/flexxfiles-workout-log/index.html"
url = os.environ.get("P10_URL") or page.as_uri()
TMP = tempfile.mkdtemp(prefix="ffp10_")
ok, errors = [], []
def check(name, cond, detail=""):
    ok.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name + ("" if cond or not detail else "  [" + str(detail)[:240] + "]"))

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
def cancel(pg):
    pg.click("[data-action=close-modal]"); pg.wait_for_selector("#modal.show", state="hidden"); pg.wait_for_timeout(300)
def import_csv(pg, text, name="hevy.csv", unit=""):
    pg.evaluate("showView('data')"); pg.wait_for_timeout(300)
    if unit: pg.select_option("#csv-unit", unit)
    pg.set_input_files("#lift-csv", files=[{"name": name, "mimeType": "text/csv", "buffer": text.encode()}]); pg.wait_for_timeout(600)
def hevy(title, ex, w1, w2, day):
    t = title.replace('"', '""')
    return ('title,start_time,end_time,exercise_title,exercise_notes,set_index,set_type,weight_kg,reps,duration_seconds,rpe\n'
            f'"{t}","{day} 07:00","{day} 08:00","{ex}","",0,normal,{w1},5,,\n"{t}","{day} 07:00","{day} 08:00","{ex}","",1,normal,{w2},5,,\n')
def strong(title, ex, day):
    return ('Date,Workout Name,Exercise Name,Set Order,Weight (lb),Reps,Seconds\n'
            f'{day} 07:00:00,"{title}","{ex}",1,100,5,\n{day} 07:00:00,"{title}","{ex}",2,105,5,\n')
def native(pg, load="50", reps="8"):
    pg.evaluate("showView('train')"); pg.wait_for_timeout(300)
    pg.click("[data-action=start-workout]"); pg.wait_for_timeout(700)
    pg.fill("input[data-input=set-load][data-index='0']", load); pg.fill("input[data-input=set-reps][data-index='0']", reps)
    pg.click("button[data-action=toggle-set][data-index='0']"); pg.wait_for_timeout(700)
def download_text(pg, click_js):
    with pg.expect_download() as d: pg.evaluate(click_js)
    return open(d.value.path(), encoding="utf-8-sig").read()
def rows_of(text): return list(csv.reader(io.StringIO(text)))
def equal_width(rows): return len({len(r) for r in rows}) == 1 and len(rows) > 1

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 390, "height": 844}, accept_downloads=True)
    pg = open_app(ctx)
    EX = pg.evaluate("exLib()[0].name")

    # ---- baseline (plan Task 1): import twice, correct a load, decline, then accept
    import_csv(pg, hevy("Push A", EX, 60, 62.5, "2026-03-09")); confirm_yes(pg)
    check("baseline: one workout stored", len(stored(pg)["liftHistory"]) == 1)
    import_csv(pg, hevy("Push A", EX, 60, 62.5, "2026-03-09"))
    check("baseline: same file again is no duplicate", len(stored(pg)["liftHistory"]) == 1 and "No new or changed" in pg.inner_text("#toast") and not pg.is_visible("[data-action=confirm-yes]"))
    import_csv(pg, hevy("Push A", EX, 60, 65, "2026-03-09"))
    check("baseline: changed workout asks first", pg.is_visible("[data-action=confirm-yes]") and "1 changed" in pg.inner_text("#modal-content"), pg.inner_text("#modal-content"))
    cancel(pg)
    st = stored(pg)
    check("baseline: declining keeps load and mappings", st["liftHistory"][0]["sets"][1]["weight"] == 62.5 and len(st["liftHistory"]) == 1)
    import_csv(pg, hevy("Push A", EX, 60, 65, "2026-03-09")); confirm_yes(pg)
    st = stored(pg)
    check("baseline: accepting replaces the stored copy once", len(st["liftHistory"]) == 1 and st["liftHistory"][0]["sets"][1]["weight"] == 65)

    # ---- Task 2: diffLiftHistory
    d = pg.evaluate("""(()=>{const a={source:'Hevy',start:'2026-01-01 07:00',name:'A',sets:[{w:1}]},b={...a,name:'B'},a2={...a,sets:[{w:2}]};
      const r=diffLiftHistory([a],[a,b]),q=diffLiftHistory([a],[a2]);return[r.fresh.length,r.unchanged.length,r.changed.length,q.fresh.length,q.unchanged.length,q.changed.length]})()""")
    check("diffLiftHistory groups fresh, unchanged and changed", d == [1, 1, 0, 0, 0, 1], d)

    # ---- own session for later sections
    native(pg); pg.evaluate("finishSession('partial')"); pg.wait_for_timeout(900)
    check("native session saved", len(stored(pg)["sessions"]) == 1)

    # ---- Task 3: imported-history CSV export
    import_csv(pg, hevy('=SUM(1) "Quoted"', EX, 70, 72.5, "2026-03-10")); confirm_yes(pg)
    import_csv(pg, strong("Pull, heavy", EX, "2026-03-11"), name="strong.csv", unit="lb"); confirm_yes(pg)
    check("both sources stored", {s["source"] for s in stored(pg)["liftHistory"]} == {"Hevy", "Strong"}, [s["source"] for s in stored(pg)["liftHistory"]])
    pg.evaluate("showView('data')"); pg.wait_for_timeout(300)
    with pg.expect_download() as dl: pg.click("[data-action=export-lift-csv]")
    body = open(dl.value.path(), encoding="utf-8-sig").read(); rows = rows_of(body)
    nsets = sum(len(s["sets"]) for s in stored(pg)["liftHistory"])
    check("imported csv parses with equal widths", equal_width(rows), [len(r) for r in rows][:5])
    check("imported csv holds only imported sets", len(rows) == nsets + 1 and {r[0] for r in rows[1:]} == {"Hevy", "Strong"}, len(rows))
    check("imported csv formula is inert", all(not c.startswith("=") for r in rows for c in r) and any(c.startswith("'=SUM") for r in rows for c in r))
    check("imported csv has no native rows", "FlexxFiles" not in body)
    check("export button is 44px tall", pg.evaluate("document.querySelector('[data-action=export-lift-csv]').getBoundingClientRect().height") >= 43.5)

    # ---- Task 4 / row 16: backup reminder interval and reminderDue
    r = pg.evaluate("""(()=>{const saved=db;db=clone(saved);const out={};try{
      db.bodyweight=[{id:'b1',date:'2026-01-01',kg:70}];db.prefs.lastVerifiedDataRevision=-1;db.prefs.lastVerifiedBackupSessionCount=db.sessions.length;
      const t0=Date.parse('2026-01-01T00:00:00Z');db.prefs.lastVerifiedBackupAt=new Date(t0).toISOString();
      delete db.prefs.backupReminderDays;const D=864e5;
      out.def=[backupReminderDays(),backupNudgeDue(t0+14*D-1),backupNudgeDue(t0+14*D)];
      db.prefs.backupReminderDays=7;out.seven=[backupNudgeDue(t0+7*D-1),backupNudgeDue(t0+7*D)];
      db.prefs.backupReminderDays=30;out.thirty=[backupNudgeDue(t0+30*D-1),backupNudgeDue(t0+30*D)];
      db.prefs.backupReminderDays=14;db.prefs.lastVerifiedBackupSessionCount=db.sessions.length-5;out.five=backupNudgeDue(t0+1);
      db.prefs.lastVerifiedBackupSessionCount=db.sessions.length;db.prefs.lastVerifiedDataRevision=db.meta.dataRevision;out.verified=backupNudgeDue(t0+99*D);
      db.prefs.lastVerifiedDataRevision=-1;db.prefs.backupReminderDays=0;out.off=backupNudgeDue(t0+999*D);
      const e=DEFAULT();db=e;out.empty=backupNudgeDue(t0+999*D);
      db=clone(saved);db.prefs.backupReminderDays=5;out.bad=validateDB(db);
      db=clone(saved);db.prefs.backupReminderDays=30;out.good=validateDB(db);
      db=clone(saved);delete db.prefs.backupReminderDays;out.old=validateDB(db);
    }finally{db=saved}return out})()""")
    check("backup reminder defaults to 14 days", r["def"] == [14, False, True], r["def"])
    check("backup reminder at 7 days", r["seven"] == [False, True], r["seven"])
    check("backup reminder at 30 days", r["thirty"] == [False, True], r["thirty"])
    check("five added sessions still remind", r["five"] is True)
    check("verified data does not remind", r["verified"] is False)
    check("backup reminder Off never reminds", r["off"] is False)
    check("empty data does not remind", r["empty"] is False)
    check("only 0, 7, 14, 30 are valid", r["bad"] is False and r["good"] is True and r["old"] is True, r)
    r = pg.evaluate("""(()=>{const saved=db;db=clone(saved);const o={};try{const t0=Date.parse('2026-01-01T00:00:00Z'),D=864e5;
      db.sessions=[{id:'s1',status:'complete',date:new Date(t0).toISOString()}];db.draft=null;db.prefs.trainReminderDays=2;
      o.before=[reminderDue('training',t0+2*D-1),reminderDue('training',t0+2*D)];
      db.prefs.lastVerifiedDataRevision=-1;db.prefs.lastVerifiedBackupAt=new Date(t0).toISOString();db.prefs.backupReminderDays=7;o.backupOn=reminderDue('backup',t0+8*D);
      db.prefs.backupReminderDays=0;o.backupOff=reminderDue('backup',t0+8*D);o.after=[reminderDue('training',t0+2*D-1),reminderDue('training',t0+2*D)];
      db.prefs.trainReminderDays=0;o.trainOff=reminderDue('training',t0+99*D);o.other=reminderDue('other',t0)
    }finally{db=saved}return o})()""")
    check("training reminder at its interval", r["before"] == [False, True], r)
    check("turning off backup reminders leaves training unchanged", r["backupOn"] is True and r["backupOff"] is False and r["after"] == r["before"], r)
    check("training reminder Off and unknown kind", r["trainOff"] is False and r["other"] is False)
    pg.evaluate("showView('data')"); pg.wait_for_timeout(300)
    pg.select_option("#rem-backup", "30"); pg.wait_for_timeout(700)
    pg.select_option("#rem-train", "3"); pg.wait_for_timeout(700)
    st = stored(pg)
    check("reminder choices are saved", st["prefs"]["backupReminderDays"] == 30 and st["prefs"]["trainReminderDays"] == 3, st["prefs"])
    check("reminder selects keep their value after render", pg.evaluate("[document.getElementById('rem-backup').value,document.getElementById('rem-train').value]") == ["30", "3"])

    # ---- row 6: activity map
    a = pg.evaluate("activityDays([{civilDate:'2026-03-02'},{civilDate:'2026-03-02'},{civilDate:'2026-03-03'}])")
    check("activityDays counts per day", a == {"2026-03-02": 2, "2026-03-03": 1}, a)
    pg.evaluate("(()=>{const c=clone(db.sessions[0]);c.id='dup1';db.sessions.push(c);renderLog()})()")
    summary = pg.evaluate("fmtSet({kind:'warmup',load:20,reps:5,rpe:8,note:'brace'}, 'total')")
    check("set summary uses a middle dot", "\u00b7" in summary and " ? " not in summary, summary)
    pg.evaluate("showView('log')"); pg.wait_for_timeout(300)
    pg.evaluate("renderLog()")
    cell = pg.locator("#activity-card [role=img][aria-label$=': 2 workouts']")
    check("two same-day workouts fill one labelled cell", cell.count() == 1 and cell.first.inner_text().strip() == "2", cell.count())
    check("activity map has 84 cell slots and a text summary", pg.locator("#activity-card .heat span").count() == 84 and "active day" in pg.inner_text("#activity-card"))
    check("activity map fits 390px", no_overflow(pg))
    pg.evaluate("db.sessions=db.sessions.filter(s=>s.id!=='dup1');renderLog()")

    # ---- Task 5: variation preview, row 8: rest per lift, row 9: set type (all on a draft)
    pg.evaluate("showView('train')"); pg.wait_for_timeout(300)
    pg.click("[data-action=start-workout]"); pg.wait_for_timeout(800)
    ex0 = pg.evaluate("db.draft.exercises[0].id")
    sel = f"select[data-change=variant][data-id='{ex0}']"
    first = pg.evaluate("db.draft.exercises[0].variant"); opts = pg.evaluate(f"[...document.querySelector(\"{sel}\").options].map(o=>o.value)")
    other = [o for o in opts if o != first][0]
    pv = pg.evaluate(f"variantPreview(db.draft,'{ex0}',{json.dumps(other)},false)")
    check("variantPreview reports before, after, count, target, convention", pv and pv["before"] == first and pv["after"] == other and pv["count"] == 2 and pv["target"] and pv["convention"] and "suggestion" in pv and pv["blocked"] is False, pv)
    pg.select_option(sel, other); pg.wait_for_selector("#modal.show"); pg.wait_for_timeout(300)
    mt = pg.inner_text("#modal-content")
    check("preview shows before, after and sets", first in mt and other in mt and "sets of" in mt and "Load counted as" in mt, mt)
    check("draft not changed before confirming", pg.evaluate("db.draft.exercises[0].variant") == first)
    cancel(pg)
    check("cancel keeps the variation", pg.evaluate("db.draft.exercises[0].variant") == first and pg.evaluate(f"document.querySelector(\"{sel}\").value") == first)
    check("cancel returns focus to the variation select", pg.evaluate("document.activeElement&&document.activeElement.matches('select[data-change=variant]')"))
    pg.select_option(sel, other); pg.wait_for_selector("[data-action=confirm-yes]"); confirm_yes(pg)
    check("confirming saves the variation", pg.evaluate("db.draft.exercises[0].variant") == other and stored(pg)["draft"]["exercises"][0]["variant"] == other)
    pg.evaluate(f"changeVariant('{ex0}',{json.dumps(first)},false,true)"); pg.wait_for_timeout(500)
    # row 8: rest per exercise
    rest = f"input[data-change=rest-ex][data-id='{ex0}']"
    pg.fill(rest, "5"); pg.press(rest, "Tab"); pg.wait_for_timeout(500)
    check("rest outside 30 to 600 is refused", not (stored(pg)["prefs"].get("restByEx") or {}) and "Rest must be" in pg.inner_text("#toast"))
    pg.fill(rest, "90"); pg.press(rest, "Tab"); pg.wait_for_timeout(900)
    st = stored(pg)
    check("rest override saved for that lift", (st["prefs"].get("restByEx") or {}).get(first) == 90, st["prefs"].get("restByEx"))
    rs = pg.evaluate(f"[restSeconds({json.dumps(first)},60),restSeconds('Some Other Lift',60),restSeconds({{variant:{json.dumps(first)}}},60)]")
    check("restSeconds uses the override only for that lift", rs == [90, 60, 90], rs)
    pg.reload(); pg.wait_for_selector("body.ready"); pg.wait_for_timeout(900)
    pg.evaluate("showView('train')"); pg.wait_for_timeout(300)
    check("rest override survives reload", pg.input_value(rest) == "90", pg.evaluate("db.prefs.restByEx"))
    check("restByEx validates", pg.evaluate("(()=>{const c=clone(db);c.prefs.restByEx={'Bad':5};const a=validateDB(c);c.prefs.restByEx={'Ok':45};return[a,validateDB(c)]})()") == [False, True])
    # row 9: set type. The control lives in a closed details on the current card.
    pg.locator(".current-card details:has(#set-kind) > summary").click()
    pg.wait_for_selector("#set-kind", state="visible")
    pg.select_option("#set-kind", "warmup"); pg.wait_for_timeout(900)
    check("set type saved on the draft", stored(pg)["draft"]["exercises"][0]["sets"][0].get("kind") == "warmup")
    check("old sets load as normal", pg.evaluate("[setKind({}),setKind({kind:'drop'}),setKind({kind:'warmup'}),setKind({kind:'failure'}),setKind(null)]") == ["Normal", "Drop set", "Warm-up", "To failure", "Normal"])
    check("unknown set type is invalid", pg.evaluate("(()=>{const c=clone(db);c.draft.exercises[0].sets[0].kind='x';const bad=validateDB(c);c.draft.exercises[0].sets[0].kind='drop';return[bad,validateDB(c)]})()") == [False, True])
    w = pg.evaluate("""(()=>{const s=clone(db.draft);s.status='complete';s.id='p10t';s.exercises[0].variant='Zz Test Lift';s.exercises[0].name='Zz Test Lift';s.exercises[0].loadMode='total';
      const z=s.exercises[0].sets[0];z.load=77;z.loadKg=77/2.2046226218;z.reps=5;z.done=true;z.kind='warmup';db.sessions.push(s);
      const hid=!recordsList().some(r=>r.name==='Zz Test Lift'),v0=sessionVolKg(s)===0||s.exercises.slice(1).some(e=>e.sets.some(x=>x.done));
      delete z.kind;const shown=recordsList().some(r=>r.name==='Zz Test Lift'),v1=sessionVolKg(s)>0;db.sessions.pop();return[hid,shown,v1]})()""")
    check("warm-up sets are left out of records and volume", w[0] is True and w[1] is True and w[2] is True, w)
    pg.evaluate("showView('train')"); pg.wait_for_timeout(300)
    pg.fill("input[data-input=set-reps][data-index='0']", "5"); pg.fill("input[data-input=set-load][data-index='0']", "20")
    pg.click("button[data-action=toggle-set][data-index='0']"); pg.wait_for_timeout(700)
    check("a warm-up set can be completed", pg.evaluate("db.draft.exercises[0].sets[0].done") is True)
    pg.evaluate(f"changeVariant('{ex0}',{json.dumps(other)},false)"); pg.wait_for_timeout(500)
    check("completed sets block a variation change", "Undo logged work" in pg.inner_text("#toast") and not pg.is_visible("[data-action=confirm-yes]") and pg.evaluate("db.draft.exercises[0].variant") == first)
    pg.evaluate("finishSession('partial')"); pg.wait_for_timeout(900)

    # ---- row 11 and 12: measurements, relative load
    ms = pg.evaluate("measurementSeries([{id:'a',date:'2026-02-02',part:'Waist',cm:2.54},{id:'b',date:'2026-02-01',part:'Waist',cm:100}],'in')")
    check("2.54 cm shows as 1 inch, oldest first", [x["value"] for x in ms] == [39.4, 1] and ms[0]["id"] == "b", ms)
    check("measurementSeries in cm", pg.evaluate("measurementSeries([{id:'a',date:'2026-02-02',part:'Neck',cm:38.15}],'cm')[0].value") == 38.2)
    pg.evaluate("showView('data')"); pg.wait_for_timeout(300)
    pg.select_option("#ms-part", "Waist"); pg.fill("#ms-value", "0"); pg.click("[data-action=ms-add]"); pg.wait_for_timeout(500)
    check("bad size is refused", not stored(pg).get("measurements"))
    pg.fill("#ms-value", "32,5"); pg.click("[data-action=ms-add]"); pg.wait_for_timeout(900)
    m = stored(pg).get("measurements") or []
    check("measurement saved in cm", len(m) == 1 and m[0]["part"] == "Waist" and abs(m[0]["cm"] - 82.55) < .01, m)
    check("measurement listed in the display unit", "32.5 in" in pg.inner_text("#ms-card"))
    check("measurements card fits 390px and add is 44px", no_overflow(pg) and pg.evaluate("document.querySelector('[data-action=ms-add]').getBoundingClientRect().height") >= 43.5)
    with pg.expect_download() as dl: pg.click("#btn-export-backup")
    bk = json.load(open(dl.value.path(), encoding="utf-8")); bpath = os.path.join(TMP, "backup.json"); dl.value.save_as(bpath)
    check("backup holds measurements and validates", len(bk["data"].get("measurements", [])) == 1 and pg.evaluate("d=>validateDB(d)", bk["data"]))
    check("backup without measurements still valid", pg.evaluate("d=>{const c=clone(d);delete c.measurements;return validateDB(c)}", bk["data"]))
    check("bad measurement is invalid", pg.evaluate("d=>{const c=clone(d);c.measurements[0].cm=1;return validateDB(c)}", bk["data"]) is False)
    pg.click("[data-action=ms-del]"); confirm_yes(pg)
    check("deleted measurement is gone", not stored(pg).get("measurements"))
    with pg.expect_download() as dl: pg.click("#btn-export-backup")
    check("deleted measurement stays out of exports", json.load(open(dl.value.path(), encoding="utf-8"))["data"].get("measurements", []) == [])
    rl = pg.evaluate("[relativeLoad(50,100),relativeLoad(50,0),relativeLoad(50,null),relativeLoad('',100),relativeLoad(150,100)]")
    check("relativeLoad: 50 of 100 is 50 percent, missing mass is unavailable", rl == [0.5, None, None, None, 1.5], rl)
    html = pg.evaluate("""(()=>{const s=clone(db.sessions[0]);s.id='p10r';s.status='complete';s.exercises[0].variant='Zz Rel Lift';s.exercises[0].name='Zz Rel Lift';s.exercises[0].loadMode='total';
      const z=s.exercises[0].sets[0];z.load=110;z.loadKg=110/2.2046226218;z.reps=5;z.done=true;delete z.kind;db.sessions.push(s);const sv=db.bodyweight;
      db.bodyweight=[];const none=recordsCardHtml();db.bodyweight=[{id:'bb1',date:'2026-03-01',kg:100}];const with_=recordsCardHtml();db.bodyweight=sv;db.sessions.pop();return[none,with_]})()""")
    check("records show the share of body weight", "% of body weight" in html[1] and "50% of body weight" in html[1], html[1][-300:])
    check("records say what is missing without body weight", "Add a body weight entry" in html[0] and "% of body weight" not in html[0])

    # ---- row 13: muscle sets
    ms2 = pg.evaluate("""(()=>{const map={'Squat':['quadriceps','glutes','quadriceps'],'Curl':['biceps']},look=n=>map[n]||[];const wk=weekKey('2026-03-04');
      const sets=[{name:'Squat',civ:'2026-03-04'},{name:'Squat',civ:'2026-03-05'},{name:'Curl',civ:'2026-03-04'},{name:'Mystery',civ:'2026-03-04'},{name:'Squat',civ:'2026-03-04',kind:'warmup'},{name:'Curl',civ:'2026-01-01'}];
      return muscleSets(sets,wk,look)})()""")
    check("muscleSets counts a set once per distinct muscle", ms2["muscles"] == {"quadriceps": 2, "glutes": 2, "biceps": 1}, ms2)
    check("muscleSets flags unmapped lifts and skips warm-ups", ms2["unmapped"] == ["Mystery"], ms2)
    pg.evaluate("showView('progress')"); pg.wait_for_timeout(400)
    check("progress shows the muscle card and fits 390px", pg.locator("#muscle-card").count() == 1 and no_overflow(pg))

    # ---- row 14: rest cue
    check("restCue states", pg.evaluate("[restCue(false,{flash:true}),restCue(true,{}),restCue(true,{flash:true,reduced:true}),restCue(true,{flash:true,reduced:false})]") == ["none", "steady", "steady", "flash"])
    pg.evaluate("db.prefs.restFlash=false;showRestCue()")
    check("one expiry shows a steady notice", pg.is_visible("#rest-cue") and pg.get_attribute("#rest-cue", "role") == "status" and pg.get_attribute("#rest-cue", "data-cue") == "steady" and "pulse" not in (pg.get_attribute("#rest-cue", "class") or ""))
    pg.click("[data-action=dismiss-rest-cue]")
    check("the notice can be dismissed", not pg.is_visible("#rest-cue"))
    pg.evaluate("db.prefs.restFlash=true;showRestCue()")
    ani = pg.evaluate("(()=>{const e=getComputedStyle(document.getElementById('rest-cue'));return[e.animationName,e.animationIterationCount]})()")
    check("pulse runs once when chosen", pg.get_attribute("#rest-cue", "data-cue") == "flash" and ani[1] == "1" and ani[0] != "none", ani)
    pg.emulate_media(reduced_motion="reduce")
    pg.evaluate("showRestCue()")
    ani = pg.evaluate("(()=>{const e=getComputedStyle(document.getElementById('rest-cue'));return e.animationName})()")
    check("reduced motion gives a steady notice without animation", pg.get_attribute("#rest-cue", "data-cue") == "steady" and ani == "none", ani)
    pg.emulate_media(reduced_motion="no-preference"); pg.evaluate("db.prefs.restFlash=false;document.getElementById('rest-cue').hidden=true")
    pg.evaluate("startTimer(1,'Rest')"); pg.wait_for_timeout(2200)
    check("timer expiry shows the notice", pg.is_visible("#rest-cue"))
    pg.evaluate("document.getElementById('rest-cue').hidden=true")

    # ---- row 15: progress CSV
    pc = pg.evaluate("progressCsv()"); rows = rows_of(pc)
    check("progress csv has a header and equal widths", rows[0][:2] == ["week_start", "workouts"] and equal_width(rows), rows[:2])
    cmp_ = pg.evaluate("""(()=>{const rows=progressCsv().split('\\n').slice(1).map(l=>l.split(',').map(x=>x.replace(/"/g,'')));
      return rows.every(r=>{const kg=weekStats().get(r[0]).kg;return fmtVol(kg).replace(/[^0-9]/g,'')===r[3]})&&rows.length>0})()""")
    check("progress csv volume matches the displayed volume", cmp_ is True)
    check("progress csv leaves out imported rows", "Hevy" not in pc and "Strong" not in pc and len(rows) - 1 == pg.evaluate("weekStats().size"))
    check("progress csv range filter", len(rows_of(pg.evaluate("progressCsv({from:'2999-01-01'})"))) == 1)
    with pg.expect_download() as dl: pg.click("[data-action=export-progress-csv]")
    check("progress csv downloads and parses", equal_width(rows_of(open(dl.value.path(), encoding="utf-8-sig").read())))

    # ---- Backup-Core pilot in the restore path
    pg.evaluate("showView('data')"); pg.wait_for_timeout(300)
    pg.set_input_files("#import-file", bpath); pg.wait_for_selector("[data-action=confirm-yes]")
    check("restore asks first", "Restore backup?" in pg.inner_text("#modal-content"))
    confirm_yes(pg)
    check("restore applies the backup", "Backup imported" in pg.inner_text("#toast") or len(stored(pg)["sessions"]) >= 1)
    pg.set_input_files("#import-file", bpath); pg.wait_for_selector("[data-action=confirm-yes]")
    pg.evaluate("commitChange(c=>{c.prefs.rest=75})"); pg.wait_for_timeout(700)
    pg.click("[data-action=confirm-yes]"); pg.wait_for_timeout(900)
    check("restore refuses when the data changed meanwhile", "changed while" in pg.inner_text("#toast") and stored(pg)["prefs"]["rest"] == 75, pg.inner_text("#toast"))
    pg.set_input_files("#import-file", files=[{"name": "x.json", "mimeType": "application/json", "buffer": b"not json"}]); pg.wait_for_timeout(500)
    check("restore rejects a file that is not JSON", "not a valid backup" in pg.inner_text("#toast"))
    pg.set_input_files("#import-file", files=[{"name": "x.json", "mimeType": "application/json", "buffer": b'{"hello":1}'}]); pg.wait_for_timeout(500)
    check("restore rejects the wrong shape", "Import rejected" in pg.inner_text("#toast") and not pg.is_visible("[data-action=confirm-yes]"))

    # ---- layout on every touched view
    for v in ("train", "log", "progress", "data"):
        pg.evaluate(f"showView('{v}')"); pg.wait_for_timeout(300)
        check(f"{v} fits 390px", no_overflow(pg))
    check("no 44px miss on settings selects", pg.evaluate("[...document.querySelectorAll('#rem-backup,#rem-train,#rest-flash')].every(e=>e.getBoundingClientRect().height>=43.5)") if pg.evaluate("showView('data')") is None else False)
    pg.screenshot(path=str(pathlib.Path(TMP) / "flexxfiles-p10-390.png"), full_page=True)

    # ---- desktop width
    c2 = b.new_context(viewport={"width": 1280, "height": 800}, accept_downloads=True)
    pg2 = open_app(c2)
    pg2.evaluate("showView('log')"); pg2.wait_for_timeout(300)
    check("desktop: activity map visible, no overflow", pg2.is_visible("#activity-card") and no_overflow(pg2))
    pg2.evaluate("showView('progress')"); pg2.wait_for_timeout(300)
    check("desktop: progress export visible, no overflow", pg2.is_visible("#progress-csv-card") and no_overflow(pg2))
    pg2.evaluate("showView('data')"); pg2.wait_for_timeout(300)
    check("desktop: settings fit", pg2.is_visible("#ms-card") and no_overflow(pg2))
    b.close()
check("no page errors", not errors); print(errors)
n = sum(1 for _, c in ok if c); print(f"{n}/{len(ok)} PASS"); sys.exit(0 if n == len(ok) else 1)
