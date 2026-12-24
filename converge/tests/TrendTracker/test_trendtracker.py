"""TrendTracker storage and import harness (Playwright, chromium, headless).

Run:  python test_trendtracker.py [--url URL] [--src PATH] [--port 8834]
  --url  test an already served or built page (the CSP meta must allow the app to run)
  default: copy sources/apps/APPS-TOOL-ChartChomp-v*.html, strip the CSP meta in the copy, serve it.
Exit code 0 when every check passes. No personal data is used.
"""
import sys, os, glob, json, argparse, tempfile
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
    src = args.src or sorted(glob.glob(os.path.join(ROOT, "sources", "apps", "APPS-TOOL-ChartChomp-v*.html")))[-1]
    srv, URL = prepare(src, args.port)

TMP = tempfile.mkdtemp(prefix="tt_")
RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond), detail))
    print(("PASS " if cond else "FAIL ") + name + (("  [" + str(detail)[:300] + "]") if (detail and not cond) else ""))


def csvfile(name, text):
    p = os.path.join(TMP, name)
    open(p, "w", newline="").write(text)
    return p


def basic_csv(n=20, unit="kg"):
    return "date,weight,unit\n" + "\n".join("2026-01-%02d,%.1f,%s" % (d, 80 + d * 0.1, unit) for d in range(1, n + 1))


def open_app(ctx):
    pg = ctx.new_page()
    pg.goto(URL)
    pg.wait_for_selector("text=+ Import CSV")
    return pg


def modal_ok(pg, text=None):
    pg.wait_for_selector(".lfa-modal-backdrop")
    if text is not None:
        pg.fill(".lfa-modal input", text)
    pg.click(".lfa-modal button[data-primary]")
    pg.wait_for_timeout(600)


def start_import(pg, path):
    pg.click("text=+ Import CSV")
    pg.set_input_files("input[type=file][accept*=csv]", path)
    pg.wait_for_selector("button:has-text('Confirm & Import'):not([disabled])")


def import_csv(pg, path):
    start_import(pg, path)
    pg.click("text=Confirm & Import")
    pg.wait_for_timeout(1200)


DB = """async()=>{const r=await new Promise((res,rej)=>{const q=indexedDB.open('TSDashDB');q.onsuccess=()=>res(q.result);q.onerror=()=>rej(q.error)});
const out={};for(const n of ['datasets','points','metric_settings']){out[n]=await new Promise(res=>{const q=r.transaction(n).objectStore(n).getAll();q.onsuccess=()=>res(q.result)})}r.close();return out}"""


def db(pg):
    return pg.evaluate(DB)


def note(pg):
    return pg.evaluate("()=>{const n=document.getElementById('ts-note');return n?n.textContent:''}")


def open_more(pg):
    if pg.locator("#ts-guided[open]").count() == 0:
        pg.click("#ts-guided summary")
    pg.wait_for_function("()=>/(Show|Hide) more analysis/.test(document.body.innerText)")
    if pg.locator("text=Show more analysis").count():
        pg.click("text=Show more analysis")
    pg.evaluate("()=>document.querySelectorAll('#ts-guided details').forEach(d=>d.open=true)")
    pg.wait_for_selector("[aria-label='Recurrence tolerance']")


def fail_writes(pg, on=True):
    pg.evaluate("""(on)=>{const P=IDBObjectStore.prototype;if(on){window.__orig={};for(const k of ['put','add','delete','clear']){window.__orig[k]=P[k];P[k]=function(){throw new DOMException('quota','QuotaExceededError')}}}else{for(const k in window.__orig)P[k]=window.__orig[k]}}""", on)


def wipe(ctx):
    pg = open_app(ctx)
    pg.evaluate("""async()=>{await new Promise(r=>{const q=indexedDB.open('TSDashDB');q.onsuccess=()=>{const d=q.result;const t=d.transaction(['datasets','points','metric_settings'],'readwrite');for(const n of ['datasets','points','metric_settings'])t.objectStore(n).clear();t.oncomplete=()=>{d.close();r()}}})}""")
    pg.close()


