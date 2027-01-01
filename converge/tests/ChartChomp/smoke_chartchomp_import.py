"""Smoke for ChartChomp 1.7.0 import: paste CSV text, drop a file, and import extra value columns as their own series.
Runs on the built page at phone width."""
import pathlib
import tempfile
from playwright.sync_api import sync_playwright

here = pathlib.Path(__file__).resolve().parent
url = next((here.parents[2] / "site").glob("tools/trimtuck-tools/chartchomp/index.html")).as_uri()
CSV = "date,weight_kg,steps,mood\n2026-01-01,80.5,9000,ok\n2026-01-02,80.1,,ok\n2026-01-03,79.9,12000,good\n"
errors = []
with sync_playwright() as p:
    browser = p.chromium.launch()
    pg = browser.new_page(viewport={"width": 390, "height": 844})
    pg.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errors.append("pageerror:" + str(e)))
    pg.goto(url)
    pg.locator("button", has_text="Import CSV").first.click()
    pg.wait_for_selector("[data-drop=csv]")

    # Drop: a non-CSV file is refused with a message, a CSV file is read.
    def drop(name, text, mime):
        pg.evaluate("""([n,t,m])=>{const dt=new DataTransfer();dt.items.add(new File([t],n,{type:m}));
          const z=document.querySelector('[data-drop=csv]');
          z.dispatchEvent(new DragEvent('dragover',{bubbles:true,cancelable:true,dataTransfer:dt}));
          z.dispatchEvent(new DragEvent('drop',{bubbles:true,cancelable:true,dataTransfer:dt}));}""", [name, text, mime])
    drop("photo.png", "x", "image/png")
    pg.wait_for_selector("text=That is not a CSV file")
    drop("dropped.csv", CSV, "text/csv")
    pg.wait_for_selector("#import-more")
    print("drop: mapping shown for dropped.csv")

    # Paste: the same text through the paste box.
    pg.click("text=Paste CSV text instead")
    assert pg.locator("#csv-paste-go").is_disabled()
    pg.fill("#csv-paste", CSV)
    pg.click("#csv-paste-go")
    pg.wait_for_selector("text=Pasted data.csv")
    pg.wait_for_selector("#import-more label")
    more = pg.locator("#import-more label").all_inner_texts()
    print("extra columns offered:", more)
    assert [m.strip() for m in more] == ["steps"], more  # weight_kg is the value column; mood is not numeric
    if not pg.locator("#import-unit").input_value():
        pg.fill("#import-unit", "kg")
    pg.check("#import-more input[type=checkbox]")
    # A ticked column without a unit is refused before anything is saved.
    pg.locator("button", has_text="Import").last.click()
    pg.wait_for_selector('text=Type the unit for the column "steps"')
    pg.fill("[aria-label='Unit for steps']", "steps")
    pg.locator("button", has_text="Import").last.click()
    imp = None
    for _ in range(100):  # page CSP blocks wait_for_function; poll instead
        imp = pg.evaluate("window.__tsImp||null")
        if imp:
            break
        pg.wait_for_timeout(100)
    assert imp, "import did not finish"
    print("imported:", imp["name"], imp["n"], "points")
    assert imp["name"] == "Pasted data" and imp["n"] == 5, imp
    pg.wait_for_timeout(500)
    over = pg.evaluate("document.documentElement.scrollWidth-innerWidth")
    pg.screenshot(path=str(pathlib.Path(tempfile.gettempdir()) / "chartchomp-import.png"))
    print("overflow:", over, "errors:", errors)
    assert over <= 0 and not errors
    browser.close()
print("OK")
