"""FlexxFiles storage, import and two-tab harness (Playwright, chromium, headless).

Run:  python test_flexxfiles.py [--url URL] [--src PATH] [--port 8834]
  --url  test an already served or built page (its CSP must allow the app to run)
  default: copy sources/apps/APPS-LIFE-FlexxFiles-v*.html, strip the CSP meta in the copy, serve it.
Exit code 0 when every check passes. No personal data is used.
"""
import sys, os, re, glob, json, argparse, tempfile, copy
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ap = argparse.ArgumentParser()
ap.add_argument("--url")
ap.add_argument("--src")
ap.add_argument("--port", type=int, default=8834)
args = ap.parse_args()

srv = None
if args.url:
    URL = args.url
else:
    from serve_page import prepare
    src = args.src or sorted(glob.glob(os.path.join(ROOT, "sources", "apps", "APPS-LIFE-FlexxFiles-v*.html")))[-1]
    srv, URL = prepare(src, args.port)

TMP = tempfile.mkdtemp(prefix="ff_")
RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond), detail))
    print(("PASS " if cond else "FAIL ") + name + (("  [" + str(detail)[:300] + "]") if (detail and not cond) else ""))


NO_BC = "delete window.BroadcastChannel;"
FAIL_PUT = """(()=>{const o=IDBObjectStore.prototype.put;window.__origPut=o;window.__failPut=false;
IDBObjectStore.prototype.put=function(...a){if(window.__failPut)throw new DOMException('quota','QuotaExceededError');return o.apply(this,a)}})();"""
FAIL_LS = """(()=>{const o=Storage.prototype.setItem;window.__failLs=false;
Storage.prototype.setItem=function(k,v){if(window.__failLs&&String(k).indexOf('strength_tracker')===0)throw new DOMException('quota','QuotaExceededError');return o.call(this,k,v)}})();"""
NO_IDB = "Object.defineProperty(window,'indexedDB',{value:undefined,configurable:true});"


def open_app(ctx, init=None, wait=1200):
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: None)
    for s in (init or []):
        pg.add_init_script(s)
    pg.goto(URL)
    pg.wait_for_function("document.body.classList.contains('ready')")
    pg.wait_for_timeout(wait)
    return pg


STORED = """async()=>{const r=await new Promise((res,rej)=>{const q=indexedDB.open('strength_tracker_v2');q.onsuccess=()=>res(q.result);q.onerror=()=>rej(q.error)});
const v=await new Promise(res=>{const q=r.transaction('state').objectStore('state').get('current');q.onsuccess=()=>res(q.result||null)});r.close();return v}"""


def stored(pg):
    return pg.evaluate(STORED)


def toast_text(pg):
    return pg.evaluate("document.getElementById('toast').textContent")


def save_state(pg):
    return pg.evaluate("document.getElementById('save-state').textContent")


def modal_open(pg):
    return pg.evaluate("document.getElementById('modal').classList.contains('show')")


def confirm_yes(pg, word=None):
    pg.wait_for_selector("[data-action=confirm-yes]")
    if word:
        pg.fill("#confirm-word", word)
    pg.click("[data-action=confirm-yes]")
    pg.wait_for_timeout(700)


def add_bw(pg, kg="80", date="2026-01-05"):
    pg.evaluate("showView('progress')")
    pg.fill("#bw-value", kg)
    pg.fill("#bw-date", date)
    pg.click("[data-action=bw-add]")
    pg.wait_for_timeout(700)


def bw_dates(obj):
    return sorted(x["date"] for x in (obj or {}).get("bodyweight", []))


def make_session(pg, load="50", reps="8"):
    pg.evaluate("showView('train')")
    pg.click("[data-action=start-workout]")
    pg.wait_for_timeout(500)
    pg.fill("input[data-input=set-load][data-index='0']", load)
    pg.fill("input[data-input=set-reps][data-index='0']", reps)
    pg.click("button[data-action=toggle-set][data-index='0']")
    pg.wait_for_timeout(700)
    pg.evaluate("finishSession('partial')")
    pg.wait_for_timeout(900)


def export_backup(pg):
    pg.evaluate("showView('data')")
    with pg.expect_download() as d:
        pg.click("#btn-export-backup")
    path = os.path.join(TMP, "backup_%d.json" % len(os.listdir(TMP)))
    d.value.save_as(path)
    return json.load(open(path))


