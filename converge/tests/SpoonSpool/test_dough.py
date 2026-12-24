"""Dough calculator: baker's percentages turned into grams. Runs on the source page as the build would ship it."""
import pathlib, sys
from playwright.sync_api import sync_playwright, expect

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from _serve import expanded_copy  # noqa: E402

page_path = pathlib.Path(expanded_copy(str(next((pathlib.Path(__file__).resolve().parents[3] / "sources/apps").glob("*-SpoonSpool-v*.html")))))

errors = []
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 320, "height": 720})
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.set_default_timeout(20000)
    pg.goto(page_path.as_uri())
    if pg.locator("#help[open]").count():
        pg.keyboard.press("Escape")
    pg.locator("#dough summary").click()
    out = pg.locator("#dough-out")
    # 4 x 250 g at 65% water, 2.8% salt, 0.4% yeast: flour = 1000 / 1.682
    for text in ("Flour 595 g", "Water 386 g", "Salt 16.6 g", "Yeast 2.4 g"):
        expect(out).to_contain_text(text)
    pg.locator("#dough-n").fill("2")
    pg.locator("#dough-water").fill("70")
    expect(out).to_contain_text("Flour 289 g")  # 500 / 1.732
    expect(out).to_contain_text("Water 202 g")
    pg.locator("#dough-n").fill("")
    expect(out).to_contain_text("Enter")
    assert not pg.evaluate("document.documentElement.scrollWidth > innerWidth"), "sideways scroll at 320"
    b.close()
assert not errors, errors
print("dough calculator OK")
