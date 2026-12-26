"""Planner stress settings survive refused storage; out-of-range values are said; plan files with wrong pension switches are refused."""
import json, os, sys, tempfile
from playwright.sync_api import sync_playwright
import argparse
ap = argparse.ArgumentParser(description="NestEggNinja stress settings and plan file checks, run inside the built PennyPlanner page."); ap.add_argument("--url", default="")
BASE = ap.parse_args().url
if not BASE:
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    from _serve import serve_site_until_exit
    BASE = serve_site_until_exit() + "/apps/stashsensei-budget/"
R = []
def ok(c, n, info=""):
    R.append(c); print(("PASS " if c else "FAIL ") + n + ("" if c else "  " + str(info)[:300]))
def open_planner(pg):
    pg.goto(BASE.split("#")[0] + "#calc/retirement-planner")
    pg.wait_for_selector("#ff-retire[open]", timeout=10000)
    pg.wait_for_selector("#ff-retire-frame:not([hidden])", timeout=15000)
    pg.frame_locator("#ff-retire-frame").locator("body").get_by_text("Annual savings").first.wait_for(timeout=20000)
    f = next(x for x in pg.frames if x.url.startswith("blob:"))
    b = f.get_by_role("button", name="Open the planner")
    if b.count(): b.click()
    f.wait_for_timeout(400); f.locator("#nx-seed").wait_for(timeout=10000)
    return f
def setf(f, sel, v):
    el = f.locator(sel); el.scroll_into_view_if_needed(); el.fill(str(v)); el.press("Tab"); f.wait_for_timeout(150)
def msg(f): return f.locator("#nx-savemsg").inner_text()
def stored(f): return f.evaluate("() => localStorage.getItem('nfire_lab')")
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 390, "height": 900}); pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    f = open_planner(pg)
    # storage works: values saved, no message
    setf(f, "#nx-seed", 777); setf(f, "#nx-sd", 15)
    s = json.loads(stored(f) or "{}")
    ok(s.get("seed") == 777 and s.get("sd") == 15 and msg(f) == "", "storage working: seed and sd saved, no message", (s, msg(f)))
    # clamp notices
    setf(f, "#nx-paths", "abc")
    ok("Adjusted" in msg(f) and "not a number" in msg(f) and f.locator("#nx-paths").input_value() == "1000", "abc in lifetimes: adjusted notice, 1000 shown", (msg(f), f.locator("#nx-paths").input_value()))
    setf(f, "#nx-paths", "99999999999")
    ok("Adjusted" in msg(f) and "5000 is used" in msg(f) and f.locator("#nx-paths").input_value() == "5000", "huge lifetimes: adjusted to 5000 with notice", msg(f))
    setf(f, "#nx-paths", "-3")
    ok("100 is used" in msg(f), "negative lifetimes: adjusted to 100 with notice", msg(f))
    setf(f, "#nx-paths", "2000")
    ok(msg(f) == "" and json.loads(stored(f))["paths"] == 2000, "valid lifetimes: no notice, saved", msg(f))
    setf(f, "#nx-sd", "12.5")
    ok(msg(f) == "" and json.loads(stored(f))["sd"] == 12.5, "decimal sd: no false notice", msg(f))
    # storage refuses: values kept in this tab, message, Run does not reset
    good = stored(f)
    f.evaluate("() => { window.__s = Storage.prototype.setItem; Storage.prototype.setItem = function(){ throw new DOMException('q','QuotaExceededError'); }; }")
    setf(f, "#nx-seed", 4242); setf(f, "#nx-rate", 4.5)
    ok("Not saved" in msg(f) and f.locator("#nx-seed").input_value() == "4242" and f.locator("#nx-rate").input_value() == "4.5", "storage refused: Not saved, inputs kept", (msg(f), f.locator("#nx-seed").input_value()))
    f.locator("#nx-run").click(); f.wait_for_timeout(2500)
    ok(f.locator("#nx-seed").input_value() == "4242" and f.locator("#nx-rate").input_value() == "4.5" and f.locator("#nx-sd").input_value() == "12.5" and f.locator("#nx-paths").input_value() == "2000",
       "storage refused: Run keeps every setting", [f.locator(x).input_value() for x in ("#nx-seed", "#nx-rate", "#nx-sd", "#nx-paths")])
    ok("Not saved" in msg(f) and stored(f) == good, "storage refused: message stays, stored copy untouched", msg(f))
    setf(f, "#nx-paths", "abc")
    ok("Not saved" in msg(f) and "Adjusted" in msg(f), "refused and adjusted: both said", msg(f))
    pg2 = ctx.new_page(); f2 = open_planner(pg2); setf(f2, "#nx-cpp", 70); f.wait_for_timeout(500)
    ok(f.locator("#nx-rate").input_value() == "4.5" and f.locator("#nx-cpp").input_value() == "70", "other tab saves: this tab keeps its unsaved rate, adopts cpp 70", [f.locator(x).input_value() for x in ("#nx-rate", "#nx-cpp")])
    pg2.close()
    f.evaluate("() => { Storage.prototype.setItem = window.__s; }")
    setf(f, "#nx-seed", 4243)
    s = json.loads(stored(f))
    ok(msg(f) == "" and s["seed"] == 4243 and s["rate"] == 4.5 and s["paths"] == 1000 and s["cpp"] == 70, "storage back: next change saves the tab's settings", (msg(f), s))
    # plan file pension checks
    with pg.expect_download() as d:
        f.locator("#nf-save").click()
    plan = json.load(open(d.value.path(), encoding="utf-8"))
    data = plan["data"] if "data" in plan else plan
    def load(obj, name):
        fp = os.path.join(tempfile.gettempdir(), name)
        json.dump(obj, open(fp, "w", encoding="utf-8"))
        f.get_by_label("Load plan file").set_input_files(fp); f.wait_for_timeout(800)
        os.remove(fp)
        return pg.evaluate("() => document.body.innerText") + f.evaluate("() => document.body.innerText")
    import copy
    before = f.evaluate("() => localStorage.getItem('nfire_profile') || ''")
    for k, v, nm in [("enabled", "yes", "enabled text"), ("mode", "zzz", "mode unknown"), ("isIndexed", 1, "isIndexed number"), ("bridgeEnabled", "no", "bridgeEnabled text")]:
        o = copy.deepcopy(plan); dd = o["data"] if "data" in o else o; dd["pension"][k] = v
        t = load(o, "pen_%s.json" % k)
        ok("refused" in t and "pension." + k in t, "plan file with bad pension." + k + " refused (" + nm + ")", t[-300:])
    o = copy.deepcopy(plan); dd = o["data"] if "data" in o else o; dd["pension"]["enabled"] = True; dd["pension"]["mode"] = "service"; dd["annual_income"] = 101000
    t = load(o, "pen_ok.json")
    ok("refused" not in t[-2000:] and f.get_by_label("Annual income", exact=True).input_value().replace(",", "").find("101000") >= 0, "valid service-mode plan file accepted", f.get_by_label("Annual income", exact=True).input_value())
    ok(f.locator("text=Changes save in this browser when it allows storage").count() >= 1, "plan-file line no longer claims saved")
    ok(not errs, "no page errors", errs)
    b.close()
print(len(R), "checks,", len(R) - sum(R), "failed")
sys.exit(0 if all(R) else 1)
