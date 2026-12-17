"""SpoonSpool P2 rows: pantry list, quantity kinds, cooking view, timers that survive a reload. Runs on the built page.
Optional argument: path to a page to test instead of the built one."""
import json, pathlib, sys, tempfile
from playwright.sync_api import sync_playwright

here = pathlib.Path(__file__).resolve().parent
if len(sys.argv) > 1:
    url = pathlib.Path(sys.argv[1]).resolve().as_uri()
else:
    url = next((here.parents[2] / "site").glob("*/spoonspool-recipes/index.html")).as_uri()
ok, errors = [], []
def check(name, cond):
    ok.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name)

def open_recipe(pg):
    pg.goto(url); pg.wait_for_selector("#index-list a")
    pg.click("#index-list a >> nth=0")
    pg.wait_for_selector("#recipe-view:not([hidden])")
    pg.wait_for_selector("#ing li input[type=checkbox]", state="attached")

def reload_recipe(pg):
    pg.goto("about:blank"); pg.goto(url + "#recipe/eggspress-egg-salad")
    pg.wait_for_selector("#recipe-view:not([hidden])"); pg.wait_for_selector("#ing li", state="attached")

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 390, "height": 844}, accept_downloads=True)
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    pg.add_init_script("window.__copied=null;try{Object.defineProperty(navigator,'clipboard',{value:{writeText:function(t){window.__copied=t;return Promise.resolve();}},configurable:true});}catch(e){}")
    open_recipe(pg)
    total = pg.locator("#ing li").count()

    # --- quantity kinds
    cay = pg.locator("#ing li", has_text="cayenne")
    check("to-taste item is marked", "(to taste)" in cay.inner_text())
    check("to-taste keeps its words", cay.locator(".qty").inner_text().strip() == "A pinch of")
    wor = pg.locator("#ing li", has_text="Worcestershire")
    check("range as written at 1x", "2 to 3" in wor.locator(".qty").inner_text() or "2-3" in wor.locator(".qty").inner_text())
    pg.click("#b-up"); pg.click("#b-up")
    check("range scales both ends at 2x", "4 to 6" in wor.locator(".qty").inner_text())
    check("to-taste does not scale", cay.locator(".qty").inner_text().strip() == "A pinch of")
    pg.click("#b-dn"); pg.click("#b-dn")

    # --- pantry
    pg.click("#pantry-sum")
    check("pantry empty note", pg.is_visible("#pantry-empty"))
    pg.fill("#pantry-in", "x"); pg.click("#pantry-add")
    check("one letter refused", pg.locator("#pantry-list li").count() == 0)
    pg.fill("#pantry-in", "Kosher Salt"); pg.press("#pantry-in", "Enter")
    check("pantry item added", pg.locator("#pantry-list li").count() == 1)
    check("matching ingredient marked", pg.locator("#ing li.in-pantry").count() == 1 and "(in pantry)" in pg.locator("#ing li.in-pantry").inner_text())
    pg.fill("#pantry-in", "kosher salt"); pg.click("#pantry-add")
    check("duplicate not added twice", pg.locator("#pantry-list li").count() == 1)
    pg.click("#copy-list"); pg.wait_for_function("window.__copied!==null")
    txt = pg.evaluate("window.__copied"); lines = txt.split("\n")
    check("copy list leaves out pantry item", len(lines) - 1 == total - 1 and "salt" not in "\n".join(lines[1:]).lower())
    check("copy header says so", "without 1 pantry item" in lines[0])
    pg.evaluate("window.__copied=null"); pg.click("#copy-need"); pg.wait_for_function("window.__copied!==null")
    check("copy unticked also leaves it out", len(pg.evaluate("window.__copied").split("\n")) - 1 == total - 1)
    reload_recipe(pg)
    check("pantry survives reload", pg.locator("#ing li.in-pantry").count() == 1)
    pg.click("#pantry-sum")
    for i in range(30):
        pg.fill("#pantry-in", "item %02d" % i); pg.click("#pantry-add")
    check("pantry capped at 30", pg.locator("#pantry-list li").count() == 30)
    check("cap shown in summary", "30 of 30" in pg.inner_text("#pantry-sum"))
    pg.locator("#pantry-list li button").first.click()
    check("remove works", pg.locator("#pantry-list li").count() == 29)
    pg.set_viewport_size({"width": 390, "height": 844})
    check("no sideways overflow with pantry", pg.evaluate("document.documentElement.scrollWidth-innerWidth") <= 0)

    # --- backup carries the pantry; restore validates it
    pg.click("#help-open")
    with pg.expect_download() as dl:
        pg.click("#exp")
    data = json.load(open(dl.value.path(), encoding="utf-8"))
    check("export has pantry list", isinstance(data["data"].get("pantry"), list) and len(data["data"]["pantry"]) == 29)
    tmp = pathlib.Path(tempfile.mkdtemp())
    bad = json.loads(json.dumps(data)); bad["data"]["pantry"] = [1, 2]
    (tmp / "bad.json").write_text(json.dumps(bad), encoding="utf-8")
    pg.set_input_files("#imp-file", str(tmp / "bad.json"))
    pg.locator("#help-status", has_text="Refused").wait_for()
    check("bad pantry refused", "Bad pantry" in pg.inner_text("#help-status"))
    good = json.loads(json.dumps(data)); good["data"]["pantry"] = ["salt", "egg"]
    (tmp / "good.json").write_text(json.dumps(good), encoding="utf-8")
    pg.set_input_files("#imp-file", str(tmp / "good.json"))
    pg.wait_for_selector("#imp-confirm:not([hidden])"); pg.click("#imp-yes")
    check("restore replaces the pantry", pg.locator("#pantry-list li").count() == 2)
    pg.keyboard.press("Escape")
    pg.evaluate("localStorage.removeItem('egg-salad-pantry')"); reload_recipe(pg)
    check("empty pantry again after reload", pg.locator("#pantry-list li").count() == 0)
    pg.evaluate("localStorage.setItem('egg-salad-pantry','{bad')"); reload_recipe(pg)
    check("bad stored pantry does not crash", pg.locator("#pantry-list li").count() == 0)

    # --- cooking view
    pg.click("#cook-open")
    check("cooking class on", pg.evaluate("document.body.classList.contains('cooking')"))
    check("step 1 of 6 shown", pg.inner_text("#cook-pos") == "Step 1 of 6")
    check("only one step visible", pg.locator("#steps .step:visible").count() == 1)
    check("amounts listed", pg.is_visible("#cook-need") and "eggs" in pg.inner_text("#cook-need"))
    check("timers of the step visible", pg.locator("#steps .step:visible .timer").count() == 2)
    check("back disabled on first", pg.is_disabled("#cook-prev"))
    pg.click("#cook-next"); check("step 2", pg.inner_text("#cook-pos") == "Step 2 of 6")
    pg.click("#cook-next"); check("step 3 lists its amounts", "celery" in pg.inner_text("#cook-need"))
    check("no overflow in cook view", pg.evaluate("document.documentElement.scrollWidth-innerWidth") <= 0)
    for _ in range(3): pg.click("#cook-next")
    check("last step says Finish", pg.inner_text("#cook-next") == "Finish")
    pg.click("#cook-next")
    check("finish leaves cook view", not pg.evaluate("document.body.classList.contains('cooking')"))
    pg.click("#cook-open"); pg.keyboard.press("Escape")
    check("escape leaves cook view", not pg.evaluate("document.body.classList.contains('cooking')"))

    # --- timers survive a reload
    pg.evaluate("localStorage.removeItem('egg-salad-timers')"); reload_recipe(pg)
    t0 = pg.locator("#steps .timer >> nth=0")
    t0.locator(".t-go").click()
    check("timer running", t0.evaluate("e=>e.classList.contains('is-run')"))
    st = json.loads(pg.evaluate("localStorage.getItem('egg-salad-timers')"))
    check("state stored", st.get("s1-0", {}).get("r") == 1)
    reload_recipe(pg)
    t0 = pg.locator("#steps .timer >> nth=0")
    check("timer still running after reload", t0.evaluate("e=>e.classList.contains('is-run')"))
    left = t0.locator("output").inner_text(); mm, ss = left.split(":")
    check("time left is close to 5:00", 280 <= int(mm) * 60 + int(ss) <= 300)
    t0.locator(".t-go").click()
    check("paused", not t0.evaluate("e=>e.classList.contains('is-run')"))
    paused = t0.locator("output").inner_text()
    reload_recipe(pg)
    t0 = pg.locator("#steps .timer >> nth=0")
    check("paused time kept after reload", t0.locator("output").inner_text() == paused and not t0.evaluate("e=>e.classList.contains('is-run')"))
    t0.locator(".t-reset").click()
    check("reset clears the saved state", "s1-0" not in json.loads(pg.evaluate("localStorage.getItem('egg-salad-timers')||'{}'")))
    pg.evaluate("localStorage.setItem('egg-salad-timers', JSON.stringify({'s1-1':{r:1,e:Date.now()-5000,t:300}}))")
    reload_recipe(pg)
    t1 = pg.locator("#steps .timer >> nth=1")
    check("expired timer shows done", t1.evaluate("e=>e.classList.contains('is-done')") and "Done" in t1.inner_text())
    pg.evaluate("localStorage.setItem('egg-salad-timers','[1,2')"); reload_recipe(pg)
    check("bad stored timers ignored", pg.locator(".timer.is-run").count() == 0)
    pg.evaluate("localStorage.setItem('egg-salad-timers', JSON.stringify({'s1-0':{r:1,e:'x',t:300},'s1-1':{r:0,l:9999,t:300}}))")
    reload_recipe(pg)
    check("wrong-shaped timers ignored", pg.locator(".timer.is-run").count() == 0 and pg.locator(".timer.is-done").count() == 0)
    # free timer
    pg.fill("#timer-minutes", "2"); pg.fill("#timer-seconds", "30"); pg.press("#timer-seconds", "Tab")
    pg.locator("#free-timer .t-go").click()
    reload_recipe(pg)
    check("free timer survives reload", pg.locator("#free-timer.is-run").count() == 1 and pg.input_value("#timer-minutes") == "2")
    b.close()
check("no page errors", not errors); print(errors)
n = sum(1 for _, c in ok if c); print(f"{n}/{len(ok)} PASS"); sys.exit(0 if n == len(ok) else 1)
