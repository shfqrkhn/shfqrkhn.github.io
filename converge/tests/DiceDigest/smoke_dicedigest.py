"""Smoke for DiceDigest 14.7.0: the game picker and the per-game score pad, on the built page at phone width."""
import pathlib
import tempfile
from playwright.sync_api import sync_playwright

here = pathlib.Path(__file__).resolve().parent
url = (here.parents[2] / "site/games/dicedigest-board-game-guides/index.html").as_uri()
errors = []
with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    pg = ctx.new_page()
    pg.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errors.append("pageerror:" + str(e)))
    pg.goto(url)
    pg.wait_for_selector("details.picker")
    pg.click("details.picker summary")
    total = pg.locator(".pick-list li").count()
    print("picker, all:", total)
    assert total == 18, total
    pg.select_option("#pk-p", "2")
    two = pg.locator(".pick-list li").count()
    pg.select_option("#pk-t", "30")
    two30 = pg.locator(".pick-list li").count()
    print("2 players:", two, "and 30 min or less:", two30)
    assert 0 < two30 <= two <= total
    pg.select_option("#pk-p", "10")
    pg.select_option("#pk-t", "20")
    pg.select_option("#pk-w", "heavy")
    status = pg.locator("details.picker [role=status]").inner_text()
    print("narrow:", status)
    pg.select_option("#pk-p", "")
    pg.select_option("#pk-t", "")
    pg.select_option("#pk-w", "")
    pg.click("text=Pick one for me")
    pick = pg.locator(".pick-one button").inner_text()
    print("picked:", pick)
    pg.click(".pick-one button")
    pg.wait_for_selector("#ch-score .pad")
    assert "#game/" in pg.url, pg.url
    pad = pg.locator(".pad")
    names = pad.locator("thead input").count()
    print("pad players:", names)
    assert names >= 2
    cells = pad.locator("tbody td input")
    cells.nth(0).fill("7")
    cells.nth(1).fill("3")
    pad.locator("text=Add row").click()
    pad.locator("tbody tr").nth(1).locator("td input").nth(1).fill("9")
    st = pad.locator("[role=status]:not(#tallyMsg)").inner_text()
    print("status:", st)
    assert st == "Leading: Player 2 with 12.", st
    pg.reload()
    pg.wait_for_selector(".pad")
    st2 = pg.locator(".pad [role=status]:not(#tallyMsg)").inner_text()
    print("after reload:", st2)
    assert st2 == st
    over = pg.evaluate("document.documentElement.scrollWidth - innerWidth")
    print("overflow:", over)
    assert over <= 0, over
    pg.locator(".pad").screenshot(path=str(pathlib.Path(tempfile.gettempdir()) / "dicedigest-scorepad.png"))
    browser.close()
print("errors:", errors)
assert not errors
print("OK")