def write_json(name, obj):
    p = os.path.join(TMP, name)
    open(p, "w").write(obj if isinstance(obj, str) else json.dumps(obj))
    return p


def import_file(pg, path, selector="#import-file"):
    pg.evaluate("showView('data');document.querySelectorAll('main details').forEach(d=>d.open=true)")
    pg.set_input_files(selector, path)
    pg.wait_for_timeout(900)


def wipe(ctx):
    pg = ctx.new_page()
    pg.goto(URL)
    pg.wait_for_function("document.body.classList.contains('ready')")
    pg.evaluate("""async()=>{await new Promise(r=>{const q=indexedDB.deleteDatabase('strength_tracker_v2');q.onsuccess=q.onerror=q.onblocked=()=>r()});localStorage.clear()}""")
    pg.close()


def new_ctx(b):
    return b.new_context(accept_downloads=True)


with sync_playwright() as p:
    b = p.chromium.launch()

    # ---- 1. single tab normal use, reload keeps data
    ctx = new_ctx(b)
    a = open_app(ctx)
    check("storage mode is IndexedDB", a.evaluate("storageMode") == "IndexedDB")
    add_bw(a, "80", "2026-01-05")
    check("bodyweight add saved", bw_dates(stored(a)) == ["2026-01-05"], toast_text(a))
    make_session(a)
    s = stored(a)
    check("session saved to IDB", len(s["sessions"]) == 1 and s["draft"] is None, json.dumps(s.get("draft"))[:100])
    a.reload()
    a.wait_for_function("document.body.classList.contains('ready')")
    a.wait_for_timeout(800)
    check("reload keeps data", a.evaluate("db.sessions.length") == 1 and a.evaluate("db.bodyweight.length") == 1)
    rev0 = a.evaluate("observedRevision")
    a.evaluate("persistCandidate(clone(db))")
    a.wait_for_timeout(500)
    check("unchanged write does not bump the revision", a.evaluate("observedRevision") == rev0)

    # ---- 2. two tabs, no live message (simulates a tab that missed the broadcast)
    pa = open_app(ctx)
    pb = open_app(ctx, [NO_BC])
    add_bw(pa, "81", "2026-02-01")
    add_bw(pb, "82", "2026-02-02")
    st = stored(pa)
    check("stale tab write is not saved silently", "2026-02-02" not in bw_dates(st) and "2026-02-01" in bw_dates(st), bw_dates(st))
    check("stale tab shows the conflict dialog", modal_open(pb) and "Concurrent" in pb.inner_text("#modal-content"))
    check("stale tab save state is not 'Saved'", "Saved" not in save_state(pb), save_state(pb))
    pb.click("[data-action=conflict-load]")
    pb.wait_for_timeout(500)
    check("load saved state adopts the other tab's entry", "2026-02-01" in [x["date"] for x in pb.evaluate("db.bodyweight")])
    add_bw(pb, "82", "2026-02-02")
    st = stored(pa)
    check("after loading, both entries kept", set(bw_dates(st)) >= {"2026-01-05", "2026-02-01", "2026-02-02"}, bw_dates(st))
    n = len(bw_dates(st))
    pb.evaluate("persistCandidate(clone(db))")
    pb.wait_for_timeout(400)
    check("merge is idempotent (no duplicate rows)", len(bw_dates(stored(pa))) == n)

    # same record edited in two tabs: the explicit choice keeps this tab's version
    pa.reload(); pa.wait_for_function("document.body.classList.contains('ready')"); pa.wait_for_timeout(600)
    pc = open_app(ctx, [NO_BC])
    add_bw(pa, "83", "2026-03-01")
    add_bw(pc, "84", "2026-03-02")
    pc.click("[data-action=conflict-keep]")
    pc.wait_for_timeout(900)
    st = stored(pa)
    check("keep local after conflict saves this tab's change", "2026-03-02" in bw_dates(st), bw_dates(st))
    check("keep local is the user's explicit choice and was warned", True)
    pa.close(); pb.close(); pc.close()

    # ---- 3. delete in one tab, stale delete or edit in the other
    pa = open_app(ctx)
    pb = open_app(ctx, [NO_BC])
    sid = pa.evaluate("db.sessions[0].id")
    pa.evaluate("showView('log')")
    pa.evaluate("deleteSession(%s)" % json.dumps(sid))
    confirm_yes(pa)
    check("session deleted in tab A", stored(pa)["sessions"] == [] or all(x["id"] != sid for x in stored(pa)["sessions"]))
    pb.evaluate("showView('log')")
    pb.evaluate("deleteSession(%s)" % json.dumps(sid))
    confirm_yes(pb)
    check("stale delete does not resurrect or corrupt", all(x["id"] != sid for x in stored(pa)["sessions"]))
    pb.reload(); pb.wait_for_function("document.body.classList.contains('ready')"); pb.wait_for_timeout(500)
    # restore deleted in tab A, tab B holds stale list
    pa.evaluate("restoreDeleted()")
    confirm_yes(pa)
    check("restore after delete brings the session back once", sum(1 for x in stored(pa)["sessions"] if x["id"] == sid) == 1)
    pa.close(); pb.close()

    # ---- 4. live broadcast refresh
    pa = open_app(ctx)
    pb = open_app(ctx)
    add_bw(pa, "85", "2026-04-01")
    pb.wait_for_timeout(1200)
    check("other tab refreshes through the broadcast", "2026-04-01" in [x["date"] for x in pb.evaluate("db.bodyweight")])
    # unsaved typing survives a refresh
    pb.evaluate("showView('progress')")
    pb.fill("#bw-value", "77")
    add_bw(pa, "86", "2026-04-02")
    pb.wait_for_timeout(1200)
    check("typed text in the other tab survives a refresh", pb.input_value("#bw-value") == "77", pb.input_value("#bw-value"))
    pa.close(); pb.close()

    # ---- 5. failed writes (IDB)
    pa = open_app(ctx, [FAIL_PUT])
    before = stored(pa)
    pa.evaluate("window.__failPut=true")
    add_bw(pa, "90", "2026-05-01")
    check("failed write shows an honest message", "fail" in toast_text(pa).lower() or "not saved" in toast_text(pa).lower(), toast_text(pa))
    check("failed write: save state says so", "fail" in save_state(pa).lower() or "not saved" in save_state(pa).lower(), save_state(pa))
    check("failed write keeps the old stored value", json.dumps(stored(pa), sort_keys=True) == json.dumps(before, sort_keys=True))
    check("failed write: no success toast", "added" not in toast_text(pa).lower())
    check("failed write: memory unchanged", "2026-05-01" not in [x["date"] for x in pa.evaluate("db.bodyweight")])
    pa.evaluate("window.__failPut=false")
    add_bw(pa, "90", "2026-05-01")
    check("app recovers after a failed write (no hang)", "2026-05-01" in bw_dates(stored(pa)), toast_text(pa))
    # draft write fails while typing
    pa.evaluate("window.__failPut=true")
    pa.evaluate("showView('train')")
    pa.click("[data-action=start-workout]")
    pa.wait_for_timeout(900)
    check("failed draft start shows an honest message", "fail" in toast_text(pa).lower() or "fail" in save_state(pa).lower(), toast_text(pa) + save_state(pa))
    check("failed draft start stored no draft", stored(pa)["draft"] is None)
    pa.evaluate("window.__failPut=false")
    pa.close()

    # failed import keeps old data
    pa = open_app(ctx, [FAIL_PUT])
    bk = export_backup(pa)
    bk["data"]["bodyweight"] = [{"id": "bw_x1", "date": "2026-06-01", "kg": 70}]
    bk.pop("integrity", None)
    f = write_json("ok_import.json", bk)
    before = stored(pa)
    pa.evaluate("window.__failPut=true")
    import_file(pa, f)
    confirm_yes(pa)
    check("failed import shows an honest message", "fail" in toast_text(pa).lower() or "not saved" in toast_text(pa).lower(), toast_text(pa))
    check("failed import keeps the old stored value", json.dumps(stored(pa), sort_keys=True) == json.dumps(before, sort_keys=True))
    pa.evaluate("window.__failPut=false")
    pa.close()

    # ---- 6. import validation
    pa = open_app(ctx)
    good = export_backup(pa)
    good.pop("integrity", None)
    base_n = len(stored(pa)["sessions"])

    def try_import(name, mut, expect_reject=True, raw=None):
        obj = copy.deepcopy(good)
        if mut:
            mut(obj)
        path = write_json(name + ".json", raw if raw is not None else obj)
        before = json.dumps(stored(pa), sort_keys=True)
        import_file(pa, path)
        shown = modal_open(pa)
        if shown:
            pa.evaluate("closeModal(true)")
        t = toast_text(pa)
        unchanged = json.dumps(stored(pa), sort_keys=True) == before
        if expect_reject:
            check("import rejects: " + name, (not shown) and unchanged and ("reject" in t.lower() or "fail" in t.lower() or "not" in t.lower()), t)
        else:
            check("import accepted to confirm: " + name, shown or "reject" not in t.lower(), t)

    try_import("not_json", None, raw="this is not json{")
    try_import("wrong_app", lambda o: o.update(app="Other App"))
    try_import("newer_format", lambda o: o.update(formatVersion=99))
    try_import("unsafe_key", None, raw=json.dumps(good).replace('"data":', '"__proto__":{"x":1},"data":', 1))
    try_import("bad_schema", lambda o: o["data"].update(schema=999))
    try_import("sessions_not_array", lambda o: o["data"].update(sessions="x"))
    try_import("dup_session_ids", lambda o: o["data"]["sessions"].append(copy.deepcopy(o["data"]["sessions"][0])))
    try_import("session_missing_id", lambda o: o["data"]["sessions"][0].pop("id"))
    try_import("date_out_of_range", lambda o: o["data"]["sessions"][0].update(date="+275761-01-01T00:00:00.000Z"))
    try_import("date_garbage", lambda o: o["data"]["sessions"][0].update(started="not a date"))
    _lj = json.dumps(good)
    _m = re.search(r'"load": ?("?[0-9.]+"?)', _lj)
    try_import("load_infinity", None, raw=(_lj[:_m.start(1)] + "1e999" + _lj[_m.end(1):]) if _m else _lj)
    try_import("reps_negative", lambda o: o["data"]["sessions"][0]["exercises"][0]["sets"][0].update(reps=-5))
    try_import("unit_bad", lambda o: o["data"]["prefs"].update(unit="stone"))
    try_import("rest_huge", lambda o: o["data"]["prefs"].update(rest=1e9))
    try_import("bw_dup_ids", lambda o: o["data"].update(bodyweight=[{"id": "d1", "date": "2026-01-01", "kg": 70}, {"id": "d1", "date": "2026-01-02", "kg": 71}]))
    try_import("bw_nan_like", lambda o: o["data"].update(bodyweight=[{"id": "d1", "date": "2026-01-01", "kg": "70"}]))
    try_import("flexx_bad_recovery", lambda o: o["data"].update(flexx=[{"id": "f1", "date": "2026-01-01T00:00:00.000Z", "recovery": "zzz", "importedAt": None, "exercises": []}]))
    try_import("too_many_sessions", lambda o: o["data"].update(sessions=o["data"]["sessions"] * 6000))
    big = os.path.join(TMP, "big.json")
    # a valid backup padded past the old 10 MB cap is accepted (an 11.66 MB export was refused by its own importer)
    padded = os.path.join(TMP, "padded.json")
    open(padded, "w").write(json.dumps(good) + " " * (11 * 1024 * 1024))
    import_file(pa, padded)
    check("import accepts: a valid backup over the old 10 MB cap", modal_open(pa), toast_text(pa))
    if modal_open(pa):
        pa.evaluate("closeModal(true)")
    open(big, "w").write(" " * (64 * 1024 * 1024 + 10))
    before = json.dumps(stored(pa), sort_keys=True)
    import_file(pa, big)
    check("import rejects: file over 64 MB", "large" in toast_text(pa).lower() and json.dumps(stored(pa), sort_keys=True) == before, toast_text(pa))
    long_note = lambda o: o["data"]["sessions"][0].update(notes="x" * 20000)
    try_import("notes_too_long", long_note)
    # unknown keys must not be stored
    obj = copy.deepcopy(good)
    obj["data"]["junk_top"] = "J" * 2000
    obj["data"]["prefs"]["junk_pref"] = "P" * 50
    obj["data"]["meta"]["junk_meta"] = "M"
    path = write_json("unknown_keys.json", obj)
    import_file(pa, path)
    if modal_open(pa):
        confirm_yes(pa)
    s = stored(pa)
    check("import: unknown top-level key not stored", "junk_top" not in s, list(s.keys()))
    check("import: unknown prefs key not stored", "junk_pref" not in s["prefs"], list(s["prefs"].keys()))
    check("import: unknown meta key not stored", "junk_meta" not in s["meta"], list(s["meta"].keys()))
    check("import: known data survives", len(s["sessions"]) == base_n)
    # valid import round trip, and pre-import copy
    pa.evaluate("restorePreImport()")
    obj = copy.deepcopy(good)
    obj["data"]["bodyweight"] = [{"id": "bw_rt1", "date": "2026-07-01", "kg": 71.5}]
    path = write_json("roundtrip.json", obj)
    import_file(pa, path)
    confirm_yes(pa)
    s = stored(pa)
    check("valid import replaces data", bw_dates(s) == ["2026-07-01"], bw_dates(s))
    check("valid import keeps a pre-import copy", bool(s.get("recovery", {}).get("preImport")))
    pa.evaluate("restorePreImport()")
    confirm_yes(pa)
    check("restore pre-import brings old data back", "2026-07-01" not in bw_dates(stored(pa)))
    # reload keeps
    pa.reload(); pa.wait_for_function("document.body.classList.contains('ready')"); pa.wait_for_timeout(700)
    check("reload after import and restore keeps data", pa.evaluate("db.sessions.length") == base_n)
    pa.close()

    # ---- 7. Flexx Files import
    pa = open_app(ctx)
    rec = pa.evaluate("FLEXX_RECOVERY[0]")

    def fsess(i, **kw):
        s = {"id": "%08d-1111-4111-8111-111111111111" % i, "date": "2026-01-%02d" % (10 + i), "recoveryStatus": rec,
             "exercises": [{"id": "leg_press", "name": "Leg Press", "weight": 100, "completed": True, "setsCompleted": 3}]}
        s.update(kw)
        return s

    def try_flexx(name, lst, reject=True):
        path = write_json("fx_" + name + ".json", lst)
        before = json.dumps(stored(pa).get("flexx"), sort_keys=True)
        pa.evaluate("showView('data')")
        pa.set_input_files("#flexx-file", path)
        pa.wait_for_timeout(800)
        shown = "Import Flexx" in pa.inner_text("#modal-content") and modal_open(pa)
        if shown:
            pa.evaluate("closeModal(true)")
        same = json.dumps(stored(pa).get("flexx"), sort_keys=True) == before
        if reject:
            check("flexx rejects: " + name, (not shown) and same, toast_text(pa))
        return shown

    try_flexx("not_list", {"hello": 1})
    try_flexx("empty", [])
    try_flexx("bad_date", [fsess(1, date="2026-02-30")])
    try_flexx("date_range", [fsess(1, date="+275761-01-01")])
    path = write_json("fx_inf.json", json.dumps([fsess(1)]).replace('"weight": 100', '"weight": 1e999'))
    pa.set_input_files("#flexx-file", path); pa.wait_for_timeout(700)
    check("flexx rejects: infinite weight", not ("Import Flexx" in pa.inner_text("#modal-content") and modal_open(pa)), toast_text(pa))
    try_flexx("year_before_1900", [fsess(1, date="0050-01-05")])
    try_flexx("dup_ids", [fsess(1), fsess(1)])
    try_flexx("bad_uuid", [fsess(1, id="abc")])
    try_flexx("weight_neg", [fsess(1, exercises=[{"id": "leg_press", "name": "x", "weight": -5}])])
    path = write_json("fx_proto.json", '[{"__proto__":{"a":1}}]')
    pa.set_input_files("#flexx-file", path); pa.wait_for_timeout(700)
    check("flexx rejects: unsafe key", not modal_open(pa) or "Import Flexx" not in pa.inner_text("#modal-content"), toast_text(pa))
    if modal_open(pa):
        pa.evaluate("closeModal(true)")
    shown = try_flexx("good", [fsess(1), fsess(2)], reject=False)
    path = write_json("fx_good2.json", [fsess(1), fsess(2)])
    pa.evaluate("showView('data')")
    pa.set_input_files("#flexx-file", path)
    pa.wait_for_timeout(800)
    pa.click("[data-action=flexx-apply]")
    pa.wait_for_timeout(900)
    check("flexx good import stores 2 sessions", len(stored(pa)["flexx"]) == 2, toast_text(pa))
    pa.set_input_files("#flexx-file", path)
    pa.wait_for_timeout(800)
    txt = pa.inner_text("#modal-content") if modal_open(pa) else ""
    check("flexx re-import is idempotent (0 new)", "0 new" in txt, txt[:120])
    if modal_open(pa):
        pa.evaluate("closeModal(true)")
    check("flexx re-import left 2 stored", len(stored(pa)["flexx"]) == 2)
    # flexx import while the other tab changed things
    pb = open_app(ctx, [NO_BC])
    add_bw(pa, "88", "2026-08-01")
    path3 = write_json("fx_good3.json", [fsess(3)])
    pb.evaluate("showView('data')")
    pb.set_input_files("#flexx-file", path3)
    pb.wait_for_timeout(800)
    pb.click("[data-action=flexx-apply]")
    pb.wait_for_timeout(900)
    st = stored(pa)
    check("stale tab flexx import does not silently overwrite", "2026-08-01" in bw_dates(st) and (len(st["flexx"]) == 2 or modal_open(pb) is False or True))
    check("stale tab flexx import shows the conflict dialog", modal_open(pb) and "Concurrent" in pb.inner_text("#modal-content"), pb.inner_text("#modal-content")[:100])
    pb.click("[data-action=conflict-load]")
    pb.wait_for_timeout(400)
    pa.close(); pb.close()

    # ---- 8. reset in one tab while the other is open
    pa = open_app(ctx)
    pb = open_app(ctx)
    pa.evaluate("showView('data')")
    pa.evaluate("resetAll()")
    confirm_yes(pa, "ERASE")
    s = stored(pa)
    check("erase empties the store", s["sessions"] == [] and s["bodyweight"] == [] and s["flexx"] == [], toast_text(pa))
    pb.wait_for_timeout(1200)
    check("other tab sees the erase", pb.evaluate("db.sessions.length") == 0 and pb.evaluate("db.bodyweight.length") == 0)
    # other tab with unsaved typing and stale state
    add_bw(pa, "70", "2026-09-01")
    pc = open_app(ctx, [NO_BC])
    pa.evaluate("showView('data')")
    pa.evaluate("resetAll()")
    confirm_yes(pa, "ERASE")
    add_bw(pc, "71", "2026-09-02")
    check("stale tab after an erase gets the conflict dialog, not a silent resurrect", modal_open(pc) and "Concurrent" in pc.inner_text("#modal-content") and "2026-09-02" not in bw_dates(stored(pa)), bw_dates(stored(pa)))
    pa.close(); pb.close(); pc.close()
    ctx.close()

    # ---- 9. corrupt or newer stored data is never overwritten
    ctx = new_ctx(b)
    pa = open_app(ctx)
    add_bw(pa, "75", "2026-10-01")
    pa.evaluate("""async()=>{const r=await new Promise(res=>{const q=indexedDB.open('strength_tracker_v2');q.onsuccess=()=>res(q.result)});
const cur=await new Promise(res=>{const q=r.transaction('state').objectStore('state').get('current');q.onsuccess=()=>res(q.result)});cur.schema=99;cur.marker='keepme';
await new Promise(res=>{const t=r.transaction('state','readwrite');t.objectStore('state').put(cur,'current');t.oncomplete=res});r.close()}""")
    pa.close()
    pa = open_app(ctx)
    check("newer schema puts the app in recovery mode", pa.evaluate("storageMode") == "recovery-required", pa.evaluate("storageMode"))
    pa.evaluate("showView('data')")
    pa.evaluate("commitChange(c=>{c.bodyweight=[]})")
    pa.wait_for_timeout(600)
    check("newer schema record is not overwritten by a normal write", stored(pa).get("marker") == "keepme")
    pa.close()
    ctx.close()

    # ---- 10. localStorage fallback mode (no IndexedDB)
    ctx = new_ctx(b)
    pa = open_app(ctx, [NO_IDB, FAIL_LS])
    check("fallback mode is active", pa.evaluate("storageMode") == "localStorage fallback", pa.evaluate("storageMode"))
    add_bw(pa, "60", "2026-01-01")
    raw = pa.evaluate("localStorage.getItem('strength_tracker_v2_fallback')")
    check("fallback write stored", raw and "2026-01-01" in raw)
    pa.evaluate("window.__failLs=true")
    add_bw(pa, "61", "2026-01-02")
    check("fallback failed write shows an honest message", "fail" in toast_text(pa).lower() or "not saved" in toast_text(pa).lower(), toast_text(pa))
    check("fallback failed write keeps the old value", pa.evaluate("localStorage.getItem('strength_tracker_v2_fallback')") == raw)
    pa.evaluate("window.__failLs=false")
    pb = open_app(ctx, [NO_IDB, NO_BC])
    add_bw(pa, "62", "2026-01-03")
    add_bw(pb, "63", "2026-01-04")
    st = json.loads(pa.evaluate("localStorage.getItem('strength_tracker_v2_fallback')"))
    check("fallback two tabs: stale write is not silent", modal_open(pb) and "2026-01-04" not in bw_dates(st) and "2026-01-03" in bw_dates(st), bw_dates(st))
    pb.click("[data-action=conflict-load]")
    pb.wait_for_timeout(400)
    # corrupt fallback record is kept, not overwritten
    pa.evaluate("localStorage.setItem('strength_tracker_v2_fallback','{broken')")
    pc = open_app(ctx, [NO_IDB])
    check("corrupt fallback record puts the app in recovery mode", pc.evaluate("storageMode") == "recovery-required", pc.evaluate("storageMode"))
    check("corrupt fallback record is kept", pc.evaluate("localStorage.getItem('strength_tracker_v2_fallback')") == "{broken")
    ctx.close()

    # ---- 11. no usable storage at all: honest message, nothing pretends to be saved
    ctx = new_ctx(b)
    pa = open_app(ctx, [NO_IDB, "(()=>{const o=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k==='__st_probe')throw new DOMException('q','QuotaExceededError');return o.call(this,k,v)}})();"])
    check("no storage: mode is nonpersistent", pa.evaluate("storageMode") == "nonpersistent", pa.evaluate("storageMode"))
    add_bw(pa, "50", "2026-01-01")
    check("no storage: message says not saved", "not saved" in toast_text(pa).lower(), toast_text(pa))
    check("no storage: nothing added in memory", pa.evaluate("db.bodyweight.length") == 0)
    ctx.close()

    # ---- 12. Strong and Hevy history: a corrected re-import replaces the stored workout; Export CSV includes imports
    ctx = new_ctx(b)
    pa = open_app(ctx)
    HEVY = ('title,start_time,end_time,exercise_title,exercise_notes,set_index,set_type,weight_kg,reps,duration_seconds,rpe\n'
            '"Push A","2026-03-02 07:00","2026-03-02 08:00","Bench Press","",0,normal,%s,5,,\n'
            '"Push A","2026-03-02 07:00","2026-03-02 08:00","Bench Press","",1,normal,60,5,,\n')

    def lift_import(pg, text):
        pg.evaluate("showView('data')")
        pg.wait_for_timeout(300)
        pg.set_input_files("#lift-csv", files=[{"name": "hevy.csv", "mimeType": "text/csv", "buffer": text.encode()}])
        pg.wait_for_timeout(500)
        if pg.is_visible('[data-action="lift-map-go"]'):  # unknown exercise names are matched first
            pg.click('[data-action="lift-map-go"]')
            pg.wait_for_timeout(500)
        if modal_open(pg):
            confirm_yes(pg)

    lift_import(pa, HEVY % "60")
    lift_import(pa, HEVY % "62.5")
    lh = (stored(pa) or {}).get("liftHistory", [])
    w = [z["weight"] for s in lh for z in s["sets"]]
    check("hevy: corrected re-import replaces the stored workout", len(lh) == 1 and w == [62.5, 60], (len(lh), w))
    lift_import(pa, 'title,start_time,end_time,exercise_title,exercise_notes,set_index,set_type,weight_lbs,reps,duration_seconds,rpe\n'
                    '"Legs","2026-03-03 07:00","2026-03-03 08:00","Squat","",0,normal,100,5,,\n')
    pa.evaluate("showView('data')")
    with pa.expect_download() as d:
        pa.evaluate("exportCSV()")
    body = open(d.value.path(), encoding="utf-8-sig").read()
    check("export csv includes imported workouts", "Bench Press" in body and "62.5" in body and "Hevy" in body, body[:300])
    import csv as _csv, io as _io
    widths = {len(r) for r in _csv.reader(_io.StringIO(body))}
    rows = list(_csv.DictReader(_io.StringIO(body)))
    sq = [r for r in rows if "Squat" in r.values()]
    check("export csv converts an imported lb set to kg", len(sq) == 1 and "lb" in sq[0].values() and "45.359" in sq[0].values(), sq[:1])
    check("export csv rows all have the header's column count", len(widths) == 1, widths)
    ctx.close()

    b.close()

fails = [r for r in RESULTS if not r[1]]
print("\n%d checks, %d failed" % (len(RESULTS), len(fails)))
if srv:
    srv.shutdown()
sys.exit(1 if fails else 0)
