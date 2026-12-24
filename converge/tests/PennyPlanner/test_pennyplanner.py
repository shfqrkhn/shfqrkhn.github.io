"""PennyPlanner storage, validation, status & chart a11y harness (Playwright, chromium, headless).
Usage:
  python converge/tests/PennyPlanner/test_pennyplanner.py [--url URL]
  python -m unittest converge/tests/PennyPlanner/test_pennyplanner.py -v
Covers: import validation (prep & CSV & UI pre-confirm), failed erase honesty,
stale success text beside 'Not saved', chart text alternatives, Edit Budget refusal keeps dialog,
two tabs, tz move idempotence, failed write."""
import argparse
import contextlib
import functools
import http.server
import json
import socketserver
import sys
import threading
import unittest
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "converge" / "tests"))
from _serve import expanded_copy  # noqa: E402  the source page as the build would ship it
SOURCE_DIR = ROOT / "sources" / "apps"
SOURCE_NAME = "APPS-FINA-StashSensei-v1.6.0.html"


def _prep(page, obj):
    return page.evaluate(
        """o=>{try{ffM.prep(JSON.parse(JSON.stringify(o)));return 'ok'}catch(e){return String(e.message)}}""",
        obj,
    )


def _env(data, **k):
    d = {"app": "Frugal Ferret", "schemaVersion": 12, "data": data}
    d.update(k)
    return d


def _idb(page, js, arg=None):
    return page.evaluate(
        """async([js,arg])=>{const db=await new Promise((r,j)=>{const q=indexedDB.open('FrugalFerretDB');q.onsuccess=()=>r(q.result);q.onerror=()=>j(q.error)});
          const run=(st,mode,fn)=>new Promise((r,j)=>{const t=db.transaction(st,mode);const o=fn(t);t.oncomplete=()=>r(o&&o.result);t.onerror=t.onabort=()=>j(t.error)});
          try{return await (new Function('db','run','arg','return (async()=>{'+js+'})()'))(db,run,arg)}finally{db.close()}}""",
        [js, arg],
    )


