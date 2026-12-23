"""Smoke for FixtureFortune 1.6.0 What-if results: a changed group match unplays the bracket, a knockout edit unplays
only later matches, a level knockout score needs a shoot-out winner, edits persist and Run works; Restore puts the record back."""
import pathlib, sys, tempfile, time
from playwright.sync_api import sync_playwright

here = pathlib.Path(__file__).resolve().parent
url = next((here.parents[2] / "site").glob("*/fixturefortune-predictions/index.html")).as_uri()
fails, errors = [], []
def ok(c, m):
    print(("PASS " if c else "FAIL ") + m); (None if c else fails.append(m))
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 390, "height": 844})
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("dialog", lambda d: d.accept())
    pg.goto(url)
    pg.wait_for_selector("#wiMatch option", state="attached")
    note = lambda: pg.inner_text("#runNote")
    ok(note().startswith("All 104 matches are played"), "starts with the real record")
    pg.click("#whatIf > summary")
    pg.select_option("#wiMatch", "1")
    pg.fill("#wiA", "0"); pg.fill("#wiB", "3")
    pg.click("#wiSet")
    t = pg.inner_text("#wiNote")
    ok("0-3" in t and "32 later knockout matches are now simulated" in t, "group edit unplays the bracket: " + t)
    ok(note().startswith("72 of 104 played"), "run note: " + note())
    ok(pg.locator("#wiMatch optgroup[label=Knockout]").count() == 0, "simulated knockout matches are not offered")
    pg.click("#mcBtn")
    for _ in range(300):
        if "Run" in pg.inner_text("#mcBtn") and pg.locator("#topProbs *").count(): break
        time.sleep(0.1)
    time.sleep(1.5)
    ok(pg.locator("#topProbs *").count() > 0, "Run gives champion odds")
    pg.reload()
    pg.wait_for_selector("#wiMatch option", state="attached")
    ok(note().startswith("72 of 104 played"), "edit kept after reload")
    pg.click("#whatIf > summary")
    pg.click("#wiReal")
    ok(note().startswith("All 104 matches are played"), "restore real results: " + note())
    pg.select_option("#wiMatch", "89")
    pg.fill("#wiA", "1"); pg.fill("#wiB", "1")
    ok(pg.is_visible("#wiPen"), "level knockout score asks for a shoot-out winner")
    pg.click("#wiSet")
    t = pg.inner_text("#wiNote")
    after = 104 - int(note().split(" of ")[0])
    ok("on penalties" in t and after >= 3 and "later knockout match" in t, "knockout edit unplays later matches only (%d): %s" % (after, t))
    pg.select_option("#wiMatch", "1")
    ok(pg.input_value("#wiA") == "2" and pg.input_value("#wiB") == "0", "group match 1 still the real 2-0")
    pg.click("#wiReal")
    ok(pg.evaluate("document.documentElement.scrollWidth-document.documentElement.clientWidth") <= 0, "no sideways overflow")
    pg.screenshot(path=str(pathlib.Path(tempfile.gettempdir()) / "fixturefortune-whatif.png"))
    b.close()
ok(not errors, "no page errors %s" % errors[:3])
print("FAILED" if fails else "OK"); sys.exit(1 if fails else 0)
