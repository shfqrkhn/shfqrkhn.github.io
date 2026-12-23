"""Smoke for SpoonSpool 1.6.0: "Copy unticked" copies only ingredients not yet ticked, on the built page at phone width."""
import pathlib
from playwright.sync_api import sync_playwright

here = pathlib.Path(__file__).resolve().parent
url = next((here.parents[2] / "site").glob("*/spoonspool-recipes/index.html")).as_uri()
errors = []
with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    pg = ctx.new_page()
    pg.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errors.append("pageerror:" + str(e)))
    # Capture what the page writes to the clipboard (file:// pages may not get the real clipboard).
    pg.add_init_script("window.__copied=null;try{Object.defineProperty(navigator,'clipboard',{value:{writeText:function(t){window.__copied=t;return Promise.resolve();}},configurable:true});}catch(e){}")
    pg.goto(url)
    pg.wait_for_selector("#index-list a")
    pg.click("#index-list a >> nth=0")
    pg.wait_for_selector("#recipe-view:not([hidden])")
    pg.wait_for_selector("#ing li input[type=checkbox]", state="attached")
    boxes = pg.locator("#ing li input[type=checkbox]")
    total = boxes.count()
    print("ingredients:", total)
    assert total >= 3, total
    pg.click("label[for=ingredient-0]")
    pg.click("label[for=ingredient-1]")
    pg.click("#copy-need")
    pg.wait_for_function("window.__copied!==null")
    txt = pg.evaluate("window.__copied")
    lines = txt.split("\n")
    print("copied header:", lines[0], "| items:", len(lines) - 1)
    assert lines[0].endswith(", still needed"), lines[0]
    assert len(lines) - 1 == total - 2, (len(lines), total)
    for i in range(2, total):
        pg.click(f"label[for=ingredient-{i}]")
    pg.evaluate("window.__copied=null")
    pg.click("#copy-need")
    pg.wait_for_timeout(300)
    assert pg.evaluate("window.__copied") is None
    body = pg.locator("body").inner_text()
    assert "Every ingredient is ticked" in body, "no all-ticked notice"
    pg.click("#copy-list")
    pg.wait_for_function("window.__copied!==null")
    assert len(pg.evaluate("window.__copied").split("\n")) - 1 == total
    over = pg.evaluate("document.documentElement.scrollWidth-innerWidth")
    print("overflow:", over, "errors:", errors)
    assert over <= 0 and not errors
    browser.close()
print("OK")
