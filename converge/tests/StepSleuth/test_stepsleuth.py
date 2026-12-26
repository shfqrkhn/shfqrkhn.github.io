"""Playwright harness for StepSleuth. Usage: python test_stepsleuth.py [--url URL]
The only stored data is the Look choice (own key plus the shared hub.prefs.v1). Inputs are checked for odd values.
Without --url it serves its own scratch copy (CSP stripped, kit and engines expanded)."""
import sys, json, argparse
from playwright.sync_api import sync_playwright
ap = argparse.ArgumentParser()
ap.add_argument("--url", default="")
URL = ap.parse_args().url
if not URL:
    import os
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    from _serve import serve_until_exit
    URL = serve_until_exit("APPS-LIFE-StepSleuth-v*.html")
res = []


def check(name, ok, info=""):
    res.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + (" | " + str(info) if info else ""))


with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(); pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_timeout(500)
    xss = pg.evaluate("""()=>{
      const payload='<img src=x onerror="window.__stepsleuthXss=1"> <strong>safe bold</strong>';
      UI.displayResults({estimatedSteps:1,avgSpeed:2,explanation:payload});
      const target=UI.elements.explanationText;
      return {text:target.textContent,images:target.querySelectorAll('img').length,bold:target.querySelectorAll('strong').length,ran:!!window.__stepsleuthXss};
    }""")
    check("hostile explanation stays text while trusted strong markup remains", "<img src=x onerror=\"window.__stepsleuthXss=1\">" in xss["text"] and xss["images"] == 0 and xss["bold"] == 1 and not xss["ran"], xss)
    ls = lambda k: pg.evaluate("k=>localStorage.getItem(k)", k)
    tog = lambda: (pg.click("#look"), pg.wait_for_timeout(100))
    # normal: starts at system default paper, first click toggles to charcoal
    check("starts at system default paper", pg.evaluate("document.documentElement.getAttribute('data-look')") == "paper")
    tog()
    check("look saved to own key and hub", ls("stepsleuth.look") == "charcoal" and json.loads(ls("hub.prefs.v1"))["look"] == "charcoal")
    pg.reload(); pg.wait_for_timeout(400)
    check("reload keeps look", pg.evaluate("document.documentElement.getAttribute('data-look')") == "charcoal")
    # other keys in shared prefs are kept
    pg.evaluate("localStorage.setItem('hub.prefs.v1', JSON.stringify({schemaVersion:1,look:'paper',other:{a:1}}))")
    pg.reload(); pg.wait_for_timeout(300); tog()
    h = json.loads(ls("hub.prefs.v1"))
    check("shared prefs keep other keys", h.get("other") == {"a": 1} and h["look"] == "charcoal", h)
    # corrupt shared prefs are not overwritten
    pg.evaluate("localStorage.setItem('hub.prefs.v1','{oops')")
    pg.reload(); pg.wait_for_timeout(300); tog()
    check("corrupt shared prefs untouched", ls("hub.prefs.v1") == "{oops")
    check("own key still saved", ls("stepsleuth.look") == "paper")
    # newer schema untouched
    v = json.dumps({"schemaVersion": 2, "look": "charcoal", "x": [1]})
    pg.evaluate("v=>localStorage.setItem('hub.prefs.v1',v)", v)
    pg.reload(); pg.wait_for_timeout(300); tog()
    check("newer schema untouched", ls("hub.prefs.v1") == v)
    # array value untouched
    pg.evaluate("localStorage.setItem('hub.prefs.v1','[1,2]')")
    pg.reload(); pg.wait_for_timeout(300); tog()
    check("array value untouched", ls("hub.prefs.v1") == "[1,2]")
    # storage empty -> toggle saves charcoal
    pg.evaluate("localStorage.clear()"); pg.reload(); pg.wait_for_timeout(300); tog()
    check("empty storage then save", json.loads(ls("hub.prefs.v1"))["look"] == "charcoal")
    # failed write: page keeps working, look applies, old value kept
    old = ls("hub.prefs.v1")
    r = pg.evaluate("""()=>{const o=Storage.prototype.setItem;Storage.prototype.setItem=function(){throw new DOMException('q','QuotaExceededError')};
      try{document.getElementById('look').click();return document.documentElement.getAttribute('data-look')}finally{Storage.prototype.setItem=o}}""")
    check("failed write: look still applied, old value kept, no crash", r == "paper" and ls("hub.prefs.v1") == old and not errs, r)
    # calculator edge cases
    pg.goto(URL); pg.wait_for_timeout(500)

    def calc(act, dist, mins, secs):
        pg.evaluate("""([a,d,m,s])=>{const set=(id,v)=>{const e=document.getElementById(id);e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))};
          const sel=document.getElementById('activity');sel.value=a;sel.dispatchEvent(new Event('change'));set('distance',d);set('minutes',m);set('seconds',s)}""", [act, dist, mins, secs])
        pg.wait_for_timeout(100)
        return pg.evaluate("[document.getElementById('stepsResult').textContent, document.getElementById('speedResult').textContent, document.getElementById('range-note').textContent]")
    acts = pg.evaluate("[...document.querySelectorAll('#activity option')].map(o=>o.value)")
    speed_act = pg.evaluate("Data.activities.find(a=>a.type==='speed_based').id")
    simple_act = pg.evaluate("Data.activities.find(a=>a.type==='simple').id")
    for label, args in {"normal": (speed_act, "5", "35", "0"), "huge distance": (speed_act, "1e308", "10", "0"), "tiny distance": (speed_act, "0.0000001", "10", "0"),
                        "max minutes": (speed_act, "100", "1440", "0")}.items():
        out = calc(*args)
        check("calc %s finite and no NaN" % label, not any(("NaN" in x or "Infinity" in x or "undefined" in x) for x in out), out)
    for label, args in {"negative minutes": (simple_act, "", "-5", "0"), "decimal minutes": (simple_act, "", "1.5", "0"), "over 1440": (simple_act, "", "1441", "0"),
                        "seconds 60": (simple_act, "", "5", "60"), "exponent minutes": (simple_act, "", "1e3", "0")}.items():
        calc(*args)
        pg.evaluate("document.querySelector('#btn-next')&&0")
        ok = pg.evaluate("UI.getInputs().err") is not None
        check("time input rejected: " + label, ok)
    check("no page errors", not errs, errs[:2])
    b.close()
print("RESULT", "ALL PASS" if all(res) else "FAILURES", sum(res), "/", len(res))
sys.exit(0 if all(res) else 1)
