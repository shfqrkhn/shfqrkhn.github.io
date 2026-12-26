"""NestEggNinja life events, couple mode with pension splitting, and the one-page print summary, inside the built StashSensei page."""
import argparse, json, os
from playwright.sync_api import sync_playwright
ap = argparse.ArgumentParser(description="Life events, partner and print smoke.")
ap.add_argument("--url", default="")
ap.add_argument("--shot", default=os.path.join(os.environ.get("TEMP", "."), "nen-life-print.png"))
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
    pg.wait_for_selector("#ff-retire-frame:not([hidden])", timeout=15000)
    pg.frame_locator("#ff-retire-frame").locator("body").get_by_text("Annual savings").first.wait_for(timeout=20000)
    f = next(x for x in pg.frames if x.url.startswith("blob:"))
    b = f.get_by_role("button", name="Open the planner")
    if b.count(): b.click()
    f.wait_for_timeout(400); f.locator("#nl-add").wait_for(timeout=10000)
    return f
SIM = "(p) => { const r = globalThis.nFIREEngine.simulate(p); return r.projection; }"
def at(rows, age): return next(x for x in rows if x["age"] == age)
with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": 390, "height": 900}); pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: m.type == "error" and errs.append(m.text[:80] + " ... " + m.text[-220:]))
    f = open_planner(pg)
    ok(f.locator("#nl-none").count() == 1, "empty state: no events hint")
    base = f.evaluate("() => JSON.parse(JSON.stringify(window.__nfStore.getState().profile))")
    ra = base["target_retirement_age"]
    # old plans: no events or couple keys give the same projection as before
    plain = f.evaluate(SIM, base)
    with_empty = f.evaluate(SIM, {**base, "events": [], "couple": {"enabled": False}})
    ok(plain == with_empty, "old plan without events or partner: projection unchanged")
    junk = f.evaluate(SIM, {**base, "events": [None, {"kind": "once", "age": 40.5, "amount": 1}, {"kind": "x", "age": 40, "amount": 5}, "a"], "couple": "yes"})
    ok(junk == plain, "bad events and partner entries are skipped", "")
    # add events through the form
    f.locator("#nl-amt").fill("0"); f.locator("#nl-add").click()
    ok("Not added" in f.locator("#nl-msg").inner_text(), "zero amount refused", f.locator("#nl-msg").inner_text())
    f.locator("#nl-age").fill("17"); f.locator("#nl-amt").fill("5000"); f.locator("#nl-add").click()
    ok("age must be" in f.locator("#nl-msg").inner_text(), "age 17 refused", f.locator("#nl-msg").inner_text())
    f.locator("#nl-kind").select_option("once"); f.locator("#nl-age").fill(str(ra + 2)); f.locator("#nl-amt").fill("30000"); f.locator("#nl-label").fill("New roof"); f.locator("#nl-add").click()
    f.locator("#nl-kind").select_option("change"); f.locator("#nl-age").fill(str(ra + 20)); f.locator("#nl-amt").fill("-10000"); f.locator("#nl-label").fill("Less travel"); f.locator("#nl-add").click()
    f.wait_for_timeout(300)
    ev = f.evaluate("() => window.__nfStore.getState().profile.events")
    ok(len(ev) == 2 and ev[0]["amount"] == 30000 and ev[1]["kind"] == "change", "two events stored on the plan", ev)
    items = f.locator("#nl-list li").all_inner_texts()
    ok(len(items) == 2 and "New roof: One-time cost: $30,000 at age %d" % (ra + 2) in items[0] and "Spending falls by $10,000 a year" in items[1], "events listed in words", items)
    prof = f.evaluate("() => JSON.parse(JSON.stringify(window.__nfStore.getState().profile))")
    rows = f.evaluate(SIM, prof)
    ok(at(rows, ra + 2)["netWorth"] < at(plain, ra + 2)["netWorth"] - 25000, "one-time cost lowers savings that year", (at(rows, ra + 2)["netWorth"], at(plain, ra + 2)["netWorth"]))
    gift = f.evaluate(SIM, {**base, "events": [{"kind": "once", "age": base["age"] + 1, "amount": -50000}]})
    ok(at(gift, base["age"] + 1)["netWorth"] > at(plain, base["age"] + 1)["netWorth"] + 49000, "money received adds to savings", (at(gift, base["age"] + 1)["netWorth"], at(plain, base["age"] + 1)["netWorth"]))
    pre = f.evaluate(SIM, {**base, "events": [{"kind": "once", "age": base["age"] + 1, "amount": 15000}]})
    ok(at(pre, base["age"] + 1)["netWorth"] < at(plain, base["age"] + 1)["netWorth"] - 14000, "a cost before retirement comes out of savings", "")
    # change only: spending cut late lowers withdrawals afterwards
    cut = f.evaluate(SIM, {**base, "events": [{"kind": "change", "age": ra + 5, "amount": -10000}]})
    ok(at(cut, ra + 10)["netWorth"] > at(plain, ra + 10)["netWorth"] and at(cut, ra + 4)["netWorth"] == at(plain, ra + 4)["netWorth"], "spending change applies from its age on", "")
    # remove keeps focus inside the list or on Add
    f.locator("#nl-rm-0").click(); f.wait_for_timeout(200)
    ok(len(f.evaluate("() => window.__nfStore.getState().profile.events")) == 1, "remove deletes one event")
    ok(f.evaluate("() => document.activeElement && document.activeElement.id") in ("nl-rm-0", "nl-add"), "focus stays in the panel after remove", f.evaluate("() => document.activeElement && document.activeElement.id"))
    # couple mode and splitting: tax is never higher with splitting, and lower for a one-pension couple
    ok(f.locator("#nl-pcpp").is_disabled() and f.locator("#nl-split").is_disabled(), "partner fields off until couple mode")
    f.locator("#nl-couple").check(); f.wait_for_timeout(150)
    f.locator("#nl-pcpp").fill("6000"); f.locator("#nl-pcpp").press("Tab"); f.wait_for_timeout(150)
    f.locator("#nl-poas").fill("8000"); f.locator("#nl-poas").press("Tab"); f.wait_for_timeout(150)
    c = f.evaluate("() => window.__nfStore.getState().profile.couple")
    ok(c == {"enabled": True, "cppAmount": 6000, "oasAmount": 8000, "split": False}, "partner stored on the plan", c)
    t = f.evaluate("""() => { const e = globalThis.nFIREEngine;
      const one = e.householdTax({couple:false, own:90000, elig:60000, partner:0, split:false, rrifSplit:true}, 'ON', 0).toNumber();
      const no = e.householdTax({couple:true, own:90000, elig:60000, partner:0, split:false, rrifSplit:true}, 'ON', 0).toNumber();
      const yes = e.householdTax({couple:true, own:90000, elig:100000, partner:0, split:true, rrifSplit:true}, 'ON', 0).toNumber();
      const capped = e.householdTax({couple:true, own:90000, elig:20000, partner:0, split:true, rrifSplit:true}, 'ON', 0).toNumber();
      const even = e.householdTax({couple:true, own:45000, elig:0, partner:45000, split:true, rrifSplit:true}, 'ON', 0).toNumber();
      return {one, no, yes, capped, even}; }""")
    ok(abs(t["one"] - t["no"]) < 0.01 and t["yes"] < t["no"] and t["capped"] > t["yes"] and abs(t["yes"] - t["even"]) < 0.01, "splitting: half of eligible income at most, equal incomes when allowed", t)
    pen = {**base, "pension": {**base["pension"], "enabled": True, "annualAmount": 70000}, "couple": {"enabled": True, "cppAmount": 0, "oasAmount": 0}}
    nos = f.evaluate(SIM, pen); spl = f.evaluate(SIM, {**pen, "couple": {**pen["couple"], "split": True}})
    ok(at(spl, 80)["netWorth"] >= at(nos, 80)["netWorth"], "plan with splitting keeps at least as much", (at(spl, 80)["netWorth"], at(nos, 80)["netWorth"]))
    f.locator("#nl-split").check(); f.wait_for_timeout(150)
    ok(f.evaluate("() => window.__nfStore.getState().profile.couple.split") is True, "split switch stored")
    # plan file round trip carries events and partner; a file without them clears them
    f.evaluate("""() => new Promise(res => { const p = JSON.parse(JSON.stringify(window.__nfStore.getState().profile));
      p.events.push({kind:'once', age: 70, amount: 1e12, label:'bad'}, {kind:'once', age: 70, amount: 900, label:'x\\u0007y'});
      const file = new File([JSON.stringify({app:'nFIRE', schemaVersion:1, data:p})], 'p.json', {type:'application/json'});
      window.__nfStore.getState().importData(file); setTimeout(res, 600); })""")
    pp = f.evaluate("() => window.__nfStore.getState().profile")
    ok(len(pp["events"]) == 2 and pp["events"][1]["label"] == "xy" and pp["couple"]["split"] is True, "plan file keeps good events and partner, drops bad ones", (pp["events"], pp["couple"]))
    f.evaluate("""() => new Promise(res => { const p = JSON.parse(JSON.stringify(window.__nfStore.getState().profile)); delete p.events; delete p.couple;
      window.__nfStore.getState().importData(new File([JSON.stringify(p)], 'old.json')); setTimeout(res, 600); })""")
    pp = f.evaluate("() => window.__nfStore.getState().profile")
    ok(pp["events"] == [] and pp["couple"]["enabled"] is False, "older plan file clears events and partner", (pp.get("events"), pp.get("couple")))
    ok(f.locator("#nl-none").count() == 1 and not f.locator("#nl-couple").is_checked(), "panel redraws after a file load")
    # print summary
    f.evaluate("() => window.__nfStore.getState().updateProfile({events:[{kind:'once',age:%d,amount:20000,label:'Car'}]})" % (ra + 1))
    f.evaluate("() => { window.print = () => { window.__printed = true; }; }")
    f.locator("#nl-print").click(); f.wait_for_timeout(200)
    ok(f.evaluate("() => window.__printed === true"), "print dialog asked for")
    txt = f.locator("#nf-print").inner_text() if f.locator("#nf-print").count() else ""
    ok("NestEggNinja retirement summary" in txt and "Financial freedom year" in txt and "Car: One-time cost" in txt and "Savings by age" in txt, "summary has inputs, results, events and year table", txt[:200])
    pg.emulate_media(media="print")
    vis = f.evaluate("() => [...document.body.children].filter(e => getComputedStyle(e).display !== 'none').map(e => e.id || e.tagName)")
    ok(vis == ["nf-print"], "print shows only the summary", vis)
    h = f.evaluate("() => document.getElementById('nf-print').getBoundingClientRect().height")
    ok(h < 1050, "summary fits about one page", h)
    pg.emulate_media(media="screen")
    f.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
    ok(not f.evaluate("() => document.body.classList.contains('nf-printing')"), "screen view restored after printing")
    ow = f.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")
    ok(ow, "no horizontal overflow at 390 px")
    f.locator("#nf-life").scroll_into_view_if_needed(); pg.screenshot(path=a.shot)
    ok(not errs, "no page or console errors", errs)
    br.close()
print("%d/%d PASS" % (sum(R), len(R)))
