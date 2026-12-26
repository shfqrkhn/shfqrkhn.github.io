import re, sys, pathlib
from playwright.sync_api import sync_playwright

page_path = pathlib.Path(__file__).resolve().parents[3] / "site/games/dicedigest-board-game-guides/index.html"
url = page_path.as_uri()
errors = []
with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    pg = ctx.new_page()
    pg.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errors.append("pageerror:" + str(e)))
    pg.goto(url + "#puzzles")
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
    assert "Solved in par" in final, final          # the hint chain takes exactly par presses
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
    # Puzzle list holds every family; links from version 1.1 and saves in schema 1 still open Lights
    print("families:", pg.locator("#family option").all_inner_texts())
    assert pg.locator("#family option").count() >= 1
    pg.goto(url + "#puzzle/4/abc")
    pg.wait_for_selector(".board[data-n='4']")
    print("legacy link hash:", pg.evaluate("location.hash"))
    assert pg.evaluate("location.hash") == "#lights/4/abc"
    pg.evaluate("""localStorage.setItem('omn.games.slysolve-puzzle-parlour.v1', JSON.stringify({schema: 1, game: {seed: 'old-save', size: 3, log: [4], won: false}, solved: [{seed: 'x', size: 5, moves: 9, at: 1}]}))""")
    pg.goto("about:blank")  # a full load, so the page reads the planted save
    pg.goto(url + "#puzzles")
    pg.wait_for_selector(".board[data-n='3']")
    print("schema 1 save:", pg.input_value("#seed"), pg.input_value("#family"), pg.locator("#moves").inner_text(), pg.locator("#solved").inner_text())
    assert pg.input_value("#seed") == "old-save" and pg.locator("#moves").inner_text() == "Moves 1" and pg.locator("#solved").inner_text() == "Solved 1"
    # wait_for_function polls with eval, which the page CSP refuses, so waits use the board's data-n
    # Daily: solving today's puzzle by hints starts a streak and fills one day of the month strip
    def solve_by_hints(n):
        for _ in range(4 * n * n):
            if "Solved in" in pg.locator("#msg").inner_text():
                return
            pg.click("#hint")
            m = re.search(r"row (\d+), column (\d+)", pg.locator("#msg").inner_text())
            assert m, pg.locator("#msg").inner_text()
            pg.locator(".cell").nth((int(m.group(1)) - 1) * n + int(m.group(2)) - 1).click()
        raise AssertionError("not solved by hints")
    pg.goto(url + "#daily/lights")
    pg.wait_for_selector(".board[data-n='5']")
    solve_by_hints(5)
    print("daily:", pg.locator("#streak").inner_text(), "|", pg.locator("#monthH").inner_text(), "|", pg.locator("#par").inner_text())
    assert pg.locator("#streak").inner_text() == "Daily streak 1" and pg.locator("#month li.is-done").count() == 1
    # Dials: the second family deals numbered dials and the hints finish it in par
    pg.select_option("#family", "dials")  # keeps the 5 by 5 size, which Dials offers
    pg.wait_for_selector(".board[data-n='5']")
    print("dials par:", pg.locator("#par").inner_text(), "first cells:", pg.locator(".cell").all_inner_texts()[:4])
    solve_by_hints(5)
    print("dials:", pg.locator("#msg").inner_text())
    assert "Solved in par" in pg.locator("#msg").inner_text()
    pg.select_option("#size", "4"); pg.wait_for_selector(".board[data-n='4']")
    pg.click("#hint"); pg.screenshot(path=str(pathlib.Path(__file__).with_name("slysolve-dials.png")), full_page=True)
    # Mobile width should not overflow horizontally
    overflow = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    print("horizontal overflow px:", overflow)
    browser.close()
print("errors:", errors)
sys.exit(1 if errors else 0)
