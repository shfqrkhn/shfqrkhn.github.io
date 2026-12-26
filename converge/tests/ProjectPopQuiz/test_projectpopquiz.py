"""Playwright harness for ProjectPopQuiz storage. Usage: python test_projectpopquiz.py [--url URL]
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
    URL = serve_until_exit("APPS-WORK-ProjectPopQuiz-v*.html")
res = []


def check(name, ok, info=""):
    res.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + (" | " + str(info) if info else ""))


def ev(i, n, ok=1):
    return {"q": "1:%08x" % i, "d": 1, "t": 1700000000000 + n, "ok": ok}


def stored(pg):
    return pg.evaluate("JSON.parse(localStorage.getItem('pmquiz.reviewlog')||'null')")


def backups(pg):
    return pg.evaluate("Object.keys(localStorage).filter(k=>k.indexOf('pmquiz.reviewlog_backup_')===0)")


with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(); A = ctx.new_page()
    errs = []
    A.on("pageerror", lambda e: errs.append(str(e)))
    A.goto(URL); A.wait_for_timeout(1500)
    # Help names every key
    txt = A.evaluate("document.body.textContent")
    for k in ["pmquiz.look", "pmquiz.save", "pmquiz.reviewlog", "pmquiz.reviewlog_backup_", "hub.prefs.v1"]:
        check("Help names " + k, k in txt)
    A.evaluate("localStorage.setItem('pmquiz.save','1')")
    # single tab
    A.evaluate("PMQ_LOG.add(%s); PMQ_LOG.persist()" % json.dumps(ev(1, 1)))
    check("single tab write", len(stored(A)["events"]) == 1)
    # two tabs, different records
    B = ctx.new_page(); B.goto(URL); B.wait_for_timeout(1500)
    B.evaluate("PMQ_LOG.pull()")
    check("tab B sees A's event after pull", B.evaluate("PMQ_LOG.size()") == 1)
    A.evaluate("PMQ_LOG.add(%s); PMQ_LOG.persist()" % json.dumps(ev(2, 2)))
    B.evaluate("PMQ_LOG.add(%s); PMQ_LOG.persist()" % json.dumps(ev(3, 3)))
    check("stale tab write keeps both tabs' events", len(stored(B)["events"]) == 3, len(stored(B)["events"]))
    B.evaluate("PMQ_LOG.persist(); PMQ_LOG.persist()")
    check("idempotent persist (no duplicates)", len(stored(B)["events"]) == 3)
    A.wait_for_timeout(300)
    check("storage event refreshed tab A", A.evaluate("PMQ_LOG.size()") == 3, A.evaluate("PMQ_LOG.size()"))
    # delete in A, stale B
    A.evaluate("PMQ_LOG.clear()"); B.wait_for_timeout(300)
    check("clear in A empties B memory", B.evaluate("PMQ_LOG.size()") == 0)
    B.evaluate("PMQ_LOG.add(%s); PMQ_LOG.persist()" % json.dumps(ev(4, 4)))
    check("deleted records not resurrected", len(stored(B)["events"]) == 1)
    # storage empty in other tab (key removed externally, no event handled) then write
    A.evaluate("localStorage.removeItem('pmquiz.reviewlog')"); A.evaluate("PMQ_LOG.persist()")
    check("empty storage then write", stored(A) is not None)
    # corrupt storage keeps a backup
    A.evaluate("localStorage.setItem('pmquiz.reviewlog','{not json')")
    A.evaluate("PMQ_LOG.add(%s); PMQ_LOG.persist()" % json.dumps(ev(5, 5)))
    check("corrupt value backed up", len(backups(A)) == 1 and A.evaluate("localStorage.getItem('%s')" % backups(A)[0]) == "{not json")
    check("notice says copy kept", "copy was kept" in A.evaluate("PMQ_LOG.notice()"))
    # newer schema kept
    A.evaluate("localStorage.setItem('pmquiz.reviewlog', JSON.stringify({v:99,events:[]}))")
    A.evaluate("PMQ_LOG.add(%s); PMQ_LOG.persist()" % json.dumps(ev(6, 6)))
    check("newer schema backed up", len(backups(A)) == 2)
    # failed write keeps old value
    before = A.evaluate("localStorage.getItem('pmquiz.reviewlog')")
    r = A.evaluate("""()=>{const o=Storage.prototype.setItem;Storage.prototype.setItem=function(){throw new DOMException('q','QuotaExceededError')};
      try{PMQ_LOG.add(%s);return PMQ_LOG.persist()}finally{Storage.prototype.setItem=o}}""" % json.dumps(ev(7, 7)))
    check("failed write returns false and flags unsaved", r is False and A.evaluate("PMQ_LOG.unsaved()") is True)
    check("failed write kept old stored value", A.evaluate("localStorage.getItem('pmquiz.reviewlog')") == before)
    A.evaluate("PMQ_LOG.persist()")
    check("recovers after storage works", A.evaluate("PMQ_LOG.unsaved()") is False)
    # validation of events
    bad = {
        "NaN-like t": dict(ev(1, 1), t=None), "huge t": dict(ev(1, 1), t=1e20), "negative t": dict(ev(1, 1), t=-5),
        "unknown key": dict(ev(1, 1), x=1), "bad q": dict(ev(1, 1), q="zz"), "d mismatch": dict(ev(1, 1), d=2),
        "bad rating": dict(ev(1, 1), r=9), "float t": dict(ev(1, 1), t=1.5), "string t": dict(ev(1, 1), t="1700000000000"),
        "no result": {"q": "1:00000001", "d": 1, "t": 1700000000000},
    }
    for k, e in bad.items():
        check("valid() rejects " + k, A.evaluate("e=>PMQ_LOG.valid(e)", e) is False)
    # import via UI
    A.evaluate("localStorage.removeItem('pmquiz.reviewlog'); localStorage.setItem('pmquiz.save','1')")
    A.reload(); A.wait_for_timeout(1500)
    if not A.evaluate("document.getElementById('saveProgress').checked"):
        A.evaluate("document.getElementById('saveProgress').click()")

    def imp(obj):
        A.set_input_files("#importLog", files=[{"name": "l.json", "mimeType": "application/json", "buffer": json.dumps(obj).encode()}])
        A.wait_for_timeout(500)
        return A.evaluate("document.getElementById('logStatus').textContent")
    env = lambda evs: {"app": "pm-certification-quiz", "schemaVersion": 1, "data": {"events": evs}}
    check("import rejects bad entry whole", "not valid" in imp(env([ev(1, 1), dict(ev(2, 2), t=1e20)])) and A.evaluate("PMQ_LOG.size()") == 0)
    check("import rejects other app", "Not from this app" in imp({"app": "x", "schemaVersion": 1, "data": {"events": []}}))
    check("import rejects newer schema", "newer" in imp({"app": "pm-certification-quiz", "schemaVersion": 5, "data": {"events": []}}))
    A.set_input_files("#importLog", files=[{"name": "l.json", "mimeType": "application/json", "buffer": b'{"__proto__":{"x":1},"app":"pm-certification-quiz","schemaVersion":1,"data":{"events":[]}}'}])
    A.wait_for_timeout(500)
    check("import rejects __proto__ key", "Not a review log" in A.evaluate("document.getElementById('logStatus').textContent"))
    s1 = imp(env([ev(1, 1), ev(2, 2)]))
    check("valid import works", "Imported 2" in s1 and len(stored(A)["events"]) == 2, s1)
    s2 = imp(env([ev(1, 1), ev(2, 2)]))
    check("re-import does not duplicate", "Imported 0" in s2 and len(stored(A)["events"]) == 2, s2)
    A.reload(); A.wait_for_timeout(1500)
    check("reload keeps log", A.evaluate("PMQ_LOG.load(), PMQ_LOG.size()") == 2)
    # FSRS cap behaviour
    r = A.evaluate("""()=>{const evs=[];let t=1700000000000;for(let i=0;i<60;i++){evs.push({q:'1:00000001',t:t,r:4});t+=PMQ_FSRS.interval(1e9)*86400000/50}
      const c=[...PMQ_FSRS.replay(evs).values()][0];return {s:c.s,due:c.due,fin:Number.isFinite(c.s)&&Number.isFinite(c.due),maxIv:PMQ_FSRS.interval(1e12)}}""")
    check("FSRS interval capped at 36500 days, values finite", r["fin"] and r["maxIv"] == 36500, r)
    r = A.evaluate("""()=>{const evs=[{q:'1:00000002',t:1700000000000,r:2.5},{q:'1:00000003',t:1700000000000,r:3}];
      const m=PMQ_FSRS.replay(evs);return {n:m.size,has2:m.has('1:00000002'),due:m.get('1:00000003').due}}""")
    check("FSRS ignores a fractional rating (no NaN due)", r["n"] == 1 and not r["has2"] and isinstance(r["due"], (int, float)) and r["due"] == r["due"], r)
    check("no page errors", not errs, errs[:2])
    b.close()
print("RESULT", "ALL PASS" if all(res) else "FAILURES", sum(res), "/", len(res))
sys.exit(0 if all(res) else 1)