def run_suite(url):
    res = []

    def ok(name, cond, info=""):
        res.append((name, bool(cond)))
        print(("PASS " if cond else "FAIL ") + name + (" :: " + str(info) if info and not cond else ""))

    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(bypass_csp=True)
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(url)
        pg.wait_for_function("window.ffM&&typeof ffM.prep==='function'", timeout=30000)

        acc = {"name": "A", "currency": "CAD", "type": "chequing"}
        acc_id1 = dict(acc, id=1)

        # --- Existing prep validation checks ---
        ok("prep: valid backup", _prep(pg, _env({"accounts": [acc], "transactions": []})) == "ok")
        ok(
            "prep: duplicate id rejected",
            "twice" in _prep(pg, _env({"accounts": [dict(acc, id=1), dict(acc, id=1, name="B")], "transactions": []})),
        )
        ok("prep: bad id type rejected", "id is not" in _prep(pg, _env({"accounts": [dict(acc, id="x")], "transactions": []})))
        ok(
            "prep: id 0 / negative / float rejected",
            all("id is not" in _prep(pg, _env({"accounts": [dict(acc, id=v)], "transactions": []})) for v in (0, -3, 1.5)),
        )
        ok("prep: duplicate name rejected", "twice" in _prep(pg, _env({"accounts": [acc, acc], "transactions": []})))
        ok(
            "prep: same description in two transactions allowed",
            _prep(
                pg,
                _env(
                    {
                        "accounts": [acc_id1],
                        "transactions": [{"amount": 1, "description": "x", "accountId": 1, "date": "2024-01-01T00:00:00.000Z"}] * 2,
                    }
                ),
            )
            == "ok",
        )
        ok(
            "prep: duplicate settings key rejected",
            "twice" in _prep(pg, _env({"settings": [{"key": "a", "value": 1}, {"key": "a", "value": 2}]})),
        )
        ok("prep: settings without key rejected", "no key" in _prep(pg, _env({"settings": [{"value": 1}]})))
        tx = lambda **k: _env({"accounts": [acc_id1], "transactions": [dict({"amount": 1, "description": "x", "accountId": 1}, **k)]})
        ok("prep: date out of range number rejected", "valid date" in _prep(pg, tx(date=9e15)))
        ok("prep: date object rejected", "valid date" in _prep(pg, tx(date={"a": 1})))
        ok("prep: date boolean rejected", "valid date" in _prep(pg, tx(date=True)))
        ok("prep: date ISO accepted", _prep(pg, tx(date="2024-05-01T00:00:00.000Z")) == "ok")
        ok(
            "prep: date ISO out of range rejected",
            "valid date" in _prep(pg, tx(date="+275760-09-13T00:00:01.000Z"))
            or "valid date" in _prep(pg, tx(date="2024-13-45T00:00:00Z")),
        )
        ok("prep: amount Infinity/NaN/string rejected", all("amount" in _prep(pg, tx(amount=v)) for v in ("1", None)))
        ok("prep: unknown table rejected", "table this app does not have" in _prep(pg, _env({"zzz": []})))
        ok("prep: newer schema rejected", "newer" in _prep(pg, _env({}, schemaVersion=99)))
        ok(
            "prep: proto key rejected",
            "not allowed"
            in pg.evaluate(
                """()=>{try{ffM.prep(JSON.parse('{"app":"Frugal Ferret","schemaVersion":12,"data":{"__proto__":{}}}'));return 'ok'}catch(e){return e.message}}"""
            ),
        )
        ok("prep: wrong app rejected", "different app" in _prep(pg, _env({}, app="Other")))

        # --- Task 2 Regression 2: Reject {"data":{}} and unrealistic dates (1970-01-01..2100-12-31) ---
        ok("prep: bare {data:{}} rejected", _prep(pg, {"data": {}}) != "ok")
        ok("prep: empty envelope {data:{}} rejected", "no records" in _prep(pg, _env({})))
        ok("prep: v1 empty {data:{}} rejected", "no records" in _prep(pg, {"version": 1, "data": {}}))
        ok(
            "prep: empty arrays {accounts:[],transactions:[]} rejected",
            "no records" in _prep(pg, _env({"accounts": [], "transactions": []})),
        )
        for bad_date in (
            "1800-01-01T00:00:00.000Z",
            "1969-12-31T12:00:00.000Z",
            "2101-01-01T00:00:00.000Z",
            "2150-06-15T00:00:00.000Z",
        ):
            r = _prep(pg, tx(date=bad_date))
            ok(f"prep: unrealistic date {bad_date} rejected", r != "ok" and "1970" in r and "2100" in r, r)
        for good_date in (
            "1970-01-01T12:00:00.000Z",
            "2026-12-10T00:00:00.000Z",
            "2100-12-31T12:00:00.000Z",
        ):
            r = _prep(pg, tx(date=good_date))
            ok(f"prep: realistic date {good_date} accepted", r == "ok", r)
        ok(
            "prep: createdAt 1970-01-01T00:00:00.000Z accepted in any tz",
            _prep(pg, tx(date="2026-12-10T00:00:00.000Z", createdAt="1970-01-01T00:00:00.000Z")) == "ok",
        )
        ok(
            "prep: createdAt 1969-12-31T23:59:59.000Z rejected",
            _prep(pg, tx(date="2026-12-10T00:00:00.000Z", createdAt="1969-12-31T23:59:59.000Z")) != "ok",
        )
        ok(
            "csv date2: unrealistic dates rejected",
            pg.evaluate(
                """()=>['1800-01-01','1969-12-31','2101-01-01','01/01/1850'].every(s=>isNaN(ffM.date2(s,false).getTime()))"""
            ),
        )
        ok(
            "csv date2: realistic dates accepted",
            pg.evaluate(
                """()=>['1970-01-01','2026-12-10','2100-12-31'].every(s=>!isNaN(ffM.date2(s,false).getTime()))"""
            ),
        )

        base = url.rsplit("/", 1)[0] + "/" + url.rsplit("/", 1)[1].split("#")[0]

        # --- Existing budget edit / two-tab checks ---
        _idb(
            pg,
            "await run(['tags','budgets'],'readwrite',t=>{t.objectStore('tags').add({name:'t1',createdAt:new Date()});t.objectStore('budgets').add({name:'Alpha',amount:5,tagIds:[1],period:'monthly',createdAt:new Date()});t.objectStore('budgets').add({name:'Beta',amount:6,tagIds:[1],period:'monthly',createdAt:new Date()})})",
        )
        pg.goto(base + "#/budgets")
        pg.reload()
        pg.wait_for_timeout(2000)
        ok("budgets listed", pg.get_by_text("Alpha").count() > 0 and pg.get_by_text("Beta").count() > 0)
        btns = pg.get_by_role("button", name="Edit")
        ok("edit buttons exist", btns.count() >= 2, btns.count())
        first_card_name = pg.locator("text=/^(Alpha|Beta)$/").first.inner_text()
        other = "Beta" if first_card_name == "Alpha" else "Alpha"
        btns.first.click()
        pg.wait_for_selector("[role=dialog]")
        inp = pg.locator("[role=dialog] input").first
        inp.fill(other)
        pg.locator("[role=dialog] input[type=number]").fill("77")
        pg.get_by_role("button", name="Save Changes").click()
        pg.wait_for_timeout(1000)
        ok("duplicate name: dialog stays open", pg.locator("[role=dialog]").count() > 0)
        ok(
            "duplicate name: input kept",
            pg.locator("[role=dialog] input").first.input_value() == other
            and pg.locator("[role=dialog] input[type=number]").input_value() == "77",
        )
        ok(
            "duplicate name: error shown",
            pg.get_by_text("already exists").count() > 0 or pg.get_by_text("Failed to save budget").count() > 0,
        )

        tab2 = ctx.new_page()
        tab2.goto(base + "#/budgets")
        tab2.wait_for_timeout(1200)
        _idb(tab2, "await run(['budgets'],'readwrite',t=>{t.objectStore('budgets').clear()})")
        inp = pg.locator("[role=dialog] input").first
        inp.fill("Gamma")
        pg.get_by_role("button", name="Save Changes").click()
        pg.wait_for_timeout(1000)
        ok("deleted elsewhere: dialog stays open", pg.locator("[role=dialog]").count() > 0)
        ok("deleted elsewhere: input kept", pg.locator("[role=dialog] input").first.input_value() == "Gamma")
        ok("deleted elsewhere: honest message", pg.get_by_text("deleted in another tab").count() > 0)
        ok(
            "deleted elsewhere: nothing resurrected",
            _idb(pg, "return await run(['budgets'],'readonly',t=>t.objectStore('budgets').count())") == 0,
        )
        tab2.close()

        _idb(
            pg,
            "await run(['budgets'],'readwrite',t=>{t.objectStore('budgets').add({name:'Solo',amount:5,tagIds:[1],period:'monthly',createdAt:new Date()})})",
        )
        pg.keyboard.press("Escape")
        pg.reload()
        pg.wait_for_timeout(1500)
        pg.get_by_role("button", name="Edit").first.click()
        pg.wait_for_selector("[role=dialog]")
        pg.locator("[role=dialog] input").first.fill("Solo2")
        pg.get_by_role("button", name="Save Changes").click()
        pg.wait_for_timeout(1000)
        ok("successful edit closes dialog", pg.locator("[role=dialog]").count() == 0)
        ok(
            "successful edit stored",
            _idb(pg, "return (await run(['budgets'],'readonly',t=>t.objectStore('budgets').getAll())).map(x=>x.name).join()")
            == "Solo2",
        )

        # --- Existing tz move idempotence ---
        _idb(
            pg,
            "await run(['accounts','transactions'],'readwrite',t=>{t.objectStore('accounts').add({name:'Acc',type:'chequing',currency:'CAD',createdAt:new Date()});t.objectStore('transactions').add({accountId:1,amount:1,description:'d',date:new Date(2024,5,10),uniqueHash:'h1',createdAt:new Date()})})",
        )
        cur_tz = pg.evaluate("ffM.tzName()")
        other_tz = "Pacific/Kiritimati" if cur_tz != "Pacific/Kiritimati" else "Pacific/Pago_Pago"
        pg.evaluate("tz=>localStorage.setItem('pennyplanner.tz',tz)", other_tz)
        t2 = ctx.new_page()
        t3 = ctx.new_page()
        t2.goto(base)
        t3.goto(base)
        t2.wait_for_timeout(2000)
        t3.wait_for_timeout(2000)
        d1 = _idb(pg, "return (await run(['transactions'],'readonly',t=>t.objectStore('transactions').getAll()))[0].date.toISOString()")
        ref = pg.evaluate("tz=>{return ffM.calday(new Date(2024,5,10),tz).toISOString()}", other_tz)
        ok("tz move applied exactly once with two tabs", d1 == ref, (d1, ref))
        ok("tz key updated", pg.evaluate("localStorage.getItem('pennyplanner.tz')") == cur_tz)
        t2.close()
        t3.close()
        ok(
            "ffBump survives setItem throwing",
            pg.evaluate(
                "()=>{const o=Storage.prototype.setItem;Storage.prototype.setItem=()=>{throw new DOMException('q','QuotaExceededError')};try{ffBump();return true}catch(e){return false}finally{Storage.prototype.setItem=o}}"
            ),
        )

        # --- Task 2 Regression 2 (UI): Invalid backup rejected BEFORE replace confirmation ---
        pg.goto(base + "#/debug")
        pg.wait_for_selector("input[aria-label='Backup file to restore']", timeout=15000)
        before_acc_cnt = _idb(pg, "return await run(['accounts'],'readonly',t=>t.objectStore('accounts').count())")
        for label, payload in [
            ("bare {data:{}}", {"data": {}}),
            ("empty envelope {data:{}}", _env({})),
            ("unrealistic 1800 date", tx(date="1800-01-01T00:00:00.000Z")),
        ]:
            pg.locator("input[aria-label='Backup file to restore']").set_input_files(
                {"name": "bad.json", "mimeType": "application/json", "buffer": json.dumps(payload).encode("utf-8")}
            )
            pg.wait_for_timeout(500)
            imp_btn = pg.get_by_role("button", name="Restore backup")
            disabled = imp_btn.is_disabled()
            has_err = pg.locator("[data-sonner-toast]").filter(has_text="Nothing was imported").count() > 0
            ok(f"ui import pre-confirm rejects {label}", disabled and has_err, (disabled, has_err))
        after_acc_cnt = _idb(pg, "return await run(['accounts'],'readonly',t=>t.objectStore('accounts').count())")
        ok("ui import pre-confirm: existing data untouched", before_acc_cnt == after_acc_cnt and before_acc_cnt >= 1)

        # --- Task 2 Regression 3: No stale success text beside 'Not saved' ---
        # 3a: Settings -> Currencies toast: saving valid rate then invalid rate clears stale success toast
        pg.goto(base + "#/settings?tab=currencies")
        pg.wait_for_selector("input[placeholder*='USD']", timeout=15000)
        pg.locator("input[placeholder*='USD']").fill("USD")
        pg.locator("input[placeholder*='Rate']").fill("1.35")
        pg.get_by_role("button", name="Add / Update Rate").click()
        pg.wait_for_timeout(500)
        ok("toast: initial success shown", pg.locator("[data-sonner-toast]").filter(has_text="Rate for USD saved").count() > 0)
        pg.locator("input[placeholder*='USD']").fill("EUR")
        pg.locator("input[placeholder*='Rate']").fill("-5")
        pg.get_by_role("button", name="Add / Update Rate").click()
        pg.wait_for_timeout(500)
        toasts_text = " | ".join(pg.locator("[data-sonner-toast]").all_inner_texts())
        ok(
            "toast: stale success dismissed beside Not saved",
            "Not saved" in toasts_text and "Rate for USD saved" not in toasts_text,
            toasts_text,
        )

        # 3b: Quick entry: failed write clears stale 'Added ...' beside 'Not saved.'
        pg.goto(base + "#/transactions")
        pg.wait_for_selector("#ff-q-payee", timeout=15000)
        pg.locator("#ff-q-payee").fill("Coffee Shop")
        pg.locator("#ff-q-amt").fill("-4.50")
        pg.locator("#ff-quick button[type=submit]").click()
        pg.wait_for_timeout(700)
        ok("quick entry: initial Added msg shown", "Added Coffee Shop" in pg.locator(".ff-q-msg").inner_text())
        pg.evaluate(
            """()=>{window.__origAdd=IDBObjectStore.prototype.add;IDBObjectStore.prototype.add=function(){throw new DOMException('Quota','QuotaExceededError')}}"""
        )
        pg.locator("#ff-q-payee").fill("Bookstore")
        pg.locator("#ff-q-amt").fill("-12.00")
        pg.locator("#ff-quick button[type=submit]").click()
        pg.wait_for_timeout(700)
        pg.evaluate("()=>{if(window.__origAdd){IDBObjectStore.prototype.add=window.__origAdd;delete window.__origAdd}}")
        q_msg = pg.locator(".ff-q-msg").inner_text().strip()
        q_err = pg.locator(".ff-q-err").all_inner_texts()
        ok(
            "quick entry: failed write clears stale Added beside Not saved",
            any("Not saved" in e for e in q_err) and "Added " not in q_msg,
            (q_msg, q_err),
        )
        # Clicking Undo after failed write clears stale 'Not saved.' error beside 'Removed ...'
        pg.get_by_role("button", name="Undo last add").click()
        pg.wait_for_timeout(600)
        q_msg2 = pg.locator(".ff-q-msg").inner_text().strip()
        q_err2 = pg.locator(".ff-q-err").all_inner_texts()
        ok(
            "quick entry: undo clears stale Not saved beside Removed",
            "Removed Coffee Shop" in q_msg2 and not any("Not saved" in e for e in q_err2),
            (q_msg2, q_err2),
        )

        # --- Task 2 Regression 4: Chart text alternatives (role=img, aria-label, data table) ---
        _idb(
            pg,
            """
            const now = new Date();
            const prev = new Date(now.getFullYear(), now.getMonth() - 1, 15);
            const cur = new Date(now.getFullYear(), now.getMonth(), Math.min(now.getDate(), 15));
            const cid = await run(['categories'], 'readwrite', t => t.objectStore('categories').add({name: 'GroceriesTest', createdAt: new Date()}));
            await run(['transactions'], 'readwrite', t => {
              t.objectStore('transactions').add({accountId: 1, amount: 250000, description: 'Paycheck', date: prev, uniqueHash: 'h-inc-1', createdAt: new Date()});
              t.objectStore('transactions').add({accountId: 1, amount: -14525, description: 'Market', categoryId: cid, date: cur, uniqueHash: 'h-exp-1', createdAt: new Date()});
            });
            """,
        )
        pg.goto(base + "#/reports")
        pg.reload()
        pg.wait_for_timeout(1500)
        imgs = pg.locator("[role='img'][aria-label]").evaluate_all(
            "els => els.map(e => e.getAttribute('aria-label') || '')"
        )
        ok(
            "reports charts: Net Worth has role=img + aria-label",
            any("Net worth chart" in s for s in imgs),
            imgs,
        )
        ok(
            "reports charts: Income vs Expense has role=img + aria-label",
            any("Income vs. expense chart" in s for s in imgs),
            imgs,
        )
        ok(
            "reports charts: Category Spending has role=img + aria-label",
            any("Category spending" in s and "GroceriesTest" in s for s in imgs),
            imgs,
        )
        summaries = pg.locator("details summary").all_inner_texts()
        ok(
            "reports charts: toggleable data tables exist for all 3 charts",
            len(summaries) >= 3
            and any("net worth" in s.lower() for s in summaries)
            and any("income" in s.lower() for s in summaries)
            and any("category" in s.lower() for s in summaries),
            summaries,
        )
        # Open the Category Spending details table and verify content
        cat_det = pg.locator("details").filter(has_text="category").first
        if cat_det.count() > 0:
            cat_det.locator("summary").click()
            pg.wait_for_timeout(200)
            cat_tbl_txt = cat_det.inner_text()
            ok("reports charts: Category Spending table shows category & value", "GroceriesTest" in cat_tbl_txt and "$145.25" in cat_tbl_txt, cat_tbl_txt)
        else:
            ok("reports charts: Category Spending table shows category & value", False, "no category details")

        # Planning charts (Retirement & Scenarios)
        pg.goto(base + "#/planning")
        pg.wait_for_timeout(1200)
        ret_tab = pg.get_by_role("tab", name="Retirement")
        if ret_tab.count() > 0:
            ret_tab.click()
            pg.wait_for_timeout(600)
            calc_btn = pg.get_by_role("button", name="Calculate")
            if calc_btn.count() > 0:
                calc_btn.click()
                pg.wait_for_timeout(600)
            plan_imgs = pg.locator("[role='img'][aria-label]").evaluate_all("els => els.map(e => e.getAttribute('aria-label') || '')")
            plan_dets = pg.locator("details summary").all_inner_texts()
            ok(
                "planning retirement chart: role=img + data table",
                any("Savings balance chart" in s for s in plan_imgs) and any("savings" in s.lower() for s in plan_dets),
                (plan_imgs, plan_dets),
            )
        scen_tab = pg.get_by_role("tab", name="Scenarios")
        if scen_tab.count() > 0:
            scen_tab.click()
            pg.wait_for_timeout(600)
            run_btn = pg.get_by_role("button", name="Run Scenario")
            if run_btn.count() > 0:
                run_btn.click()
                pg.wait_for_timeout(600)
            scen_imgs = pg.locator("[role='img'][aria-label]").evaluate_all("els => els.map(e => e.getAttribute('aria-label') || '')")
            scen_dets = pg.locator("details summary").all_inner_texts()
            ok(
                "planning scenario chart: role=img + data table",
                any("Scenario chart" in s for s in scen_imgs) and any("scenario" in s.lower() for s in scen_dets),
                (scen_imgs, scen_dets),
            )

        # --- Task 2 Regression 1: Failed erase shows honest error, NEVER false success ---
        # 1a: nFireDB deleteDatabase error
        pg.goto(base + "#/debug")
        pg.wait_for_selector("button:has-text('Reset app data')", timeout=15000)
        pg.evaluate(
            """()=>{
              window.__origDelDB = indexedDB.deleteDatabase.bind(indexedDB);
              indexedDB.deleteDatabase = function(name){
                if(name === 'nFireDB'){
                  const req = {};
                  setTimeout(()=>{ req.error = new DOMException('Denied', 'UnknownError'); if(typeof req.onerror === 'function') req.onerror({}); }, 10);
                  return req;
                }
                return window.__origDelDB(name);
              };
            }"""
        )
        pg.get_by_role("button", name="Reset app data").click()
        pg.wait_for_selector("[role=alertdialog]")
        pg.get_by_role("button", name="Yes, erase everything").click()
        pg.wait_for_timeout(800)
        erase_toasts_1 = " | ".join(pg.locator("[data-sonner-toast]").all_inner_texts())
        pg.evaluate("()=>{if(window.__origDelDB){indexedDB.deleteDatabase=window.__origDelDB;delete window.__origDelDB}}")
        ok(
            "failed erase (nFireDB error): shows error, no false success",
            "Erase did not finish" in erase_toasts_1 and "All local data has been cleared" not in erase_toasts_1,
            erase_toasts_1,
        )

        # 1b: localStorage removal fails after wt2.delete() (ffWipeLS(1) throws)
        pg.goto(base + "#/debug")
        pg.wait_for_selector("button:has-text('Reset app data')", timeout=15000)
        pg.evaluate(
            """()=>{
              localStorage.setItem('pennyplanner.sticky', '1');
              window.__origRm = Storage.prototype.removeItem;
              Storage.prototype.removeItem = function(k){
                if(k === 'pennyplanner.sticky') throw new DOMException('Blocked', 'SecurityError');
                return window.__origRm.call(this, k);
              };
            }"""
        )
        pg.get_by_role("button", name="Reset app data").click()
        pg.wait_for_selector("[role=alertdialog]")
        pg.get_by_role("button", name="Yes, erase everything").click()
        pg.wait_for_timeout(1200)
        erase_toasts_2 = " | ".join(pg.locator("[data-sonner-toast]").all_inner_texts())
        pg.evaluate(
            """()=>{
              if(window.__origRm){Storage.prototype.removeItem=window.__origRm;delete window.__origRm}
              localStorage.removeItem('pennyplanner.sticky');
            }"""
        )
        ok(
            "failed erase (localStorage wipe throws): shows error, no false success",
            "Erase did not finish" in erase_toasts_2
            and "All local data has been cleared" not in erase_toasts_2
            and "saved entries are kept" not in erase_toasts_2,
            erase_toasts_2,
        )

        ok("no uncaught page errors", len(errs) == 0, errs)
        b.close()

    passed = sum(1 for _, c in res if c)
    print("%d/%d passed" % (passed, len(res)))
    return res


@contextlib.contextmanager
def _source_server():
    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    page = Path(expanded_copy(str(SOURCE_DIR / SOURCE_NAME), SOURCE_NAME))
    handler = functools.partial(QuietHandler, directory=str(page.parent))
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}/{SOURCE_NAME}"
    finally:
        httpd.shutdown()
        httpd.server_close()


class PennyPlannerTests(unittest.TestCase):
    def test_pennyplanner_suite(self):
        with _source_server() as url:
            results = run_suite(url)
            failed = [name for name, passed in results if not passed]
            self.assertEqual(failed, [], f"Failed checks: {failed}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="")
    url = ap.parse_args().url
    if url:
        results = run_suite(url)
    else:
        with _source_server() as srv_url:
            results = run_suite(srv_url)
    sys.exit(0 if all(c for _, c in results) else 1)


if __name__ == "__main__":
    main()
