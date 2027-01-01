"""Smoke for ChartChomp 1.7.0 chart options: trend line and projection, log scale, bar and step styles,
SVG export, export of all datasets (and import of that file), and reading a large CSV with progress and Cancel.
Runs on the built page at phone width."""
import json, pathlib, sys, tempfile, xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright

here = pathlib.Path(__file__).resolve().parent
url = next((here.parents[2] / "site").glob("tools/trimtuck-tools/chartchomp/index.html")).as_uri()
if "--src" in sys.argv:  # quick check of the source page before a build
    url = next((here.parents[2] / "sources" / "apps").glob("APPS-TOOL-ChartChomp-*.html")).as_uri()
rows = ["date,weight_kg,steps"] + [f"2026-01-{d:02d},{80 - 0.1*d:.1f},{8000 + 100*d}" for d in range(1, 29)]
CSV = "\n".join(rows) + "\n"
errors, results = [], []

def ok(name, cond, info=""):
    results.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name, info)

def poll(pg, js, tries=100):
    for _ in range(tries):
        v = pg.evaluate(js)
        if v:
            return v
        pg.wait_for_timeout(100)
    return None

with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, accept_downloads=True)
    pg = ctx.new_page()
    pg.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errors.append("pageerror:" + str(e)))
    pg.goto(url)

    # Large CSV: progress shows and Cancel stops the read.
    pg.locator("button", has_text="Import CSV").first.click()
    pg.wait_for_selector("[data-drop=csv]")
    big = "date,value\n" + "".join(f"2026-01-01T00:{i%60:02d}:00Z,{i}\n" for i in range(700000))
    pg.evaluate("""t=>{window.__bigF=new File([t],'big.csv',{type:'text/csv'});}""", big)
    pg.evaluate("""()=>{const dt=new DataTransfer();dt.items.add(window.__bigF);const z=document.querySelector('[data-drop=csv]');
      z.dispatchEvent(new DragEvent('drop',{bubbles:true,cancelable:true,dataTransfer:dt}));}""")
    seen = poll(pg, "document.querySelector('#csv-prog')?document.querySelector('#csv-prog').textContent:''", 50)
    ok("large file shows progress", seen and "Reading the file" in seen, seen)
    if seen:
        pg.click("#csv-cancel")
        msg = poll(pg, "document.body.innerText.includes('Reading was cancelled')?'y':''", 100)
        ok("cancel stops the read", msg)
        ok("no mapping after cancel", pg.locator("#import-unit").count() == 0)

    # Small CSV import with an extra column.
    pg.click("text=Paste CSV text instead")
    pg.fill("#csv-paste", CSV)
    pg.click("#csv-paste-go")
    pg.wait_for_selector("#import-more label")
    if not pg.locator("#import-unit").input_value():
        pg.fill("#import-unit", "kg")
    pg.check("#import-more input[type=checkbox]")
    pg.fill("[aria-label='Unit for steps']", "steps")
    pg.locator("button", has_text="Import").last.click()
    imp = poll(pg, "window.__tsImp||null")
    ok("import done", imp and imp["n"] == 56, imp)
    pg.wait_for_timeout(600)
    pg.locator(".ts-rb", has_text="ALL").first.click()
    pg.wait_for_selector("#cc-trend")

    # Trend line and projection.
    pg.check("#cc-trend")
    out = pg.locator("#cc-trend-out").inner_text()
    ok("trend slope per week", "+700.00" in out and "per week" in out, out)  # main metric is steps, +100 a day
    pg.fill("#cc-proj-date", "2026-02-28")
    proj = pg.locator("#cc-proj-out").inner_text()
    ok("projection value", "13,950" in proj, proj)  # 2026-02-28 noon is 58.5 days after the first point
    ok("trend series drawn", pg.evaluate("[...document.querySelectorAll('.u-legend th, .u-series')].some(e=>e.textContent.includes('Trend'))"))

    # Log scale, styles.
    ok("log enabled for positive data", not pg.locator("#cc-log").is_disabled())
    pg.check("#cc-log")
    pg.select_option("#cc-style", "bars")
    pg.wait_for_timeout(300)
    pg.select_option("#cc-style", "step")
    pg.wait_for_timeout(300)
    saved = json.loads(pg.evaluate("localStorage.getItem('cc.view.v1')"))
    ok("options saved", saved["trend"] and saved["log"] and saved["style"] == "step", saved)
    print("y2 options:", pg.locator("#cc-y2 option").all_inner_texts() if pg.locator("#cc-y2").count() else None)
    has_y2 = pg.locator("#cc-y2").count() > 0
    ok("second axis offered", has_y2)
    if has_y2:
        pg.select_option("#cc-y2", "weight")
        pg.wait_for_timeout(300)
        ok("second axis drawn", pg.evaluate("[...document.querySelectorAll('.u-series')].some(e=>e.textContent.includes('weight'))"))
    pg.screenshot(path=str(pathlib.Path(tempfile.gettempdir()) / "chartchomp-p2.png"), full_page=False)

    # SVG export.
    if pg.locator("#cc-svg").is_hidden():
        pg.locator("button", has_text="Menu").first.click()
    with pg.expect_download() as d:
        pg.click("#cc-svg")
    svg = pathlib.Path(d.value.path()).read_text(encoding="utf-8")
    root = ET.fromstring(svg)
    ok("svg parses", root.tag.endswith("svg"))
    ok("svg has lines", svg.count("<polyline") >= 2, svg.count("<polyline"))
    ok("svg name", d.value.suggested_filename.endswith("_chart.svg"), d.value.suggested_filename)

    # Export all datasets, then import that file into a fresh profile.
    with pg.expect_download() as d2:
        pg.click("#cc-all")
    allj = json.loads(pathlib.Path(d2.value.path()).read_text(encoding="utf-8"))
    ok("all-datasets file", allj.get("kind") == "all-datasets" and len(allj["packages"]) == 1 and len(allj["packages"][0]["points"]) == 56)
    path = d2.value.path()
    ctx2 = browser.new_context(viewport={"width": 390, "height": 844})
    p2 = ctx2.new_page()
    p2.on("pageerror", lambda e: errors.append("pageerror2:" + str(e)))
    p2.goto(url)
    p2.wait_for_timeout(500)
    inp = p2.locator("input[type=file][accept*=json]")
    ok("json import input present", inp.count() > 0)
    if inp.count():
        inp.first.set_input_files(str(path))
        n = poll(p2, "document.body.innerText.includes('Imported 1 datasets')?'y':''")
        ok("all-datasets import", n)
    # A bad package inside is refused with nothing imported.
    bad = dict(allj); bad["packages"] = allj["packages"] + [{"dataset": {"id": "x"}, "points": []}]
    bp = pathlib.Path(path).with_name("bad.json"); bp.write_text(json.dumps(bad), encoding="utf-8")
    if inp.count():
        inp.first.set_input_files(str(bp))
        m = poll(p2, "document.body.innerText.includes('Dataset 2 of 2')?'y':''")
        ok("bad package refused", m)

    over = pg.evaluate("document.documentElement.scrollWidth-innerWidth")
    ok("no overflow", over <= 0, over)
    ok("no errors", not errors, errors)
    browser.close()
fails = [n for n, c in results if not c]
print(f"{len(results)-len(fails)}/{len(results)} PASS")
raise SystemExit(1 if fails else 0)
