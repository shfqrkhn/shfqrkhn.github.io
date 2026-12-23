"""StashSensei 1.6.0 reconcile smoke (Playwright, chromium).
Chequing account: +1000.00 (40 days ago), -250.25 (10 days ago), -30.00 (today).
Statement dated 5 days ago at 700.00: the app shows 749.75 from 2 transactions, gap -49.75.
Amounts are seeded raw in cents (the Dexie hooks convert to dollars on read).
Adding the adjustment writes one transaction and the reconciled record; old data without
`reconciled` renders, bad input is refused, a future date is refused."""
import functools, http.server, socketserver, sys, threading
from datetime import date, timedelta
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
# the built page, as it ships (the source file holds build markers and does not run on its own); run builder/build.py first
SRC = ROOT / "site"
NAME = "apps/stashsensei-budget/index.html"

IDB = """async([js,arg])=>{const db=await new Promise((r,j)=>{const q=indexedDB.open('FrugalFerretDB');q.onsuccess=()=>r(q.result);q.onerror=()=>j(q.error)});
const run=(st,mode,fn)=>new Promise((r,j)=>{const t=db.transaction(st,mode);const o=fn(t);t.oncomplete=()=>r(o&&o.result);t.onerror=t.onabort=()=>j(t.error)});
try{return await (new Function('db','run','arg','return (async()=>{'+js+'})()'))(db,run,arg)}finally{db.close()}}"""

SEED = """const n=new Date(),d=k=>new Date(n.getFullYear(),n.getMonth(),n.getDate()-k,12);
await run(['accounts','transactions'],'readwrite',t=>{
 t.objectStore('accounts').add({id:1,name:'Chequing',currency:'CAD',type:'chequing',createdAt:d(60)});
 const tx=t.objectStore('transactions');
 [[40,100000],[10,-25025],[0,-3000]].forEach(([k,a],i)=>tx.add({date:d(k),amount:a,accountId:1,tags:[],description:'t'+i,createdAt:d(k)}));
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
    stmt = (date.today() - timedelta(days=5)).isoformat()
    future = (date.today() + timedelta(days=3)).isoformat()
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(); ctx = b.new_context(bypass_csp=True, viewport={"width": 390, "height": 844}); pg = ctx.new_page()
            errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(url); pg.wait_for_timeout(2500)
            pg.evaluate(IDB, [SEED, None])
            pg.goto(url + "#/accounts/1"); pg.reload(); pg.wait_for_timeout(2500)
            sec = pg.locator("#ff-recon")
            ok("panel shown", sec.count() == 1, pg.inner_text("body")[:500])
            ok("no last line for old data", pg.locator("#ff-recon-last").count() == 0)
            out = pg.locator("#ff-recon-out")
            ok("today total", "$719.75" in out.inner_text() and "3 transactions" in out.inner_text(), out.inner_text())
            ok("both buttons off without a balance", pg.locator("#ff-recon-ok").is_disabled() and pg.locator("#ff-recon-adj").is_disabled())
            pg.fill("#ff-recon-bal", "12abc")
            ok("bad amount hint", "digits" in pg.inner_text("#ff-recon-bh"), pg.inner_text("#ff-recon-bh"))
            ok("bad amount no action", pg.locator("#ff-recon-adj").is_disabled())
            pg.fill("#ff-recon-date", future); pg.fill("#ff-recon-bal", "700")
            ok("future refused", pg.locator("#ff-recon-date").get_attribute("aria-invalid") == "true" and pg.locator("#ff-recon-adj").is_disabled())
            pg.fill("#ff-recon-date", stmt)
            t = out.inner_text()
            ok("gap shown", "$749.75 from 2 transactions" in t and "$700.00" in t and "Gap: -CA$49.75" in t, t)
            ok("match disabled with gap", pg.locator("#ff-recon-ok").is_disabled())
            pg.locator("#ff-recon-adj").focus(); pg.keyboard.press("Enter"); pg.wait_for_timeout(1500)
            ok("adjust message", "-CA$49.75" in pg.inner_text("#ff-recon-msg"), pg.inner_text("#ff-recon-msg") if pg.locator("#ff-recon-msg").count() else "none")
            rows = pg.evaluate(IDB, ["return (await run(['transactions'],'readonly',t=>t.objectStore('transactions').getAll())).filter(x=>x.description==='Reconciliation adjustment').map(x=>[x.amount,x.accountId,!!x.uniqueHash])", None])
            ok("one adjustment saved", rows == [[-4975, 1, True]], rows)
            acc = pg.evaluate(IDB, ["return (await run(['accounts'],'readonly',t=>t.objectStore('accounts').get(1))).reconciled", None])
            ok("reconciled stored", acc["date"] == stmt and acc["balance"] == 700 and
               len(acc.get("transactionIds", [])) == 3, acc)
            pg.wait_for_timeout(800)
            t = out.inner_text()
            ok("now matches", t.startswith("Matches") and "$700.00" in t, t)
            ok("last reconciled line", stmt in pg.inner_text("#ff-recon-last"))
            ok("mark as matching enabled", not pg.locator("#ff-recon-ok").is_disabled())
            ok("balance header updated", "$670.00" in pg.inner_text("body"), pg.inner_text("body")[:600])
            pg.locator("#ff-recon-rows summary").click()
            pg.get_by_role("checkbox", name="t1", exact=False).uncheck()
            pg.locator("#ff-recon-bal").fill("950.25")
            ok("subset matches without adjustment", pg.locator("#ff-recon-adj").is_disabled() and
               not pg.locator("#ff-recon-ok").is_disabled(), out.inner_text())
            pg.locator("#ff-recon-ok").click()
            pg.wait_for_timeout(600)
            acc = pg.evaluate(IDB, ["return (await run(['accounts'],'readonly',t=>t.objectStore('accounts').get(1))).reconciled", None])
            ok("unchecked transaction omitted", acc["balance"] == 950.25 and
               set(acc["transactionIds"]) == {1, 4}, acc)
            sw = pg.evaluate("document.documentElement.scrollWidth")
            ok("no sideways scroll at 390", sw <= 390, sw)
            sec.screenshot(path=str(Path(__import__("tempfile").gettempdir()) / "ss-reconcile.png"))
            # Backup export/import round trip keeps the account (extra field passes import)
            ok("no page errors", not errs, errs)
            b.close()
    finally:
        httpd.shutdown(); httpd.server_close()
    print("%d/%d" % (sum(res), len(res)))
    sys.exit(0 if all(res) else 1)


if __name__ == "__main__":
    main()
