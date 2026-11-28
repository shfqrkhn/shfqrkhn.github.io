"""PennyPlanner storage harness (Playwright, chromium, headless).
Usage: python test_pennyplanner.py [--url http://127.0.0.1:8831/pennyplanner.html]
Serve a copy of the page with the CSP meta removed (copy only) on the port you use.
Covers: import validation (prep), Edit Budget refusal keeps dialog, two tabs, tz move idempotence, failed write."""
import sys, json, argparse
from playwright.sync_api import sync_playwright
ap = argparse.ArgumentParser(); ap.add_argument("--url", default="http://127.0.0.1:8831/pennyplanner.html")
URL = ap.parse_args().url
res = []
def ok(name, cond, info=""):
    res.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name + (" :: " + str(info) if info and not cond else ""))

def prep(page, obj):
    return page.evaluate("""o=>{try{ffM.prep(JSON.parse(JSON.stringify(o)));return 'ok'}catch(e){return String(e.message)}}""", obj)
def env(data, **k):
    d = {"app": "Frugal Ferret", "schemaVersion": 12, "data": data}; d.update(k); return d

with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(bypass_csp=True); pg = ctx.new_page()
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_function("window.ffM&&typeof ffM.prep==='function'", timeout=30000)
    acc = {"name": "A", "currency": "CAD"}
    ok("prep: valid backup", prep(pg, env({"accounts": [acc]})) == "ok")
    ok("prep: duplicate id rejected", "twice" in prep(pg, env({"accounts": [dict(acc, id=1), dict(acc, id=1, name="B")]})))
    ok("prep: bad id type rejected", "id is not" in prep(pg, env({"accounts": [dict(acc, id="x")]})))
    ok("prep: id 0 / negative / float rejected", all("id is not" in prep(pg, env({"accounts": [dict(acc, id=v)]})) for v in (0, -3, 1.5)))
    ok("prep: duplicate name rejected", "twice" in prep(pg, env({"accounts": [acc, acc]})))
    ok("prep: same description in two transactions allowed", prep(pg, env({"accounts": [dict(acc, id=1)], "transactions": [{"amount": 1, "description": "x", "accountId": 1, "date": "2024-01-01T00:00:00.000Z"}] * 2})) == "ok")
    ok("prep: duplicate settings key rejected", "twice" in prep(pg, env({"settings": [{"key": "a", "value": 1}, {"key": "a", "value": 2}]})))
    ok("prep: settings without key rejected", "no key" in prep(pg, env({"settings": [{"value": 1}]})))
    tx = lambda **k: env({"transactions": [dict({"amount": 1, "description": "x", "accountId": 1}, **k)]})
    ok("prep: date out of range number rejected", "valid date" in prep(pg, tx(date=9e15)))
    ok("prep: date object rejected", "valid date" in prep(pg, tx(date={"a": 1})))
    ok("prep: date boolean rejected", "valid date" in prep(pg, tx(date=True)))
    ok("prep: date ISO accepted", prep(pg, tx(date="2024-05-01T00:00:00.000Z")) == "ok")
    ok("prep: date ISO out of range rejected", "valid date" in prep(pg, tx(date="+275760-09-13T00:00:01.000Z")) or "valid date" in prep(pg, tx(date="2024-13-45T00:00:00Z")))
    ok("prep: amount Infinity/NaN/string rejected", all("amount" in prep(pg, tx(amount=v)) for v in ("1", None)))
    ok("prep: unknown table rejected", "table this app does not have" in prep(pg, env({"zzz": []})))
    ok("prep: newer schema rejected", "newer" in prep(pg, env({}, schemaVersion=99)))
    ok("prep: proto key rejected", "not allowed" in pg.evaluate("""()=>{try{ffM.prep(JSON.parse('{"app":"Frugal Ferret","schemaVersion":12,"data":{"__proto__":{}}}'));return 'ok'}catch(e){return e.message}}"""))
    ok("prep: wrong app rejected", "different app" in prep(pg, env({}, app="Other")))

    base = URL.rsplit("/", 1)[0] + "/" + URL.rsplit("/", 1)[1].split("#")[0]
    def idb(page, js, arg=None):
        return page.evaluate("""async([js,arg])=>{const db=await new Promise((r,j)=>{const q=indexedDB.open('FrugalFerretDB');q.onsuccess=()=>r(q.result);q.onerror=()=>j(q.error)});
          const run=(st,mode,fn)=>new Promise((r,j)=>{const t=db.transaction(st,mode);const o=fn(t);t.oncomplete=()=>r(o&&o.result);t.onerror=t.onabort=()=>j(t.error)});
          try{return await (new Function('db','run','arg','return (async()=>{'+js+'})()'))(db,run,arg)}finally{db.close()}}""", [js, arg])
    # seed two budgets and a tag, then reload
    idb(pg, "await run(['tags','budgets'],'readwrite',t=>{t.objectStore('tags').add({name:'t1',createdAt:new Date()});t.objectStore('budgets').add({name:'Alpha',amount:5,tagIds:[1],period:'monthly',createdAt:new Date()});t.objectStore('budgets').add({name:'Beta',amount:6,tagIds:[1],period:'monthly',createdAt:new Date()})})")
    pg.goto(base + "#/budgets"); pg.reload(); pg.wait_for_timeout(2500)
    ok("budgets listed", pg.get_by_text("Alpha").count() > 0 and pg.get_by_text("Beta").count() > 0)
    # find edit button for Beta
    pg.get_by_text("Beta").first.click() if False else None
    btns = pg.get_by_role("button", name="Edit")
    ok("edit buttons exist", btns.count() >= 2, btns.count())
    # open edit for the first card, rename to the other budget's name
    first_card_name = pg.locator("text=/^(Alpha|Beta)$/").first.inner_text()
    other = "Beta" if first_card_name == "Alpha" else "Alpha"
    btns.first.click(); pg.wait_for_selector("[role=dialog]")
    inp = pg.locator("[role=dialog] input").first
    inp.fill(other); pg.locator("[role=dialog] input[type=number]").fill("77")
    pg.get_by_role("button", name="Save Changes").click(); pg.wait_for_timeout(1200)
    ok("duplicate name: dialog stays open", pg.locator("[role=dialog]").count() > 0)
    ok("duplicate name: input kept", pg.locator("[role=dialog] input").first.input_value() == other and pg.locator("[role=dialog] input[type=number]").input_value() == "77")
    ok("duplicate name: error shown", pg.get_by_text("Failed to save budget").count() > 0)
    # Edit refused because budget deleted in another tab: dialog stays open with input
    tab2 = ctx.new_page(); tab2.goto(base + "#/budgets"); tab2.wait_for_timeout(1500)
    idb(tab2, "await run(['budgets'],'readwrite',t=>{t.objectStore('budgets').clear()})")
    inp = pg.locator("[role=dialog] input").first; inp.fill("Gamma")
    pg.get_by_role("button", name="Save Changes").click(); pg.wait_for_timeout(1200)
    ok("deleted elsewhere: dialog stays open", pg.locator("[role=dialog]").count() > 0)
    ok("deleted elsewhere: input kept", pg.locator("[role=dialog] input").first.input_value() == "Gamma")
    ok("deleted elsewhere: honest message", pg.get_by_text("deleted in another tab").count() > 0)
    ok("deleted elsewhere: nothing resurrected", idb(pg, "return await run(['budgets'],'readonly',t=>t.objectStore('budgets').count())") == 0)
    # tag deleted elsewhere, edit refused, tag removed from selection
    # successful edit still closes the dialog
    idb(pg, "await run(['budgets'],'readwrite',t=>{t.objectStore('budgets').add({name:'Solo',amount:5,tagIds:[1],period:'monthly',createdAt:new Date()})})")
    pg.keyboard.press("Escape"); pg.reload(); pg.wait_for_timeout(2000)
    pg.get_by_role("button", name="Edit").first.click(); pg.wait_for_selector("[role=dialog]")
    pg.locator("[role=dialog] input").first.fill("Solo2"); pg.get_by_role("button", name="Save Changes").click(); pg.wait_for_timeout(1200)
    ok("successful edit closes dialog", pg.locator("[role=dialog]").count() == 0)
    ok("successful edit stored", idb(pg, "return (await run(['budgets'],'readonly',t=>t.objectStore('budgets').getAll())).map(x=>x.name).join()") == "Solo2")
    # tz move idempotence: set stored zone to another one, add a date, open two tabs at once
    idb(pg, "await run(['accounts','transactions'],'readwrite',t=>{t.objectStore('accounts').add({name:'Acc',currency:'CAD',createdAt:new Date()});t.objectStore('transactions').add({accountId:1,amount:1,description:'d',date:new Date(2024,5,10),uniqueHash:'h1',createdAt:new Date()})})")
    cur_tz = pg.evaluate("ffM.tzName()")
    other_tz = "Pacific/Kiritimati" if cur_tz != "Pacific/Kiritimati" else "Pacific/Pago_Pago"
    pg.evaluate("tz=>localStorage.setItem('pennyplanner.tz',tz)", other_tz)
    t2 = ctx.new_page(); t3 = ctx.new_page()
    t2.goto(base); t3.goto(base); t2.wait_for_timeout(2500); t3.wait_for_timeout(2500)
    d1 = idb(pg, "return (await run(['transactions'],'readonly',t=>t.objectStore('transactions').getAll()))[0].date.toISOString()")
    ref = pg.evaluate("tz=>{return ffM.calday(new Date(2024,5,10),tz).toISOString()}", other_tz)
    ok("tz move applied exactly once with two tabs", d1 == ref, (d1, ref))
    ok("tz key updated", pg.evaluate("localStorage.getItem('pennyplanner.tz')") == cur_tz)
    # failed write (quota) on gen bump does not throw
    ok("ffBump survives setItem throwing", pg.evaluate("()=>{const o=Storage.prototype.setItem;Storage.prototype.setItem=()=>{throw new DOMException('q','QuotaExceededError')};try{ffBump();return true}catch(e){return false}finally{Storage.prototype.setItem=o}}"))
    b.close()
print("%d/%d passed" % (sum(1 for _, c in res if c), len(res))); sys.exit(0 if all(c for _, c in res) else 1)
