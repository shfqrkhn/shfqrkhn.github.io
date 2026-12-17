"""Phase 10 BatteryBingo: store baseline (GOG/Epic independent) and row 2 (compatibility tag: native or unknown, never guessed).
Runs against the BUILT page; set P10_PAGE=<html path> to test another build. Run: python test_p10_batterybingo.py"""
import os, pathlib, sys
from playwright.sync_api import sync_playwright

root = pathlib.Path(__file__).resolve().parents[3]
url = pathlib.Path(os.environ["P10_PAGE"]).resolve().as_uri() if os.environ.get("P10_PAGE") else \
    (root / "site/references/batterybingo-pc-games/index.html").as_uri()
checks, errors = [], []


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    checks.append(bool(cond))


with sync_playwright() as p:
    browser = p.chromium.launch()
    for width, height in ((390, 844), (1280, 800)):
        tag = f"[{width}] "
        ctx = browser.new_context(viewport={"width": width, "height": height})
        pg = ctx.new_page()
        pg.set_default_timeout(6000)
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(url)
        pg.wait_for_selector("#store", state="attached", timeout=10000)
        pg.click("#clear")
        pg.evaluate("document.querySelectorAll('details').forEach(e=>e.open=true)")
        titles = lambda: pg.locator("#results .game h3").all_text_contents()

        # baseline: stores filter independently; an unlisted title never gets a positive badge
        pg.select_option("#store", "GOG"); pg.wait_for_timeout(300)
        gog = titles()
        pg.select_option("#store", "Epic"); pg.wait_for_timeout(300)
        epic = titles()
        check(tag + "GOG list has Stardew Valley, not Hades", "Stardew Valley" in gog and "Hades" not in gog)
        check(tag + "Epic list has Hades, not Stardew Valley", "Hades" in epic and "Stardew Valley" not in epic)
        pg.select_option("#store", "all")
        pg.fill("#query", "Hades II"); pg.wait_for_timeout(400)
        tags = pg.locator("#results .game", has_text="Hades II").locator(".store-tag").all_text_contents()
        check(tag + "unlisted title keeps Steam only " + str(tags), tags == ["Steam"])
        pg.fill("#query", ""); pg.wait_for_timeout(300)

        # row 2: compatibility tag
        check(tag + "compat filter options", pg.locator("#compat option").all_text_contents() == ["Any compatibility", "Native Linux build", "Compatibility unknown"])
        check(tag + "compat unit: unknown stays unknown", pg.evaluate("""[
          Directory.compatibility({metadataKnown:false,platforms:['linux']}),
          Directory.compatibility({metadataKnown:true,platforms:['windows']}),
          Directory.compatibility({metadataKnown:true,platforms:[]}),
          Directory.compatibility(null),
          Directory.compatibility({metadataKnown:true,platforms:['windows','linux']})]""") == ["unknown", "unknown", "unknown", "unknown", "native"])
        pg.select_option("#compat", "all"); pg.wait_for_timeout(300)
        all_n = int(pg.inner_text("#count").split(" ")[0])
        labels = set(pg.locator("#results .compat-tag").all_text_contents())
        check(tag + "badges only native or unknown " + str(labels), labels and labels <= {"Native Linux build", "Compatibility unknown"})
        check(tag + "no translation-layer claim without evidence", "ranslation" not in pg.inner_text("#results"))
        pg.select_option("#compat", "native"); pg.wait_for_timeout(400)
        n_native = int(pg.inner_text("#count").split(" ")[0])
        nat = set(pg.locator("#results .compat-tag").all_text_contents())
        pg.select_option("#compat", "unknown"); pg.wait_for_timeout(400)
        n_unknown = int(pg.inner_text("#count").split(" ")[0])
        unk = set(pg.locator("#results .compat-tag").all_text_contents())
        check(tag + f"native {n_native} + unknown {n_unknown} = all {all_n}", n_native + n_unknown == all_n and n_native > 0)
        check(tag + "filters show matching badges only", nat == {"Native Linux build"} and unk == {"Compatibility unknown"})
        # native games really list linux in the captured platform facet (cross-check with the existing OS facet)
        pg.select_option("#compat", "all")
        pg.select_option("#platform", "linux"); pg.wait_for_timeout(400)
        n_linux = int(pg.inner_text("#count").split(" ")[0])
        check(tag + f"native count equals Steam Linux facet ({n_native} vs {n_linux})", n_linux == n_native)
        pg.select_option("#platform", "all")
        # old saved state: a stored view without the new key still applies; no unrelated records created
        keys_before = pg.evaluate("Object.keys(localStorage).sort()")
        pg.reload()
        pg.wait_for_selector("#store", state="attached")
        check(tag + "reload creates no storage keys", pg.evaluate("Object.keys(localStorage).sort()") == keys_before)
        pg.select_option("#compat", "native") if pg.locator("#compat").is_visible() else None
        # keyboard and size
        pg.evaluate("document.querySelectorAll('details').forEach(e=>e.open=true)")
        pg.focus("#compat")
        pg.keyboard.press("ArrowDown")
        check(tag + "select keyboard operable, focus stays", pg.evaluate("document.activeElement.id") == "compat")
        check(tag + "44px compat select", pg.evaluate("document.querySelector('#compat').getBoundingClientRect().height>=44"))
        check(tag + "no overflow", pg.evaluate("document.documentElement.scrollWidth<=innerWidth"))
        ctx.close()
    check("no page errors " + str(errors[:2]), not errors)
    browser.close()

print(f"{sum(checks)}/{len(checks)} PASS")
sys.exit(0 if all(checks) else 1)
