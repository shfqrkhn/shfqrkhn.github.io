"""Storage-layer harness for Decision Desk (IndexedDB, two tabs in one browser context).

Usage: python test_decisiondesk.py [--url http://127.0.0.1:8833/DecisionDesk.html]

The page must be served over http (IndexedDB needs a real origin) and, when it is a source file,
its CSP meta tag must be stripped in the served copy. Uses synthetic data only.
"""
import argparse
import json
import sys
from playwright.sync_api import sync_playwright

DEFAULT_URL = "http://127.0.0.1:8833/DecisionDesk.html"
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (("  " + str(detail)) if detail and not ok else ""))


def status(page):
    return page.evaluate("document.getElementById('status').textContent")


def wait_ready(page):
    page.wait_for_function("document.documentElement.dataset.appReady === 'true'", timeout=15000)


def set_val(page, sel, val):
    page.evaluate("([s,v]) => { const e = document.querySelector(s); e.value = v; }", [sel, val])


def submit(page, form):
    page.evaluate("(id) => document.getElementById(id).requestSubmit()", form)
    page.wait_for_timeout(500)


def case_row(page):
    return page.evaluate("getRecord('cases', appState.selectedCaseId)")


def rows(page, store):
    return page.evaluate("(s) => getAll(s)", store)


def fresh_case(page):
    set_val(page, "#memo-title", "Harness case")
    set_val(page, "#memo-question", "Which option?")
    submit(page, "memo-form")


