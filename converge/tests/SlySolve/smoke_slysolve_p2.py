"""SlySolve P2 rows: difficulty presets, copy puzzle link (clipboard and fallback), best-results history. Runs on the built site."""
import re, sys, pathlib
from playwright.sync_api import sync_playwright

page = pathlib.Path(__file__).resolve().parents[3] / "site/games/dicedigest-board-game-guides/index.html"
url = page.as_uri()
ok, errors = [], []
def check(name, cond):
    ok.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name)

def solve(pg, n):
    for _ in range(80):
        if "Solved in" in pg.locator("#msg").inner_text(): return True
        pg.click("#hint"); m = re.search(r"row (\d+), column (\d+)", pg.locator("#msg").inner_text())
        if not m: return False
        pg.locator(".cell").nth((int(m.group(1)) - 1) * n + int(m.group(2)) - 1).click()
    return False

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 390, "height": 844})
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    pg.goto(url + "#lights/5/p2seed"); pg.wait_for_selector(".cell")
    check("medium pressed at 5", pg.get_attribute("#lvl-medium", "aria-pressed") == "true")
    pg.click("#lvl-easy"); check("easy gives 3 by 3", pg.locator(".cell").count() == 9)
    check("easy pressed", pg.get_attribute("#lvl-easy", "aria-pressed") == "true")
    check("hash follows", pg.evaluate("location.hash") == "#lights/3/p2seed")
    pg.click("#lvl-hard"); check("hard gives 7 by 7", pg.locator(".cell").count() == 49)
    pg.select_option("#family", "dials"); pg.click("#lvl-hard"); check("dials hard is 6", pg.locator(".cell").count() == 36)
    pg.click("#lvl-easy")
    check("solve dials 3", solve(pg, 3))
    pg.select_option("#family", "lights"); pg.click("#lvl-easy")
    check("solve lights 3", solve(pg, 3))
    pg.click("#restart"); pg.click(".cell >> nth=0"); pg.click(".cell >> nth=0"); check("solve again longer", solve(pg, 3))
    pg.click("#hist summary")
    rows = pg.locator("#histBody tr").all_inner_texts(); print(rows)
    check("history has 2 rows", len(rows) == 2)
    check("lights first, 2 solved", rows and rows[0].startswith("Lights") and "\t2\t" in rows[0])
    best = int(rows[0].split("\t")[-1]); par = int(re.search(r"Par (\d+)", pg.locator("#par").inner_text()).group(1))
    check("best is par, not the longer run", best == par)
    # Chromium may allow clipboard writes on file URLs. Exercise both outcomes explicitly.
    pg.evaluate("Object.defineProperty(navigator, 'clipboard',{value:{writeText:async s=>{window.copied=s}}})")
    pg.click("#copyLink")
    check("clipboard received route", pg.evaluate("window.copied?.endsWith('#lights/3/p2seed')"))
    pg.evaluate("()=>{navigator.clipboard.writeText=async()=>{throw Error('blocked')}}")

    pg.click("#copyLink")
    check("fallback box shown", pg.is_visible("#linkOut"))
    v = pg.input_value("#linkOut"); check("link ends with route", v.endswith("#lights/3/p2seed"))
    pg2 = ctx.new_page(); pg2.goto(v); pg2.wait_for_selector(".cell")
    check("link opens the same puzzle", pg2.locator(".cell").count() == 9 and pg2.input_value("#seed") == "p2seed")
    pg.screenshot(path=str(pathlib.Path(__file__).with_name("slysolve-p2.png")), full_page=True)
    b.close()
check("no page errors", not errors); print(errors)
n = sum(1 for _, c in ok if c); print(f"{n}/{len(ok)} PASS"); sys.exit(0 if n == len(ok) else 1)
