"""Phase 10 StepSleuth 1.3.0: miles/km toggle, day total, stride or height personalisation.
Chromium against the BUILT page (site/apps/flexxfiles-workout-log/stepsleuth/index.html), external requests blocked.
Usage: python test_p10_stepsleuth.py   (build first). Synthetic data only."""
import sys, os, glob, json, math
from playwright.sync_api import expect, sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
PAGE = [os.environ["P10_PAGE"]] if os.environ.get("P10_PAGE") else glob.glob(os.path.join(ROOT, "site", "apps", "flexxfiles-workout-log", "stepsleuth", "index.html"))
assert PAGE, "build the site first"
URL = "file:///" + PAGE[0].replace("\\", "/")
res = []


def check(name, ok, info=""):
    res.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + (" | " + str(info) if info else ""), flush=True)


def ls(pg, k): return pg.evaluate("k=>localStorage.getItem(k)", k)


def OPEN(pg): pg.evaluate("document.getElementById('prefs').open=true")


def to_result(pg):
    pg.select_option("#activity", "running")
    pg.click("#btn-next"); pg.click("#btn-next")


def run(b, w, h):
    tag = "%dx%d " % (w, h)
    ctx = b.new_context(viewport={"width": w, "height": h})
    ctx.route("http**", lambda r: r.abort())
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_timeout(400)
    check(tag + "fresh load no stored keys", ls(pg, "stepsleuth.prefs.v1") is None and ls(pg, "stepsleuth.day.v1") is None)

    # --- row 1: miles and km
    a = pg.evaluate("[convertDistance(1,'mi','km'),convertDistance(1.609344,'km','mi'),convertDistance(750,'m','km'),convertDistance('x','km','mi')]")
    check(tag + "1 mile is 1.609344 km and back exactly", a[0] == 1.609344 and a[1] == 1 and a[2] == 0.75 and math.isnan(a[3]), a)
    to_result(pg)
    km_steps = pg.inner_text("#stepsResult"); km_speed = pg.inner_text("#speedResult")
    OPEN(pg); pg.click("#unit-mi"); pg.wait_for_timeout(150)
    check(tag + "unit toggle pressed state", pg.get_attribute("#unit-mi", "aria-pressed") == "true" and pg.get_attribute("#unit-km", "aria-pressed") == "false")
    check(tag + "distance shown in miles", pg.input_value("#distance") == "3.1069" and "(mi)" in pg.inner_text("#distance-label-text"), pg.input_value("#distance"))
    check(tag + "steps unchanged by unit, speed in mph", pg.inner_text("#stepsResult") == km_steps and "mph" in pg.inner_text("#speed-label")
          and pg.inner_text("#speedResult") != km_speed, (pg.inner_text("#stepsResult"), pg.inner_text("#speedResult")))
    pg.click("#unit-km"); pg.wait_for_timeout(150)
    check(tag + "back to km does not compound rounding", pg.input_value("#distance") == "5" and pg.inner_text("#speedResult") == km_speed, pg.input_value("#distance"))
    pg.click("#unit-mi"); pg.wait_for_timeout(100); pg.click("#unit-km"); pg.click("#unit-mi"); pg.click("#unit-km"); pg.wait_for_timeout(100)
    check(tag + "repeated toggles stay at 5", pg.input_value("#distance") == "5")
    pg.click("#unit-mi")
    pg.reload(); pg.wait_for_timeout(400)
    check(tag + "unit preference kept on reload", json.loads(ls(pg, "stepsleuth.prefs.v1"))["unit"] == "mi" and pg.get_attribute("#unit-mi", "aria-pressed") == "true")
    OPEN(pg); pg.click("#unit-km")

    # --- row 3: stride
    to_result(pg)
    check(tag + "no stride line by default", pg.locator("#stride-dist").is_hidden() and pg.locator("#stride-steps").is_hidden())
    st = pg.evaluate("[distanceForSteps(1000,0.75),distanceForSteps(1000,0),distanceForSteps(1000,-1),distanceForSteps(1000,null),stepsForDistance(750,0.75),strideFromHeight(180),strideFromHeight(10)]")
    check(tag + "1000 steps at 0.75 m is 750 m; bad strides rejected", st[0] == 750 and all(math.isnan(x) for x in st[1:4]) and st[4] == 1000 and abs(st[5] - 0.747) < 1e-9 and math.isnan(st[6]), st)
    pg.click("#rail-1"); OPEN(pg)
    before = ls(pg, "stepsleuth.prefs.v1")
    pg.fill("#stride", "3"); pg.click("#btn-prefs-save")
    check(tag + "invalid stride shows error and keeps saved state", pg.inner_text("#prefs-err") != "" and ls(pg, "stepsleuth.prefs.v1") == before, pg.inner_text("#prefs-err"))
    pg.fill("#stride", "0"); pg.click("#btn-prefs-save")
    check(tag + "zero stride rejected", pg.inner_text("#prefs-err") != "" and ls(pg, "stepsleuth.prefs.v1") == before)
    pg.fill("#stride", ""); pg.fill("#height", "20"); pg.click("#btn-prefs-save")
    check(tag + "invalid height rejected", pg.inner_text("#prefs-err") != "" and ls(pg, "stepsleuth.prefs.v1") == before)
    pg.fill("#height", "180"); pg.click("#btn-prefs-save")
    sv = json.loads(ls(pg, "stepsleuth.prefs.v1"))
    check(tag + "stride from height saved", abs(sv["strideM"] - 0.747) < 1e-9 and sv["heightCm"] == 180 and pg.input_value("#stride") == "0.747", sv)
    pg.fill("#stride", "0,75"); pg.click("#btn-prefs-save")
    check(tag + "own stride with comma saved", json.loads(ls(pg, "stepsleuth.prefs.v1"))["strideM"] == 0.75)
    pg.click("#rail-3")
    d = pg.inner_text("#stride-dist"); s2 = pg.inner_text("#stride-steps")
    check(tag + "distance and steps at stride shown", "0.75" in d and "km" in d and "steps" in s2, (d, s2))
    check(tag + "stride line announced politely", pg.get_attribute("#result", "aria-live") == "polite")
    OPEN(pg); pg.click("#btn-prefs-clear")
    check(tag + "clear removes stride line", pg.locator("#stride-dist").is_hidden() and json.loads(ls(pg, "stepsleuth.prefs.v1"))["strideM"] is None)

    # --- row 2: day total
    pg.click("#rail-3") if pg.locator("#rail-3").is_visible() else None
    check(tag + "day list starts empty", "Nothing added" in pg.inner_text("#day-total"))
    pg.click("#btn-add-day")
    pg.click("#rail-1")
    pg.select_option("#activity", "walking_brisk") if pg.locator("#activity option[value=walking_brisk]").count() else pg.select_option("#activity", "aerobics_low")
    pg.click("#rail-2"); pg.click("#btn-next")
    pg.click("#btn-add-day")
    check(tag + "two activities counted once each", pg.locator("#day-list li").count() == 2 and "(2 added)" in pg.inner_text("#day-total"), pg.inner_text("#day-total"))
    total = pg.evaluate("dayTotal(Plus.entries, localDateString())")
    sums = pg.evaluate("Plus.entries.reduce((a,e)=>a+e.steps,0)")
    check(tag + "total equals sum of entries", total == sums and total > 0, (total, sums))
    pg.reload(); pg.wait_for_timeout(400)
    check(tag + "day list survives reload", pg.locator("#day-list li").count() == 2)
    pg.locator("#day-list button").first.click()
    expect(pg.locator("#day-list li")).to_have_count(1)  # the row fades out first
    check(tag + "removed entry leaves the total", pg.locator("#day-list li").count() == 1 and "(1 added)" in pg.inner_text("#day-total"))
    check(tag + "focus lands on a control after remove", pg.evaluate("document.activeElement && document.activeElement.id!=='' || document.activeElement.tagName==='BUTTON'"))
    day = json.loads(ls(pg, "stepsleuth.day.v1"))
    ent = day["entries"][0]
    dup = {"v": 1, "entries": [ent, dict(ent), dict(ent, id="other-1", steps=100), dict(ent, id="old-1", date="2001-01-01"), {"id": "<b>", "date": "x"}]}
    pg.evaluate("v=>localStorage.setItem('stepsleuth.day.v1',v)", json.dumps(dup))
    pg.reload(); pg.wait_for_timeout(400)
    check(tag + "duplicate ids, old days and junk entries ignored", pg.evaluate("dayTotal(Plus.entries, localDateString())") == ent["steps"] + 100 and pg.locator("#day-list li").count() == 2,
          pg.inner_text("#day-total"))
    pg.click("#btn-day-clear")
    check(tag + "clear today", pg.locator("#day-list li").count() == 0)

    # --- old state and corrupt data
    pg.evaluate("localStorage.setItem('stepsleuth.prefs.v1','{oops'); localStorage.setItem('stepsleuth.day.v1','[1]')")
    pg.reload(); pg.wait_for_timeout(400)
    pg.evaluate("document.getElementById('prefs').open=true")
    pg.fill("#stride", "0.8"); pg.click("#btn-prefs-save")
    check(tag + "corrupt saved data is left untouched with a note", ls(pg, "stepsleuth.prefs.v1") == "{oops" and ls(pg, "stepsleuth.day.v1") == "[1]" and pg.inner_text("#prefs-status") != "")
    pg.evaluate("localStorage.removeItem('stepsleuth.prefs.v1'); localStorage.removeItem('stepsleuth.day.v1')")

    # --- French and layout and keyboard
    pg.reload(); pg.wait_for_timeout(300)
    pg.click("#lang-fr"); pg.wait_for_timeout(150)
    check(tag + "French labels for new controls", pg.inner_text("#prefs-sum") == "Mes réglages" and pg.inner_text("#day-title") == "Aujourd'hui")
    pg.click("#lang-en")
    check(tag + "no horizontal overflow", pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
    small = pg.evaluate("[...document.querySelectorAll('#prefs button,#unit-group button,#btn-add-day,#btn-prefs-save')].filter(e=>e.offsetParent&&e.getBoundingClientRect().height<43.5).map(e=>e.id)")
    check(tag + "targets at least 44px", not small, small)
    pg.keyboard.press("Tab"); pg.keyboard.press("Shift+Tab")
    check(tag + "no page errors", not errs, errs)
    ctx.close()


if __name__ == "__main__":
    with sync_playwright() as p:
        b = p.chromium.launch()
        for w, h in ((390, 844), (1280, 800)):
            run(b, w, h)
        b.close()
    print("%d/%d PASS" % (sum(res), len(res)))
    sys.exit(0 if all(res) else 1)