def run(url):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        ctx = browser.new_context(accept_downloads=True, bypass_csp=True)
        a = ctx.new_page()
        errors = []
        a.on("pageerror", lambda e: errors.append(str(e)))
        a.goto(url)
        wait_ready(a)
        fresh_case(a)
        check("single tab: memo saves", case_row(a)["title"] == "Harness case" and status(a) == "Saved.", status(a))
        a.reload()
        wait_ready(a)
        check("reload keeps data", case_row(a)["title"] == "Harness case")

        # Two tabs on the same case
        b = ctx.new_page()
        b.on("pageerror", lambda e: errors.append(str(e)))
        b.goto(url)
        wait_ready(b)
        check("tab B sees the same case", case_row(b)["id"] == case_row(a)["id"])

        set_val(b, "#memo-rationale", "Reason from B")
        submit(b, "memo-form")
        set_val(a, "#memo-choice", "Choice from A")
        submit(a, "memo-form")
        c = case_row(a)
        check("stale tab keeps other tab's different field", c["rationale"] == "Reason from B" and c["choice"] == "Choice from A", c)
        dec = rows(a, "decisionRecords")
        check("decision record merged, one row", len(dec) == 1 and dec[0]["rationale"] == "Reason from B" and dec[0]["choice"] == "Choice from A", dec)
        check("stale tab form shows the merged value", a.evaluate("document.getElementById('memo-rationale').value") == "Reason from B")

        # Same field in both tabs: the saving tab wins, other fields kept
        set_val(b, "#memo-title", "Title B")
        submit(b, "memo-form")
        set_val(a, "#memo-title", "Title A")
        submit(a, "memo-form")
        check("same field: saving tab wins", case_row(a)["title"] == "Title A" and case_row(a)["rationale"] == "Reason from B")

        # Matrix, outcome, governance, journal stale forms
        set_val(b, "#matrix-notes", "Notes B")
        submit(b, "matrix-form")
        set_val(a, "#matrix-dimensions", "Dims A")
        submit(a, "matrix-form")
        m = rows(a, "reviewMatrices")
        check("matrix field-level merge, one row", len(m) == 1 and m[0]["notes"] == "Notes B" and m[0]["dimensions"] == "Dims A", m)
        check("matrix stale form refreshed", a.evaluate("document.getElementById('matrix-notes').value") == "Notes B")

        set_val(b, "#outcome-lessons", "Lessons B")
        submit(b, "outcome-form")
        set_val(a, "#outcome-expected", "Expected A")
        submit(a, "outcome-form")
        o = rows(a, "outcomeReviews")
        check("outcome field-level merge", len(o) == 1 and o[0]["lessons"] == "Lessons B" and o[0]["expectedVsActual"] == "Expected A", o)

        set_val(b, "#governance-risk", "Risk B")
        submit(b, "governance-form")
        set_val(a, "#governance-compliance", "Compliance A")
        submit(a, "governance-form")
        g = rows(a, "governanceReviews")
        check("governance field-level merge", len(g) == 1 and g[0]["riskNote"] == "Risk B" and g[0]["compliance"] == "Compliance A", g)

        set_val(b, "#journal-premortem", "Premortem B")
        submit(b, "journal-form")
        set_val(a, "#journal-expected", "Expected A")
        submit(a, "journal-form")
        j = rows(a, "journals")
        check("journal field-level merge, one row", len(j) == 1 and j[0]["premortem"] == "Premortem B" and j[0]["expected"] == "Expected A", j)

        # Idempotence: saving twice with no change keeps one row each
        submit(a, "memo-form")
        submit(a, "memo-form")
        check("repeat save is idempotent", len(rows(a, "decisionRecords")) == 1 and len(rows(a, "cases")) == 1)

        # Empty form on a fresh DB row set (rows missing): matrix created once
        a.evaluate("clearStore('reviewMatrices')")
        set_val(a, "#matrix-notes", "New notes")
        submit(a, "matrix-form")
        check("missing row is created once", len(rows(a, "reviewMatrices")) == 1)

        # Failed write: put throws, old value stays, honest message
        before = case_row(a)["title"]
        a.evaluate("""() => { window.__origPut = IDBObjectStore.prototype.put;
          IDBObjectStore.prototype.put = function () { throw new DOMException('full', 'QuotaExceededError'); }; }""")
        set_val(a, "#memo-title", "Should not stick")
        submit(a, "memo-form")
        msg = status(a)
        a.evaluate("() => { IDBObjectStore.prototype.put = window.__origPut; }")
        check("failed write: honest message", "not saved" in msg.lower() or "quota" in msg.lower(), msg)
        check("failed write: no success message", msg != "Saved.", msg)
        check("failed write: old value kept", case_row(a)["title"] == before)

        # Delete in B, stale save in A: not resurrected, honest message
        a.evaluate("loadCurrentCase()")
        cid = case_row(a)["id"]
        b.evaluate("(id) => deleteRecord('cases', id)", cid)
        set_val(a, "#memo-title", "Edit after delete")
        submit(a, "memo-form")
        check("stale save after delete: not saved message", "no longer exists" in status(a), status(a))
        check("stale save after delete: case not resurrected", a.evaluate("getRecord('cases', %s)" % json.dumps(cid)) is None)

        # Import validation, exercised through validateImportShape on a real export
        a.reload()
        wait_ready(a)
        a.evaluate("""async () => {
          let ws = await getAll('workspaces');
          if (!ws.length) { await putRecord('workspaces', {id: 'ws-h', name: 'W', createdAt: nowIso()}); ws = await getAll('workspaces'); }
          await putRecord('cases', {id: 'case-h', workspaceId: ws[0].id, title: 'T', question: 'Q', createdAt: nowIso(), updatedAt: nowIso()});
          await putRecord('journals', {id: 'j-h', caseId: 'case-h', confidence: 50, reviewDate: '2030-01-01', updatedAt: nowIso()});
        }""")
        env = a.evaluate("snapshot(false).then(toEnvelope)")
        norm = a.evaluate("(e) => normalizeImportData(e)", env)
        base = norm["data"]
        check("export validates", a.evaluate("(d) => validateImportShape(d)", base) == "")

        def bad(mut, label):
            d = json.loads(json.dumps(base))
            mut(d)
            err = a.evaluate("(d) => validateImportShape(d)", d)
            check("import rejects " + label, err != "", err)

        def add_opt(d):
            d["entities"]["optionSets"].append({"id": "o1", "caseId": d["entities"]["cases"][0]["id"], "name": "x", "score": 99})

        def add_assump(d):
            d["entities"]["assumptions"].append({"id": "as1", "caseId": d["entities"]["cases"][0]["id"], "statement": "x", "confidence": -5})

        def bad_journal_conf(d):
            d["entities"]["journals"][0]["confidence"] = 1000

        def bad_journal_date(d):
            d["entities"]["journals"][0]["reviewDate"] = "9999-99-99"

        def bad_order(d):
            cid = d["entities"]["cases"][0]["id"]
            d["entities"]["criteria"].append({"id": "c1", "caseId": cid, "name": "x", "weight": 5, "order": "abc"})

        def dup_rating(d):
            cid = d["entities"]["cases"][0]["id"]
            E = d["entities"]
            E["optionSets"].append({"id": "o2", "caseId": cid, "name": "o", "score": 0})
            E["criteria"].append({"id": "c2", "caseId": cid, "name": "c", "weight": 5, "order": 1})
            E["ratings"].append({"id": "r1", "caseId": cid, "optionId": "o2", "criterionId": "c2", "value": 3})
            E["ratings"].append({"id": "r2", "caseId": cid, "optionId": "o2", "criterionId": "c2", "value": 4})

        def dup_id(d):
            d["entities"]["cases"].append(dict(d["entities"]["cases"][0]))

        def unknown_store(d):
            d["entities"]["bogus"] = []

        def string_id(d):
            d["entities"]["cases"][0]["id"] = 5

        for fn, label in [(add_opt, "option score 99"), (add_assump, "assumption confidence -5"), (bad_journal_conf, "journal confidence 1000"),
                          (bad_journal_date, "journal bad review date"), (bad_order, "criterion order text"), (dup_rating, "duplicate rating pair"),
                          (dup_id, "duplicate case id"), (unknown_store, "unknown store"), (string_id, "numeric id")]:
            bad(fn, label)
        check("import rejects schema mismatch", a.evaluate("(d) => validateImportShape(Object.assign({}, d, {schemaVersion: 99}))", base) != "")

        # Full import through the UI, then check data replaced
        good = json.loads(json.dumps(env))
        a.set_input_files("#import-file", files=[{"name": "t.json", "mimeType": "application/json", "buffer": json.dumps(good).encode()}])
        a.wait_for_timeout(600)
        check("valid import is staged", a.evaluate("!document.getElementById('commit-import-btn').disabled"), status(a))
        # Oversize file
        a.set_input_files("#import-file", files=[{"name": "big.json", "mimeType": "application/json", "buffer": b" " * (5 * 1024 * 1024 + 10)}])
        a.wait_for_timeout(600)
        check("oversize file refused", "5 MB" in status(a), status(a))
        a.set_input_files("#import-file", files=[{"name": "x.json", "mimeType": "application/json", "buffer": b"{not json"}])
        a.wait_for_timeout(500)
        check("corrupt file refused, nothing changed", "Unreadable" in status(a) and len(rows(a, "cases")) >= 1, status(a))

        # Repair race: a parent created after the scan must not cause deletion
        a.evaluate("""async () => {
          const ws = await getAll('workspaces');
          await putRecord('cases', {id: 'case-orphan-test', workspaceId: ws[0].id, title: 't', question: '', createdAt: nowIso(), updatedAt: nowIso()});
          await putRecord('evidenceItems', {id: 'ev-live', caseId: 'case-orphan-test', citation: 'c', kind: 'k', notes: '', createdAt: nowIso()});
          await putRecord('evidenceItems', {id: 'ev-orphan', caseId: 'case-missing', citation: 'c', kind: 'k', notes: '', createdAt: nowIso()});
        }""")
        a.evaluate("deleteIfOrphan('evidenceItems', 'ev-live', [['cases', 'case-orphan-test']])")
        a.evaluate("deleteIfOrphan('evidenceItems', 'ev-orphan', [['cases', 'case-missing']])")
        ev = [r["id"] for r in rows(a, "evidenceItems")]
        check("guarded repair keeps a row whose parent exists", "ev-live" in ev)
        check("guarded repair removes a true orphan", "ev-orphan" not in ev)

        # Reset in B while A is open: A save is refused honestly
        a.reload()
        wait_ready(a)
        fresh_case(a)
        b.reload()
        wait_ready(b)
        b.evaluate("(async () => { for (const n of [...STORE_NAMES, 'backups']) await clearStore(n); })()")
        set_val(a, "#memo-title", "After reset")
        submit(a, "memo-form")
        check("save after reset in other tab: refused", "no longer exists" in status(a), status(a))
        check("save after reset: nothing resurrected", len(rows(a, "cases")) == 0)

        # Version change from another connection closes this one honestly
        a.reload()
        wait_ready(a)
        ver = a.evaluate("appState.db.version")
        b.evaluate("(v) => new Promise((res) => { const r = indexedDB.open('ledger-suite', v + 1); r.onupgradeneeded = () => {}; r.onsuccess = () => { r.result.close(); res(); }; r.onerror = () => res(); })", ver)
        a.wait_for_timeout(500)
        check("version change from another tab: message shown", "updated in another tab" in status(a), status(a))

        check("no uncaught page errors", not errors, errors)
        browser.close()
    fails = [n for n, ok in results if not ok]
    print("\n%d passed, %d failed" % (len(results) - len(fails), len(fails)))
    return 1 if fails else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default=DEFAULT_URL)
    sys.exit(run(ap.parse_args().url))
