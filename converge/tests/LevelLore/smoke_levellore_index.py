"""Smoke for LevelLore 1.4.0: the guide index is built from section[data-guide]. The built page shows one card (no duplicate)
with its as-of line; a copy with a second guide section gains a second card that opens that guide."""
import os, pathlib, sys, tempfile
from playwright.sync_api import sync_playwright

here = pathlib.Path(__file__).resolve().parent
built = next((here.parents[2] / "site").glob("*/levellore-game-guides/index.html"))
html = built.read_text(encoding="utf-8")
extra = ('<section data-guide="second-test" data-title="Second Test Guide" data-blurb="A second guide added as content only." '
         'data-asof="2026-12-16" hidden><p class="gw-all"><a href="#index">All guides</a></p><h2>Second Test Guide</h2></section>\n')
assert html.count('<section data-guide="boonbuilder-hades"') == 1
copy = os.path.join(tempfile.mkdtemp(prefix="lore_"), "index.html")
open(copy, "w", encoding="utf-8").write(html.replace('<section data-guide="boonbuilder-hades"', extra + '<section data-guide="boonbuilder-hades"', 1))
fails, errors = [], []
def ok(c, m):
    print(("PASS " if c else "FAIL ") + m); (None if c else fails.append(m))
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_context(viewport={"width": 390, "height": 844}).new_page()
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(built.as_uri())
    pg.wait_for_selector("#index-list .gw-card")
    ok(pg.locator("#index-list .gw-card").count() == 1, "built page: one card, no duplicate")
    ok("2026-12-10" in pg.locator("#index-list .gw-asof").first.inner_text(), "as-of line shown")
    pg.goto(pathlib.Path(copy).as_uri())
    pg.wait_for_selector("#index-list .gw-card")
    titles = pg.locator("#index-list .gw-card strong").all_inner_texts()
    ok(titles == ["BoonBuilder Hades Guide", "Second Test Guide"], "second guide gets a card: %s" % titles)
    pg.click("text=Second Test Guide")
    pg.wait_for_selector('[data-guide="second-test"]:not([hidden])')
    ok(pg.locator('[data-guide="boonbuilder-hades"]').is_hidden(), "opening it shows only that guide")
    ok(pg.evaluate("document.documentElement.scrollWidth-document.documentElement.clientWidth") <= 0, "no sideways overflow")
    b.close()
ok(not errors, "no page errors %s" % errors[:3])
print("FAILED" if fails else "OK"); sys.exit(1 if fails else 0)