def add_marker(pg, text):
    pg.fill("input[type=text]:not([aria-label])", text)
    pg.click("text=Add marker")
    pg.wait_for_timeout(500)


def preview_rows(pg):
    return pg.evaluate("()=>[...document.querySelectorAll('tbody tr')].map(r=>[...r.children].map(c=>c.textContent))")


with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context()

    # 1 unit preview
    pg = open_app(ctx)
    start_import(pg, csvfile("nounit.csv", "date,weight\n2026-01-01,80\n2026-01-02,81\n"))
    rows = preview_rows(pg)
    check("unit preview without unit shows placeholder, not the word 'unit'", rows and all(r[3] == "(none given)" for r in rows), rows[:1])
    pg.close()
    pg = open_app(ctx)
    start_import(pg, csvfile("lbs.csv", "date,weight,unit\n2026-01-01,80,lbs\n2026-01-02,81,\n"))
    rows = preview_rows(pg)
    check("unit preview uses the dataset unit (lbs -> lb)", rows and rows[0][3] == "lb", rows[:2])
    check("unit preview empty cell shows placeholder", rows and rows[1][3] == "(none given)", rows[:2])
    pg.close()
    pg = open_app(ctx)
    start_import(pg, csvfile("fixed.csv", "date,weight\n2026-01-01,80\n"))
    has = pg.locator("#import-unit").count() > 0
    if has:
        pg.fill("#import-unit", "kg")
    rows = preview_rows(pg)
    check("unit preview uses the fixed unit when typed", has and rows[0][3] == "kg", (has, rows[:1]))
    pg.close()
    wipe(ctx)

    # 2 normal import, reload keeps data, tolerance hint
    A = open_app(ctx)
    import_csv(A, csvfile("a.csv", basic_csv()))
    d = db(A)
    check("single tab import stores dataset and 20 points", len(d["datasets"]) == 1 and len(d["points"]) == 20, (len(d["datasets"]), len(d["points"])))
    A.reload()
    A.wait_for_selector("text=Visible window")
    A.wait_for_timeout(600)
    check("reload keeps data", len(db(A)["datasets"]) == 1 and "20 of 20 points" in A.inner_text("body"))
    open_more(A)
    txt = A.inner_text("body")
    tail = txt.split("Latest value recurs")[1][:120] if "Latest value recurs" in txt else ""
    check("tolerance hint is shown next to the recurrence result", "tolerance" in tail, tail)

    # 3 tolerance write via the recurrence box (dirty flag) and via the settings box
    A.fill("[aria-label='Recurrence tolerance']", "2.5")
    A.wait_for_timeout(900)
    ms = db(A)["metric_settings"]
    check("tolerance typed in the recurrence box is saved", len(ms) == 1 and abs(ms[0]["tolerance"] - 2.5) < 1e-9, ms)
    check("hint shows the tolerance in use", "tolerance 2.5" in A.inner_text("body"))
    st = A.locator("section:has-text('Metric tolerance') input[type=number]")
    st.fill("1.5")
    A.wait_for_timeout(900)
    ms = db(A)["metric_settings"]
    check("tolerance typed in the Settings box is saved", len(ms) == 1 and abs(ms[0]["tolerance"] - 1.5) < 1e-9, ms)
    A.reload()
    A.wait_for_timeout(900)
    open_more(A)
    check("tolerance reloaded into the box", A.input_value("[aria-label='Recurrence tolerance']") == "1.5")

    A.reload()
    A.wait_for_timeout(900)
    open_more(A)
    A.locator("section:has-text('Metric tolerance') input[type=number]").fill("0.7")
    A.wait_for_timeout(900)
    ms = db(A)["metric_settings"]
    check("Settings box edit alone (fresh page) is saved", abs(ms[0]["tolerance"] - 0.7) < 1e-9, ms)

    # 4 two tabs: markers in both tabs are both kept
    B = open_app(ctx)
    B.wait_for_selector("text=Visible window")
    add_marker(A, "from A")
    add_marker(B, "from B")
    anns = db(A)["datasets"][0].get("annotations", [])
    check("two tabs add different markers: both kept", sorted(a["text"] for a in anns) == ["from A", "from B"], anns)
    add_marker(A, "from A")
    anns = db(A)["datasets"][0].get("annotations", [])
    check("same text twice adds a second marker, ids unique", len(anns) == 3 and len({a["id"] for a in anns}) == 3, anns)

    # 5 aggregation and tolerance edited from different tabs keep both fields
    open_more(B)
    B.locator("select:has(option[value=day_avg])").select_option("day_avg")
    B.wait_for_timeout(600)
    A.fill("[aria-label='Recurrence tolerance']", "3")
    A.wait_for_timeout(900)
    ms = db(A)["metric_settings"]
    check("tolerance in tab A and aggregation in tab B: both kept, one row", len(ms) == 1 and ms[0]["day_aggregation"] == "day_avg" and abs(ms[0]["tolerance"] - 3) < 1e-9, ms)

    # 6 failed write shows honest message and keeps the old value
    fail_writes(A)
    A.fill("[aria-label='Recurrence tolerance']", "9")
    A.wait_for_timeout(900)
    n = note(A)
    check("failed tolerance write says Not saved", "Not saved" in n, n)
    fail_writes(A, False)
    check("failed write keeps the old stored value", abs(db(A)["metric_settings"][0]["tolerance"] - 3) < 1e-9)
    fail_writes(A)
    add_marker(A, "x")
    n = note(A)
    check("failed marker write says Not saved, no 'Marker added'", "Not saved" in n and "Marker added" not in n, n)
    fail_writes(A, False)
    check("failed marker write stored nothing", len(db(A)["datasets"][0]["annotations"]) == 3)
    fail_writes(A)
    A.click("button[aria-label^='Rename']")
    modal_ok(A, "Renamed")
    n = note(A)
    check("failed rename says Not saved", "Not saved" in n, n)
    fail_writes(A, False)
    check("failed rename kept the name", db(A)["datasets"][0]["name"] == "a")
    fail_writes(A)
    A.click("button[aria-label^='Delete']")
    modal_ok(A)
    n = note(A)
    check("failed delete says Not saved", "Not saved" in n, n)
    fail_writes(A, False)
    check("failed delete kept all data", len(db(A)["datasets"]) == 1 and len(db(A)["points"]) == 20)

    # 7 delete in B, stale edits in A
    B.click("button[aria-label^='Delete']")
    modal_ok(B)
    d = db(B)
    check("dataset deleted in tab B (points and settings too)", len(d["datasets"]) == 0 and len(d["points"]) == 0 and len(d["metric_settings"]) == 0)
    A.wait_for_timeout(500)
    if A.locator("text=Add marker").count():
        add_marker(A, "late")
        n = note(A)
        check("stale marker after delete: honest message, nothing resurrected", "deleted in another tab" in n and len(db(A)["datasets"]) == 0, n)
    else:
        check("other tab already shows the dataset gone (no stale edit possible)", len(db(A)["datasets"]) == 0)
    check("no settings resurrected after delete", len(db(A)["metric_settings"]) == 0)

    # 8 import: CSV edge cases
    wipe(ctx)
    C = open_app(ctx)
    huge = "date,metric," + "v" * 400 + ",unit\n2026-01-01," + "m" * 300 + ",1e999,kg\n2026-01-02," + "m" * 300 + ",2,kg\n+275760-09-14,x,3,kg\n99999-01-01,x,4,kg\n2026-02-30,x,5,kg\n"
    start_import(C, csvfile("huge.csv", huge))
    C.locator("select").nth(0).select_option("date")
    C.locator("select").nth(1).select_option("v" * 400)
    C.locator("select").nth(2).select_option("metric")
    C.click("text=Confirm & Import")
    C.wait_for_timeout(1500)
    d = db(C)
    pts = d["points"]
    check("csv: infinity value and impossible dates skipped, valid row kept", len(pts) == 1 and pts[0]["value"] == 2, [(x["timestamp_ms"], x["value"]) for x in pts])
    check("csv: metric key clamped to 100", len(pts) > 0 and all(len(x["metric_key"]) <= 100 for x in pts))
    ds = d["datasets"][0] if d["datasets"] else {}
    check("csv: column mapping strings clamped", ds and all(len(v) <= 300 for v in ds.get("column_mapping", {}).values()), ds.get("column_mapping"))
    C.close()

    # 9 JSON package round trip and validation
    wipe(ctx)
    E = open_app(ctx)
    import_csv(E, csvfile("rt.csv", basic_csv(5)))
    with E.expect_download() as dl:
        E.click("text=Export Dataset JSON")
    pkgpath = os.path.join(TMP, "pkg.json")
    dl.value.save_as(pkgpath)
    pkg = json.load(open(pkgpath))

    def import_json(pg, obj, name="p.json"):
        pth = os.path.join(TMP, name)
        open(pth, "w").write(obj if isinstance(obj, str) else json.dumps(obj))
        pg.set_input_files("input[type=file][accept*=json]", pth)
        pg.wait_for_timeout(900)

    def mutate(f):
        o = json.loads(json.dumps(pkg))
        f(o)
        return o

    import_json(E, pkg, "ok.json")
    d = db(E)
    check("json import of an exported package: new id, points kept", len(d["datasets"]) == 2 and len(d["points"]) == 10 and len({x["id"] for x in d["datasets"]}) == 2, (len(d["datasets"]), len(d["points"])))
    import_json(E, pkg, "ok2.json")
    check("importing the same package twice makes distinct datasets, no overwrite", len(db(E)["datasets"]) == 3)
    before = len(db(E)["datasets"])
    bads = {
        "newer schema": lambda o: o.update(schemaVersion=99),
        "timestamp 1e20": lambda o: o["data"]["points"][0].update(timestamp_ms=1e20),
        "value string": lambda o: o["data"]["points"][0].update(value="5"),
        "value null (NaN as JSON)": lambda o: o["data"]["points"][0].update(value=None),
        "missing dataset id": lambda o: o["data"]["dataset"].pop("id"),
        "created_at wrong type": lambda o: o["data"]["dataset"].update(created_at="x"),
        "created_at out of range": lambda o: o["data"]["dataset"].update(created_at=1e20),
        "timezone object": lambda o: o["data"]["dataset"].update(timezone={"a": 1}),
        "row_count negative": lambda o: o["data"]["dataset"].update(row_count=-5),
        "id too long": lambda o: o["data"]["dataset"].update(id="i" * 500),
        "raw_value object": lambda o: o["data"]["points"][0].update(raw_value={"a": 1}),
        "metric tolerance negative": lambda o: o["data"].update(metric_settings=[{"metric_key": "weight", "tolerance": -1, "day_aggregation": "none"}]),
        "proto key": lambda o: o["data"]["dataset"].update({"constructor": {"x": 1}}),
        "__proto__ key": lambda o: o["data"]["dataset"].update({"__proto__": {"polluted": True}}),
        "prototype key": lambda o: o["data"]["dataset"].update({"prototype": {"polluted": True}}),
        "points not array": lambda o: o["data"].update(points={}),
        "not json": None,
    }
    for k, f in bads.items():
        import_json(E, "{not json" if f is None else mutate(f), "bad.json")
        check("json import rejects: " + k, len(db(E)["datasets"]) == before, len(db(E)["datasets"]))
    o = mutate(lambda o: (o["data"]["dataset"].update(evil="x"), o["data"]["points"][0].update(extra="y")))
    import_json(E, o, "unk.json")
    d = db(E)
    check("json import drops unknown keys", len(d["datasets"]) == before + 1 and all("evil" not in x for x in d["datasets"]) and all("extra" not in x for x in d["points"]))
    o = mutate(lambda o: o["data"].update(metric_settings=[{"metric_key": "weight", "tolerance": 4, "day_aggregation": "day_last"}]))
    import_json(E, o, "ms.json")
    d = db(E)
    ids = {x["id"] for x in d["datasets"]}
    check("json import settings attach only to the new dataset", len([m for m in d["metric_settings"] if abs(m["tolerance"] - 4) < 1e-9]) == 1 and all(m["dataset_id"] in ids for m in d["metric_settings"]))
    n0 = len(db(E)["datasets"])
    p0 = len(db(E)["points"])
    fail_writes(E)
    import_json(E, pkg, "ok3.json")
    msg = E.inner_text("body")
    fail_writes(E, False)
    check("json import with failing storage: nothing stored, honest message", len(db(E)["datasets"]) == n0 and len(db(E)["points"]) == p0 and "Import failed" in msg, msg[-200:])
    fail_writes(E)
    start_import(E, csvfile("f.csv", basic_csv(3)))
    E.click("text=Confirm & Import")
    E.wait_for_timeout(1200)
    msg = E.inner_text("body")
    fail_writes(E, False)
    d = db(E)
    check("csv import with failing storage: nothing stored, no orphan points", len(d["datasets"]) == n0 and len(d["points"]) == p0, (len(d["datasets"]), n0, len(d["points"]), p0))
    check("csv import with failing storage: error shown", "Import failed" in msg, msg[-200:])
    E.close()

    # 10 clear all in one tab while the other is open
    wipe(ctx)
    A = open_app(ctx)
    import_csv(A, csvfile("c.csv", basic_csv(4)))
    B = open_app(ctx)
    B.wait_for_selector("text=Visible window")
    A.click("text=Reset app data")
    modal_ok(A)
    check("clear all removes everything", all(len(v) == 0 for v in db(A).values()))
    B.wait_for_timeout(600)
    check("other tab refreshed to empty after clear", "No datasets" in B.inner_text("body"), B.inner_text("body")[:200])
    check("no data resurrected after clear", all(len(v) == 0 for v in db(B).values()))
    # 11 deep links: dataset, range, panels, dialogs, stale id, Back
    wipe(ctx)
    L = open_app(ctx)
    import_csv(L, csvfile("dl.csv", basic_csv(10)))
    h = L.evaluate("location.hash")
    did = h.split("/")[1] if h.startswith("#data/") else ""
    check("deep link: opening a dataset sets an opaque #data/<id> hash", bool(did) and "dl" not in did, h)
    L.click("[aria-label='Chart range'] >> text=3M")
    L.wait_for_timeout(300)
    check("deep link: range button updates the hash", L.evaluate("location.hash") == "#data/%s/3m" % did, L.evaluate("location.hash"))
    L.click("#open-help")
    L.wait_for_timeout(300)
    check("deep link: Help dialog gets #help", L.evaluate("location.hash") == "#help" and L.evaluate("document.title").startswith("Help"))
    L.go_back()
    L.wait_for_timeout(500)
    check("deep link: Back closes the dialog", not L.evaluate("document.getElementById('help-dlg').open") and L.evaluate("location.hash") == "#data/%s/3m" % did)
    L.close()
    D = ctx.new_page()
    D.goto(URL + "#data/%s/1y/table+compare" % did)
    D.wait_for_timeout(1800)
    check("deep link: direct load restores range and panels", D.evaluate("({r:[...document.querySelectorAll('[aria-label=\"Chart range\"] button')].filter(b=>b.getAttribute('aria-pressed')=='true').map(b=>b.textContent)[0],g:document.getElementById('ts-guided').open,t:!!document.querySelector('section>button[aria-pressed=true][aria-controls]')})") == {"r": "1Y", "g": True, "t": True})
    D.goto(URL + "#data/not-a-real-id")
    D.wait_for_timeout(1500)
    check("deep link: stale id shows a note and falls back", "not on this device" in (D.evaluate("(document.getElementById('ts-note')||{}).textContent") or "") and "not-a-real-id" not in D.evaluate("location.hash"))
    D.close()
    br.close()

if srv:
    srv.shutdown()
bad = [r for r in RESULTS if not r[1]]
print("\n%d checks, %d failed" % (len(RESULTS), len(bad)))
sys.exit(1 if bad else 0)
