"""StashSensei 1.6.0 envelope rollover smoke (Playwright, chromium).
Budget $100/month made two months ago, rollover on. Spent $30 two months ago,
$150 last month, $20 this month. Carry: +70, then max(0, 70+100-150)=20.
This month: $120 available, $20 spent. Also checks the form toggle saves."""
import functools, http.server, socketserver, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
# the built page, as it ships (the source file holds build markers and does not run on its own); run builder/build.py first
SRC = ROOT / "site"
NAME = "apps/stashsensei-budget/index.html"

IDB = """async([js,arg])=>{const db=await new Promise((r,j)=>{const q=indexedDB.open('FrugalFerretDB');q.onsuccess=()=>r(q.result);q.onerror=()=>j(q.error)});
const run=(st,mode,fn)=>new Promise((r,j)=>{const t=db.transaction(st,mode);const o=fn(t);t.oncomplete=()=>r(o&&o.result);t.onerror=t.onabort=()=>j(t.error)});
try{return await (new Function('db','run','arg','return (async()=>{'+js+'})()'))(db,run,arg)}finally{db.close()}}"""

SEED = """const n=new Date(),m=k=>new Date(n.getFullYear(),n.getMonth()-k,10);
await run(['tags','budgets','transactions'],'readwrite',t=>{
 t.objectStore('tags').add({name:'food',createdAt:m(2)});
 t.objectStore('budgets').add({name:'Food envelope',amount:10000,tagIds:[1],period:'monthly',rollover:true,createdAt:m(2)});
 t.objectStore('budgets').add({name:'Plain budget',amount:10000,tagIds:[1],period:'monthly',createdAt:m(2)});
 const tx=t.objectStore('transactions');
 [[2,-3000],[1,-15000],[0,-2000]].forEach(([k,a],i)=>tx.add({date:m(k),amount:a,tags:[1],description:'t'+i,createdAt:m(k)}));
})"""


def main():
    res = []
    def ok(name, cond, info=""):
        res.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ("" if cond else " :: " + str(info)))
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    httpd = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(SRC)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{httpd.server_address[1]}/{NAME}"
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(); pg = b.new_context(bypass_csp=True).new_page()
            errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(url); pg.wait_for_timeout(2500)
            pg.evaluate(IDB, [SEED, None])
            pg.goto(url + "#/planning?tab=budgets"); pg.reload(); pg.wait_for_timeout(2500)
            body = pg.inner_text("body")
            ok("envelope label", "unspent money carries forward" in body, body[:400])
            ok("carry shown", "CA$20.00 carried in from earlier months, so CA$120.00 is available this month." in body, body[:1500])
            ok("percent of available", "(17% of available)" in body, body[:1500])
            ok("plain budget unchanged", "(20% of budget)" in body)
            # previous month: carry 70, spent 150 of 170 -> 88%
            prev = pg.get_by_role("button", name="Previous month")
            if prev.count():
                prev.first.click(); pg.wait_for_timeout(1200)
                body = pg.inner_text("body")
                ok("last month carry", "CA$70.00 carried in" in body and "(88% of available)" in body, body[:1500])
            else:
                ok("previous-month control found", False, "no Previous month button")
            # form toggle: edit the plain budget, turn rollover on, save
            pg.goto(url + "#/planning?tab=budgets"); pg.reload(); pg.wait_for_timeout(2500)
            pg.get_by_role("button", name="Edit Plain budget").click(); pg.wait_for_timeout(600)
            cb = pg.locator("#ffRollover")
            ok("toggle off for plain", cb.count() == 1 and not cb.is_checked())
            cb.check(); pg.get_by_role("button", name="Save").click(); pg.wait_for_timeout(1500)
            saved = pg.evaluate(IDB, ["return (await run(['budgets'],'readonly',t=>t.objectStore('budgets').getAll())).map(x=>x.name+':'+!!x.rollover).join()", None])
            ok("rollover saved", "Plain budget:true" in saved and "Food envelope:true" in saved, saved)
            ok("no page errors", not errs, errs)
            b.close()
    finally:
        httpd.shutdown(); httpd.server_close()
    print("%d/%d" % (sum(res), len(res)))
    sys.exit(0 if all(res) else 1)


if __name__ == "__main__":
    main()
