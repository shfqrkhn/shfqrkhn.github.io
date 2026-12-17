"""KD engine smoke: four-grade recall (Again, Hard, Good, Easy) with interval preview and
keys 1 to 4 on Self-Test cards; regrading on the same page replaces the earlier grade;
glossary terms join Practice What You Missed both ways round. Uses the built AmpAuditor course."""
import datetime as dt, functools, http.server, json, socketserver, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

SITE = Path(__file__).resolve().parents[3] / "site"
REL = "courses/ampauditor-energy-audit/index.html"


def main():
    res = []
    def ok(name, cond, info=""):
        res.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ("" if cond else " :: " + str(info)[:600]))
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    httpd = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(SITE)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{httpd.server_address[1]}/{REL}"
    today = dt.date.today()
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(); pg = b.new_page()
            errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(url + "#test"); pg.wait_for_timeout(1200)
            box = pg.locator(".q").first
            box.get_by_role("button", name="Show answer").click()
            labels = [box.locator("button.gr").nth(i).inner_text() for i in range(box.locator("button.gr").count())]
            ok("four grade buttons", len(labels) == 4 and [l.split()[0] for l in labels] == ["Again", "Hard", "Good", "Easy"], labels)
            ok("previews for a new card", "today" in labels[0] and "in 1 day" in labels[1] and "in 3 days" in labels[2] and "in 16 days" in labels[3], labels)
            box.get_by_role("button", name="Hide answer").focus(); pg.keyboard.press("3"); pg.wait_for_timeout(300)
            st = box.locator("p.mu[role=status]").first.inner_text()
            ok("key 3 marks good", "got it (good)" in st, st)
            qid = box.locator("button.gr").first.get_attribute("data-q")
            def stored():
                return pg.evaluate("""id=>{for(const k of Object.keys(localStorage)){if(k.endsWith('.progress')){const o=JSON.parse(localStorage.getItem(k));if(o&&o.qd&&o.qd[id])return [k,o.q[id],o.qd[id]]}}return null}""", qid)
            s1 = stored()
            ok("good schedules 3 days", s1 and s1[1] == "got" and s1[2]["d"] == str(today + dt.timedelta(days=3)), s1)
            box.locator("button.gr[data-g='4']").click(); pg.wait_for_timeout(300)
            s2 = stored()
            ok("regrade easy replaces good", s2 and s2[2]["d"] == str(today + dt.timedelta(days=16)) and s2[2].get("reps") == 1, s2)
            ok("easy pressed only", box.locator("button.gr[aria-pressed=true]").count() == 1 and box.locator("button.gr[data-g='4']").get_attribute("aria-pressed") == "true")
            box.locator("button.gr[data-g='1']").click(); pg.wait_for_timeout(300)
            s3 = stored()
            ok("again is due today", s3 and s3[1] == "review" and s3[2]["d"] == str(today), s3)
            # glossary in the queue: mark every question got and not yet due, then open Practice
            ids = pg.evaluate("()=>[...new Set([...document.querySelectorAll('button.gr[data-q]')].map(b=>b.dataset.q))]")
            key = s3[0]
            pg.evaluate("""([k,ids,d])=>{const o=JSON.parse(localStorage.getItem(k));ids.forEach(i=>{o.q[i]='got';o.qd[i]={b:2,d:d}});localStorage.setItem(k,JSON.stringify(o))}""", [key, ids, str(today + dt.timedelta(days=2))])
            pg.goto(url + "#drill"); pg.reload(); pg.wait_for_timeout(1200)
            qs = pg.locator(".q p[id^=qt-]").all_inner_texts()
            ok("glossary cards in practice", len(qs) >= 2 and any(q.startswith("Question: What does") for q in qs) and any(q.startswith("Question: Which term means") for q in qs), qs[:4])
            body = pg.inner_text("main")
            ok("practice mentions glossary", "glossary terms" in body)
            g0 = pg.locator(".q").first
            g0.get_by_role("button", name="Show answer").click(); g0.locator("button.gr[data-g='3']").click(); pg.wait_for_timeout(300)
            gid = g0.locator("button.gr").first.get_attribute("data-q")
            sv = pg.evaluate("([k,id])=>JSON.parse(localStorage.getItem(k)).qd[id]||null", [key, gid])
            ok("glossary card scheduled", gid.startswith(("gl-", "glr-")) and sv and sv["d"] == str(today + dt.timedelta(days=3)), [gid, sv])
            pg.goto(url + "#me"); pg.wait_for_timeout(800)
            me = pg.inner_text("main")
            ok("progress counts questions only", f"{len(ids)} got it" in me, me[:500])
            pg.set_viewport_size({"width": 360, "height": 740}); pg.goto(url + "#test"); pg.wait_for_timeout(800)
            pg.locator(".q").first.get_by_role("button", name="Show answer").click()
            ok("no overflow at 360px", pg.evaluate("()=>document.documentElement.scrollWidth<=innerWidth+1"))
            ok("no page errors", not errs, errs)
            b.close()
    finally:
        httpd.shutdown(); httpd.server_close()
    print("%d/%d" % (sum(res), len(res)))
    sys.exit(0 if all(res) else 1)


if __name__ == "__main__":
    main()
