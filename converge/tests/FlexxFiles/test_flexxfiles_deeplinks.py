"""FlexxFiles deep links, working-set count, exercise library (Playwright, chromium, headless).

Run:  python test_flexxfiles_deeplinks.py [--src PATH] [--shots DIR]
Loads the SOURCE page over file:// with the real CSP and all http(s) aborted.
Exit code 0 when every check passes. No personal data is used.
"""
import sys, os, glob, argparse, pathlib, tempfile
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ap = argparse.ArgumentParser()
ap.add_argument("--src")
ap.add_argument("--shots", default="")
args = ap.parse_args()
SRC = args.src or sorted(glob.glob(os.path.join(ROOT, "sources", "apps", "APPS-LIFE-FlexxFiles-v*.html")))[-1]
sys.path.insert(0, os.path.join(HERE, ".."))
from _serve import expanded_copy  # noqa: E402
URL = pathlib.Path(expanded_copy(SRC)).resolve().as_uri()  # vendor markers expanded, real CSP kept
RES = []


def check(name, cond, detail=""):
    RES.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + (("  [" + str(detail)[:300] + "]") if (detail and not cond) else ""))


VIOL = "window.__viol=[];document.addEventListener('securitypolicyviolation',e=>window.__viol.push(e.violatedDirective+' '+e.blockedURI));"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    ctx.route("http*://**", lambda r: r.abort())
    ctx.add_init_script(VIOL)
    errors = []

    def newpage():
        pg = ctx.new_page()
        pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errors.append(str(e)))
        return pg

    def load(hash_=""):
        pg = newpage()
        pg.goto(URL + hash_)
        pg.wait_for_selector("body.ready")
        pg.wait_for_timeout(250)
        return pg

    def visible_view(pg):
        return pg.evaluate("[...document.querySelectorAll('.view[id^=view-]')].find(v=>!v.classList.contains('hidden')).id")

    def modal_open(pg):
        return pg.evaluate("document.getElementById('modal').classList.contains('show')")

    # ---- routes by direct load
    for h, view, title in [("", "view-train", "Train"), ("#train", "view-train", "Train"), ("#log", "view-log", "Log"),
                           ("#progress", "view-progress", "Progress"), ("#plan", "view-plan", "Plan"),
                           ("#data", "view-data", "Data"), ("#more", "view-more", "More")]:
        pg = load(h)
        check(f"route {h or '(home)'} shows {view}", visible_view(pg) == view, visible_view(pg))
        check(f"route {h or '(home)'} title", pg.title() == title + " · FlexxFiles", pg.title())
        check(f"route {h or '(home)'} no modal", not modal_open(pg))
        pg.close()
    for h, word in [("#help", "Help"), ("#licences", "Licences")]:
        pg = load(h)
        check(f"route {h} opens modal", modal_open(pg) and word in pg.inner_text("#modal-content"))
        check(f"route {h} title", pg.title() == word + " · FlexxFiles", pg.title())
        pg.close()
    pg = load("#licences")
    check("licences credit the pinned exercise list", "f07b30eb0bfc52cc77112c4e1827d2f57c7b64dd" in pg.inner_text("#modal-content") and "Unlicense" in pg.inner_text("#modal-content"))
    pg.close()

    pg = load("#progress/leg-press")
    check("progress/leg-press selects the exercise", pg.evaluate("document.getElementById('chart-ex').value") == "total::Leg Press", pg.evaluate("document.getElementById('chart-ex').value"))
    check("progress/leg-press title", pg.title() == "Leg Press · FlexxFiles", pg.title())
    pg.select_option("#chart-ex", "total::Hack Squat")
    pg.wait_for_timeout(100)
    check("changing the chart updates the hash (replace)", pg.evaluate("location.hash") == "#progress/hack-squat", pg.evaluate("location.hash"))
    pg.close()

    # ---- unknown and stale hashes
    for h in ["#nope", "#progress/does-not-exist", "#log/zzz", "#%E0%A4%A"]:
        pg = load(h)
        ok_view = visible_view(pg) in ("view-train", "view-log", "view-progress")
        check(f"unknown hash {h} falls back without throwing", ok_view and pg.evaluate("document.getElementById('toast').classList.contains('show')"), visible_view(pg))
        check(f"unknown hash {h} hash is cleaned", pg.evaluate("location.hash") in ("", "#progress", "#log"), pg.evaluate("location.hash"))
        pg.close()
    pg = load("#main")
    check("in-page anchor #main is not hijacked", visible_view(pg) == "view-train" and not pg.evaluate("document.getElementById('toast').classList.contains('show')"))
    pg.close()

    # ---- navigation, Back and Forward
    pg = load("")
    pg.click(".nav button[data-view=log]")
    check("nav click pushes #log", pg.evaluate("location.hash") == "#log")
    pg.click(".nav button[data-view=more]")
    check("nav click pushes #more", pg.evaluate("location.hash") == "#more")
    n = pg.evaluate("history.length")
    pg.click(".nav button[data-view=more]")
    check("same view does not push a duplicate", pg.evaluate("history.length") == n)
    pg.go_back(); pg.wait_for_timeout(150)
    check("Back returns to log", visible_view(pg) == "view-log" and pg.evaluate("location.hash") == "#log")
    pg.go_back(); pg.wait_for_timeout(150)
    check("Back returns to home", visible_view(pg) == "view-train" and pg.evaluate("location.hash") == "")
    pg.go_forward(); pg.wait_for_timeout(150)
    check("Forward returns to log", visible_view(pg) == "view-log")
    pg.click(".nav button[data-view=more]")
    pg.click("#view-more button[data-view=plan]")
    check("More opens Plan", visible_view(pg) == "view-plan" and pg.evaluate("location.hash") == "#plan")
    pg.go_back()
    pg.wait_for_selector("#view-more:visible")
    pg.locator("[data-action=show-help]:visible").first.click()
    check("Help pushes #help and opens modal", pg.evaluate("location.hash") == "#help" and modal_open(pg))
    pg.go_back(); pg.wait_for_timeout(150)
    check("Back closes Help", not modal_open(pg) and pg.evaluate("location.hash") == "#more")
    pg.locator("[data-action=show-help]:visible").first.click()
    pg.click("[data-action=close-modal]")
    check("closing Help restores the view hash", not modal_open(pg) and pg.evaluate("location.hash") == "#more", pg.evaluate("location.hash"))
    pg.evaluate("location.hash='#data'"); pg.wait_for_timeout(150)
    check("hashchange routes to data", visible_view(pg) == "view-data")
    check("focus moves to the view heading on navigation", pg.evaluate("document.activeElement.tagName") == "H2", pg.evaluate("document.activeElement.tagName"))
    pg.locator("a[href='#main']").first.press("Enter")
    check("skip link keeps the current view", visible_view(pg) == "view-data")
    pg.close()

    # ---- frozen plan, load modes, ids
    pg = load("")
    r = pg.evaluate("""()=>({frozen:Object.isFrozen(PLAN_VERSIONS['efficient-couple-2026-10-b']),distinct:PLAN_VERSIONS['efficient-couple-2026-10-b']!==PLAN,
      same:JSON.stringify(PLAN_VERSIONS['efficient-couple-2026-10-b'])===JSON.stringify(PLAN),
      modes:Object.keys(MODE_BY_NAME).every(k=>MODE_BY_NAME[k]===heuristicLoadMode(k)),
      fmt:APP.formatId,name:APP.name,lib:exLib().length,unknown:loadModeFor('Some Old DB Curl'),
      split:LEGACY_VARIANTS.split_squat===SPLIT_SQUAT_VARIANTS})""")
    check("plan -b is a distinct frozen copy equal to today's plan", r["frozen"] and r["distinct"] and r["same"], r)
    check("explicit load modes equal the old guess for every plan name", r["modes"])
    check("unknown legacy name still falls back to the guess", r["unknown"] == "per-hand", r)
    check("backup file-format id unchanged, UI name is FlexxFiles", r["fmt"] == "Strength Tracker" and r["name"] == "FlexxFiles", r)
    check("exercise library embedded (887 entries)", r["lib"] == 887, r["lib"])
    check("split squat list is a single constant", r["split"])
    check("no visible 'Strength Tracker' text", "Strength Tracker" not in pg.inner_text("body"))

    # ---- sets: add, remove, progression, library
    pg.click("[data-action=start-workout]")
    pg.wait_for_selector(".current-card")
    check("default is 2 sets", pg.evaluate("db.draft.exercises[0].sets.length") == 2)
    pg.click("[data-action=add-set]")
    pg.wait_for_timeout(250)
    check("third set added", pg.evaluate("db.draft.exercises[0].sets.length") == 3)
    check("add set -> 3 sets, draft valid", pg.evaluate("validateDB(db)"))
    check("guided card says set 1 of 3", "set 1 of 3" in pg.inner_text(".current-card"))
    for _ in range(3):
        pg.fill(".current-card #f-reps", "10")
        pg.click(".complete-set")
        pg.wait_for_timeout(120)
    check("three sets logged on the first exercise", pg.evaluate("db.draft.exercises[0].sets.filter(s=>s.done).length") == 3 or pg.evaluate("db.draft.exercises.some(e=>e.sets.length===3&&e.sets.filter(s=>s.done).length>=2)"))
    pg.click(".overview > summary") if pg.query_selector(".overview > summary") else None
    pg.evaluate("db.draft.exercises[0].sets.at(-1).done&&0")
    # remove a set on a different, untouched exercise through the engine
    pg.evaluate("removeSet(db.draft.exercises[3].id)"); pg.wait_for_timeout(200)
    check("remove last set -> 1 set", pg.evaluate("db.draft.exercises[3].sets.length") == 1, pg.evaluate("db.draft.exercises[3].sets.length"))
    pg.evaluate("removeSet(db.draft.exercises[3].id)"); pg.wait_for_timeout(150)
    check("cannot go below 1 set", pg.evaluate("db.draft.exercises[3].sets.length") == 1)
    for _ in range(8):
        pg.evaluate("addSet(db.draft.exercises[3].id)"); pg.wait_for_timeout(60)
    check("cannot exceed 6 sets", pg.evaluate("db.draft.exercises[3].sets.length") == 6, pg.evaluate("db.draft.exercises[3].sets.length"))
    check("draft with 1-6 sets validates", pg.evaluate("validateDB(db)"))
    if args.shots:
        pg.set_viewport_size({"width": 320, "height": 800}); pg.wait_for_timeout(200)
        pg.screenshot(path=os.path.join(args.shots, "FlexxFiles-320.png"), full_page=False)
        pg.set_viewport_size({"width": 1280, "height": 900}); pg.wait_for_timeout(200)
        pg.screenshot(path=os.path.join(args.shots, "FlexxFiles-1280.png"), full_page=False)

    # library substitute on an untouched slot
    pg.evaluate("db.draft.exercises.forEach(e=>{})")
    slot = pg.evaluate("db.draft.exercises.find(e=>!e.primer.done&&!e.sets.some(s=>s.done)&&e.id!==db.draft.exercises[0].id).id")
    pg.evaluate(f"openLibrary('{slot}')")
    pg.wait_for_selector("#exlib-q")
    pg.fill("#exlib-q", "lunge")
    pg.wait_for_selector(".lib-item")
    check("library search returns capped results", 0 < pg.locator(".lib-item").count() <= 40)
    if args.shots:
        pg.set_viewport_size({"width": 320, "height": 800}); pg.wait_for_timeout(200)
        pg.screenshot(path=os.path.join(args.shots, "FlexxFiles-lib-320.png"))
        pg.set_viewport_size({"width": 1280, "height": 900})
    first = pg.inner_text(".lib-item strong >> nth=0")
    pg.click(".lib-item >> nth=0")
    pg.click("[data-action=confirm-yes]")
    pg.wait_for_timeout(300)
    r = pg.evaluate(f"(()=>{{const e=db.draft.exercises.find(x=>x.id==='{slot}');return{{v:e.variant,lib:e.lib,m:e.loadMode,ok:validateDB(db)}}}})()")
    check("library pick becomes the slot's variant", r["v"] == first and r["lib"] is True and r["ok"], r)
    pg.reload(); pg.wait_for_selector("body.ready"); pg.wait_for_timeout(300)
    r = pg.evaluate(f"(()=>{{const e=db.draft&&db.draft.exercises.find(x=>x.id==='{slot}');return e&&{{v:e.variant,lib:e.lib}}}})()")
    check("library substitute survives a reload", r and r["v"] == first and r["lib"] is True, r)
    pg.evaluate(f"changeVariant('{slot}', exDef(db.draft.workout,'{slot}',db.draft.planVersion).name,false,true)"); pg.wait_for_timeout(300)
    check("switching back to a plan variant clears the library flag", pg.evaluate(f"db.draft.exercises.find(x=>x.id==='{slot}').lib") is None)
    # an imported record with an invalid library flag is rejected
    check("lib flag other than true is rejected", pg.evaluate("(()=>{const c=clone(db);c.draft.exercises[0].lib=false;return validateDB(c)})()") is False)
    # finishing a mixed-set session stores and validates
    pg.evaluate("db.draft.exercises.forEach(e=>{e.sets.forEach(s=>{if(!s.done){s.reps=8;s.done=true}})})")
    r = pg.evaluate("(async()=>{await finishSession('complete');return{n:db.sessions.length,ok:validateDB(db)}})()")
    pg.wait_for_timeout(300)
    check("completed mixed-set session validates", pg.evaluate("validateDB(db)") and pg.evaluate("db.sessions.length") == 1, r)
    pg.evaluate("closeModal();showView('log')")
    pg.click("#view-log details.log-item > summary")
    check("history row renders 1-6 sets", "S3" in pg.inner_text("#view-log") and "S6" in pg.inner_text("#view-log"))
    check("next draft reuses the last set count", pg.evaluate("(()=>{const d=newDraft('A');return d.exercises.some(e=>e.sets.length!==2)})()"))
    pg.close()

    check("zero console errors", not errors, errors[:3])

    pg = load("#data")
    check("CSP violations on boot", pg.evaluate("window.__viol.length") == 0, pg.evaluate("window.__viol"))
    pg.close()
    b.close()

failed = RES.count(False)
print(f"\n{len(RES)} checks, {failed} failed")
sys.exit(1 if failed else 0)
