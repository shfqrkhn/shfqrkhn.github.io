import re, sys, pathlib
from playwright.sync_api import sync_playwright

page_path = pathlib.Path(__file__).resolve().parents[3] / "site/games/slysolve-puzzle-parlour/index.html"
url = page_path.as_uri()
errors = []
with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    pg = ctx.new_page()
    pg.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errors.append("pageerror:" + str(e)))
    pg.goto(url)
    pg.wait_for_selector(".cell")
    cells = pg.locator(".cell")
    print("cells:", cells.count())
    assert cells.count() == 25, cells.count()
    lit = pg.locator(".cell[aria-pressed=true]").count()
    print("lit at start:", lit)
    # Solve with hints, each time pressing the hinted square.
    steps = 0
    while steps < 40:
        if "Solved in" in pg.locator("#msg").inner_text():
            break
        pg.click("#hint")
        msg = pg.locator("#msg").inner_text()
        m = re.search(r"row (\d+), column (\d+)", msg)
        if not m:
            print("no hint text:", msg)
            break
        r, c = int(m.group(1)), int(m.group(2))
        pg.locator(".cell").nth((r - 1) * 5 + (c - 1)).click()
        steps += 1
    final = pg.locator("#msg").inner_text()
    print("steps:", steps, "final:", final)
    assert "Solved in" in final, final
    assert pg.locator(".cell[aria-pressed=true]").count() == 0
    print("moves text:", pg.locator("#moves").inner_text(), "| solved text:", pg.locator("#solved").inner_text())
    # Persistence across reload
    pg.reload()
    pg.wait_for_selector(".cell")
    print("after reload solved text:", pg.locator("#solved").inner_text())
    # Keyboard: focus first cell, arrow right, Enter toggles
    pg.click("#new")
    pg.locator(".cell").nth(0).focus()
    pg.keyboard.press("ArrowRight")
    focused = pg.evaluate("document.activeElement.getAttribute('data-i')")
    print("focused after ArrowRight:", focused)
    assert focused == "1"
    # Size change
    pg.select_option("#size", "7")
    print("cells at 7:", pg.locator(".cell").count())
    assert pg.locator(".cell").count() == 49
    # Look toggle keeps working
    pg.click("#look")
    print("look:", pg.evaluate("document.documentElement.getAttribute('data-look')"))
    # Mobile width should not overflow horizontally
    overflow = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    print("horizontal overflow px:", overflow)
    browser.close()
print("errors:", errors)
sys.exit(1 if errors else 0)
