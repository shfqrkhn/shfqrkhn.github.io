"""Phase 10 MullMatrix: calendar file of review dates, results summary across closed cases.
Runs Chromium against the BUILT page (site/apps/tickletodo-tasks/mullmatrix/index.html), external requests blocked.
Set P10_PAGE to a page file to test another copy. Usage: python test_p10_mullmatrix.py (build first).
Synthetic data only."""
import sys, os, re, glob, json
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
PAGE = os.environ.get("P10_PAGE") or next(iter(glob.glob(os.path.join(ROOT, "site", "apps", "tickletodo-tasks", "mullmatrix", "index.html"))), "")
assert PAGE and os.path.isfile(PAGE), "build the site first"
res = []


def check(name, ok, info=""):
    res.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + (" | " + str(info) if info else ""), flush=True)


def W(pg, ms=300): pg.wait_for_timeout(ms)


SEED = """async () => {
 const ws=(await getAll('workspaces'))[0]; const ts=nowIso();
 const mk=(id,title)=>['cases',{id,workspaceId:ws.id,title,type:'decision-memo',status:'draft',owner:'local',question:'Q',evidenceSummary:'',assumptionSummary:'',choice:'',rationale:'',createdAt:ts,updatedAt:ts}];
 const jr=(id,caseId,o)=>['journals',Object.assign({id,caseId,reversibility:'',premortem:'',expected:'',confidence:null,reviewDate:'',result:'',actual:'',outcomeDate:'',updatedAt:ts},o)];
 await putMany([
  mk('case-open','Open, dated; punctuation, here'), mk('case-closed','Closed met'), mk('case-closed2','Closed missed'),
  mk('case-nodate','No date'), mk('case-zero','Closed zero conf'), mk('case-noact','Closed no actual'),
  jr('j1','case-open',{expected:'Latency drops',reviewDate:'2031-03-05',confidence:60}),
  jr('j2','case-closed',{expected:'E',confidence:80,reviewDate:'2031-01-10',result:'met',actual:'It worked',outcomeDate:'2031-01-12'}),
  jr('j3','case-closed2',{expected:'E',confidence:40,reviewDate:'2031-01-11',result:'missed',actual:'It did not',outcomeDate:'2031-01-13'}),
  jr('j4','case-nodate',{expected:'E',confidence:50}),
  jr('j5','case-zero',{expected:'E',confidence:0,reviewDate:'2031-02-01',result:'partly',actual:'Half',outcomeDate:'2031-02-02'}),
  jr('j6','case-noact',{expected:'E',reviewDate:'2031-02-03',result:'met',outcomeDate:'2031-02-04'})
 ]);
 appState.selectedWorkspaceId=ws.id; appState.selectedCaseId='case-open'; await refreshSelectorsAndCase(); await refreshReminders();
}"""


def parse_ics(text):
    assert text.startswith("BEGIN:VCALENDAR") and text.rstrip().endswith("END:VCALENDAR"), "calendar frame"
    assert "\r\n" in text
    unfolded = re.sub(r"\r\n[ \t]", "", text)
    events = []
    for blk in re.findall(r"BEGIN:VEVENT\r\n(.*?)END:VEVENT", unfolded, re.S):
        d = {}
        for ln in blk.split("\r\n"):
            if ":" in ln:
                k, v = ln.split(":", 1)
                d[k.split(";")[0]] = v
        events.append(d)
    return events


