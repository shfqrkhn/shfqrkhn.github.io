"""Smoke for TowerTinkerer 1.2.0: the power supply headroom check in On-Page Tools (ok, tight, over, no supply)."""
import pathlib, sys
from playwright.sync_api import sync_playwright

here = pathlib.Path(__file__).resolve().parent
url = next((here.parents[2] / "site").glob("*/towertinkerer-pc-workstation-guide/index.html")).as_uri()
fails, errors = [], []
def ok(c, m):
    print(("PASS " if c else "FAIL ") + m); (None if c else fails.append(m))
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_context(viewport={"width": 390, "height": 844}).new_page()
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(url)
    pg.wait_for_selector("#psu-check", state="attached")
    out = lambda: (pg.eval_on_selector("#psu-check", "e=>e.dataset.level"), pg.eval_on_selector("#psu-check", "e=>e.textContent"))
    cpu = int(pg.input_value("#cpu-qty")); gpu = int(pg.input_value("#gpu-qty"))
    load = 120 * cpu + 350 * gpu + 150
    lvl, txt = out()
    ok(lvl in ("ok", "tight") and ("about %dW on a 1300W" % load) in txt, "default build checked: " + txt)
    def setv(sel, v):
        pg.eval_on_selector(sel, "(e,v)=>{e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))}", str(v))
    setv("#psu-w-input", load)          # 100% -> tight
    lvl, txt = out(); ok(lvl == "tight" and "Aim for" in txt, "tight at 100%: " + txt)
    setv("#psu-w-input", load - 1)      # over
    lvl, txt = out(); ok(lvl == "over" and "Too small" in txt and "Choose at least" in txt, "over: " + txt)
    setv("#psu-w-input", load * 2)      # 50% -> ok
    lvl, txt = out(); ok(lvl == "ok" and "50%" in txt, "ok at 50%: " + txt)
    setv("#psu-qty", 0)
    lvl, txt = out(); ok("No power supply is selected" in txt, "no supply: " + txt)
    ok(pg.evaluate("document.documentElement.scrollWidth-document.documentElement.clientWidth") <= 0, "no sideways overflow")
    b.close()
ok(not errors, "no page errors %s" % errors[:3])
print("FAILED" if fails else "OK"); sys.exit(1 if fails else 0)
