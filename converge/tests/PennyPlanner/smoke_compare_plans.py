"""NestEggNinja Compare two plans: keep A, change the plan, keep B, see both side by side, open A again with undo offered."""
import argparse, json, os
from playwright.sync_api import sync_playwright
ap = argparse.ArgumentParser(description="Compare two plans smoke, run inside the built StashSensei page.")
ap.add_argument("--url", default="")
ap.add_argument("--shot", default=os.path.join(os.environ.get("TEMP", "."), "nen-compare.png"))
a = ap.parse_args(); BASE = a.url
if not BASE:
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    from _serve import serve_site_until_exit
    BASE = serve_site_until_exit() + "/apps/stashsensei-budget/"
R = []
def ok(c, n, info=""):
    R.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else "  " + str(info)[:300]))
def open_planner(pg):
    pg.goto(BASE.split("#")[0] + "#calc/retirement-planner")
    pg.wait_for_selector("#ff-retire[open]", timeout=10000)
    pg.wait_for_selector("#ff-retire-frame:not([hidden])", timeout=15000)
    pg.frame_locator("#ff-retire-frame").locator("body").get_by_text("Annual savings").first.wait_for(timeout=20000)
    f = next(x for x in pg.frames if x.url.startswith("blob:"))
    b = f.get_by_role("button", name="Open the planner")
    if b.count(): b.click()
    f.wait_for_timeout(400); f.locator("#nc-save-A").wait_for(timeout=10000)
    return f
def prof(f): return f.evaluate("() => window.__nfStore.getState().profile")
with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": 390, "height": 900}); pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    f = open_planner(pg)
    ok(f.locator("#nc-empty").count() == 1 and f.locator("#nc-open-A").is_disabled(), "empty state: hint shown, Open A disabled")
    f.locator("#nc-name-A").fill("Retire at base"); f.locator("#nc-save-A").click(); f.wait_for_timeout(200)
    ok("Kept the plan on screen as A" in f.locator("#nc-msg").inner_text(), "keep A: status said", f.locator("#nc-msg").inner_text())
    ok(f.evaluate("() => document.activeElement && document.activeElement.id") == "nc-save-A", "keep A: focus stays on the button", f.evaluate("() => document.activeElement && document.activeElement.id"))
    f.locator("#nc-name-A").fill("Retire at base "); f.locator("#nc-name-A").press("Tab"); f.wait_for_timeout(200)
    ok("Renamed plan A" in f.locator("#nc-msg").inner_text(), "rename: status survives the redraw", f.locator("#nc-msg").inner_text())
    ok(f.evaluate("() => document.activeElement && document.activeElement.id") == "nc-save-A", "rename: Tab lands on the next control", f.evaluate("() => document.activeElement && document.activeElement.id"))
    late = f.evaluate("() => { const p = JSON.parse(JSON.stringify(window.__nfStore.getState().profile)); p.target_retirement_age = p.age; return window.__nfCompare.summary(p).atRetire; }")
    ok(late is None, "retire age not after age now: no made-up savings at retirement", late)
    base = prof(f); ra = base["target_retirement_age"]
    f.evaluate("(n) => window.__nfStore.getState().updateProfile({target_retirement_age: n})", ra + 5); f.wait_for_timeout(300)
    f.locator("#nc-name-B").fill("Five years later"); f.locator("#nc-save-B").click(); f.wait_for_timeout(300)
    st = f.evaluate("() => window.__nfCompare.state()")
    ok(st["slots"][0]["profile"]["target_retirement_age"] == ra and st["slots"][1]["profile"]["target_retirement_age"] == ra + 5, "slots hold the two retire ages", st)
    stored = json.loads(f.evaluate("() => localStorage.getItem('nfire_compare')") or "{}")
    ok(stored.get("v") == 1 and len(stored.get("slots", [])) == 2, "comparison stored on this device", stored)
    t = f.locator("#nc-table")
    ok(t.count() == 1, "table shown")
    heads = t.locator("thead th").all_inner_texts()
    ok(heads == ["Result", "Retire at base", "Five years later", "B minus A"], "headers carry the names", heads)
    row = t.locator("tbody tr").filter(has_text="Retire at").first.locator("td").all_inner_texts()
    ok(row[0] == str(ra) and row[1] == str(ra + 5) and row[2] == "+5 years", "retire row and diff", row)
    lasts = t.locator("tbody tr").filter(has_text="Money lasts").first.locator("td").all_inner_texts()
    ok(all(x for x in lasts[:2]), "money lasts row filled", lasts)
    # engine agreement: the table's freedom cell matches the engine run directly
    sa = f.evaluate("() => window.__nfCompare.summary(window.__nfCompare.state().slots[0].profile)")
    fr = t.locator("tbody tr").filter(has_text="Financial freedom year").first.locator("td").all_inner_texts()
    ok(fr[0] == sa["freedom"], "freedom cell matches engine", (fr, sa["freedom"]))
    # page fits
    over = f.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
    ok(over <= 1, "no page-wide horizontal overflow at 390 px", over)
    # open A back in the planner
    f.locator("#nc-open-A").click(); f.wait_for_timeout(1200)
    ok(prof(f)["target_retirement_age"] == ra, "Open A: planner back on A's retire age", prof(f)["target_retirement_age"])
    ok("Undo load" in f.locator("#nc-msg").inner_text(), "Open A: undo mentioned", f.locator("#nc-msg").inner_text())
    # bad stored data is ignored, not crashing
    f.evaluate("() => { localStorage.setItem('nfire_compare', '{\"slots\":[{\"name\":1},\"x\"]}'); }")
    pg.reload(); f = open_planner(pg)
    ok(f.locator("#nc-empty").count() == 1, "bad stored comparison: treated as empty")
    f.locator("#nf-compare").scroll_into_view_if_needed()
    ok(not errs, "no page errors", errs)
    # screenshot with two plans kept
    f.locator("#nc-save-A").click(); f.evaluate("(n) => window.__nfStore.getState().updateProfile({target_retirement_age: n})", ra + 3); f.locator("#nc-save-B").click(); f.wait_for_timeout(300)
    f.locator("#nf-compare").screenshot(path=a.shot)
    br.close()
print("%d/%d PASS" % (sum(R), len(R)))
raise SystemExit(0 if all(R) else 1)