def run(pw, w, h):
    tag = "[%dx%d] " % (w, h)
    b = pw.chromium.launch()
    ctx = b.new_context(accept_downloads=True, viewport={"width": w, "height": h})
    ctx.route("http**", lambda r: r.fulfill(path=PAGE, content_type="text/html") if r.request.url == "https://offline.test/mullmatrix.html" else r.abort())
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto("https://offline.test/mullmatrix.html"); pg.wait_for_function("() => document.documentElement.dataset.appReady === 'true'", timeout=15000)
    pg.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)")

    # Baseline: empty app shows the empty summary and saves no calendar.
    check(tag + "empty summary text", "No closed cases yet" in pg.inner_text("#closed-sum-main"), pg.inner_text("#closed-sum-main"))
    pg.click("#export-ics-btn"); W(pg)
    check(tag + "empty calendar says so, no file", "No open review dates" in pg.inner_text("#status"))

    pg.evaluate(SEED); W(pg, 500)
    before = pg.evaluate("Promise.all([getAll('cases'),getAll('journals')]).then(x=>JSON.stringify(x))")

    # Row 1: calendar of review dates.
    with pg.expect_download() as dl:
        pg.click("#export-ics-btn")
    d = dl.value
    path = d.path(); txt = open(path, encoding="utf-8", newline="").read()
    check(tag + "ics file name", re.match(r"^mullmatrix-reviews-\d{8}\.ics$", d.suggested_filename), d.suggested_filename)
    try:
        evs = parse_ics(txt)
    except AssertionError as e:
        evs = []; check(tag + "ics parses", False, e)
    check(tag + "only the open dated review is exported", len(evs) == 1, [e.get("UID") for e in evs])
    if evs:
        e = evs[0]
        check(tag + "ics stable case-based uid", e.get("UID") == "mm-review-case-open-mullmatrix", e.get("UID"))
        check(tag + "ics all-day local date", e.get("DTSTART") == "20310305" and e.get("DTEND") == "20310306", (e.get("DTSTART"), e.get("DTEND")))
        check(tag + "ics title punctuation escaped", e.get("SUMMARY") == r"Review: Open\, dated\; punctuation\, here", e.get("SUMMARY"))
        check(tag + "ics description holds the expected result", e.get("DESCRIPTION") == "Expected: Latency drops", e.get("DESCRIPTION"))
    with pg.expect_download() as dl2:
        pg.click("#export-ics-btn")
    t2 = open(dl2.value.path(), encoding="utf-8", newline="").read()
    check(tag + "uids stable across exports", [e.get("UID") for e in parse_ics(t2)] == [e.get("UID") for e in evs])
    after = pg.evaluate("Promise.all([getAll('cases'),getAll('journals')]).then(x=>JSON.stringify(x))")
    check(tag + "export changes no saved data", before == after)

    # Row 2: results summary.
    s = pg.inner_text("#closed-sum-main")
    check(tag + "four closed cases paired", "4 closed with a result: 2 met, 1 partly met, 1 not met" in s, s)
    check(tag + "open case excluded and counted apart", "1 still open, not counted" in s or "2 still open, not counted" in s, s)
    check(tag + "hit rate counts partly as half", "Hit rate 63%" in s, s)
    check(tag + "zero confidence is a value, missing confidence is counted apart", "Average confidence 40%" in s and "1 with no confidence" in s, s)
    check(tag + "missing actual counted apart", "1 with no note on what happened" in s, s)
    items = pg.locator("#closed-sum-list li").all_inner_texts()
    check(tag + "summary rows list closed cases only", len(items) == 4 and not any("Open, dated" in i for i in items), items)

    # Saving a result moves the case from open to closed (UI path).
    pg.evaluate("openCaseForReview('case-open')"); W(pg, 500)
    pg.select_option("#journal-result", "met"); pg.fill("#journal-actual", "Done")
    pg.evaluate("document.getElementById('journal-outcome-form').requestSubmit()"); W(pg, 700)
    s2 = pg.inner_text("#closed-sum-main")
    check(tag + "summary updates after a result is saved", "5 closed with a result: 3 met" in s2, s2)
    pg.click("#export-ics-btn"); W(pg)
    check(tag + "no open review left after closing it", "No open review dates" in pg.inner_text("#status"))
    # Export keeps ids and journals.
    with pg.expect_download() as dj:
        pg.click("#export-json-btn")
    j = json.loads(open(dj.value.path(), encoding="utf-8").read())
    flat = json.dumps(j)
    check(tag + "json export keeps case ids and journals", "case-closed2" in flat and "2031-01-11" in flat)

    # Reload: legacy data unchanged, summary rebuilt.
    pg.reload(); pg.wait_for_function("() => document.documentElement.dataset.appReady === 'true'", timeout=15000); W(pg, 500)
    check(tag + "summary after reload", "closed with a result" in pg.inner_text("#closed-sum-main"))

    check(tag + "no horizontal overflow", pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
    small = pg.evaluate("""()=>[...document.querySelectorAll('#export-ics-btn,#closed-sum button')].filter(e=>e.offsetParent).map(e=>[e.id,e.getBoundingClientRect().height]).filter(x=>x[1]<44)""")
    check(tag + "button targets 44px", not small, small)
    check(tag + "summary is announced", pg.get_attribute("#closed-sum-main", "role") == "status")
    check(tag + "no page errors", not errs, errs)
    ctx.close(); b.close()


with sync_playwright() as pw:
    for w, h in ((390, 844), (1280, 800)):
        try:
            run(pw, w, h)
        except Exception as e:
            check("[%dx%d] run completed" % (w, h), False, repr(e)[:300])
print("%d/%d PASS" % (sum(res), len(res)))
sys.exit(0 if all(res) else 1)
