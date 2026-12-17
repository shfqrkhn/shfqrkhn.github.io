"""ProjectPopQuiz 1.9.0 smoke (Playwright, chromium), on the built page.
1. Plain-text questions (.txt) load through the same checks as JSON, preview offers
   Save as JSON, the saved file is a valid question file, and the quiz starts.
2. A broken text file gives a line-numbered error.
3. Target recall: the engine gives longer gaps for lower targets, the choice is saved
   as pmquiz.retention, and a card that is not due at 90% is due at 95%."""
import functools, http.server, json, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
SITE = ROOT / "site"
PAGE = "courses/projectpopquiz-exams/index.html"
DAY = 86400000

GOOD = """Topic: Text set

Q: Which document authorizes a project?
A) Project charter
B) Risk register
C) Status report
D) Issue log
Answer: A
Explanation: The charter formally authorizes the project.

Q1. What does scope creep mean?
It is a common risk.
A) Uncontrolled growth of scope
B) A slow schedule
Answer: a
Explanation: Scope grows
without control.
"""

BAD = """Q: First question
A) One
B) Two
Answer: B
Explanation: Two.

Q: Second question
A) One
B) Two
"""


def main():
    res = []
    def ok(name, cond, info=""):
        res.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ("" if cond else " :: " + str(info)))
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    httpd = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(SITE)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{httpd.server_address[1]}/{PAGE}"
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(); ctx = b.new_context(accept_downloads=True); pg = ctx.new_page()
            errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(url); pg.wait_for_timeout(1500)

            # 1. good text file
            pg.set_input_files("#jsonFile", files=[{"name": "my-set.txt", "mimeType": "text/plain", "buffer": GOOD.encode()}])
            pg.click("#startFromFileBtn"); pg.wait_for_selector("#filePreview:not(.d-none)", timeout=5000)
            ok("preview topic", pg.inner_text("#previewTopic") == "Text set", pg.inner_text("#previewTopic"))
            ok("preview count", pg.inner_text("#previewCount") == "2 questions", pg.inner_text("#previewCount"))
            ok("continuation line joined", "What does scope creep mean? It is a common risk." in pg.inner_text("#previewList"))
            ok("Save as JSON shown", pg.is_visible("#previewSaveJson"))
            with pg.expect_download() as dl:
                pg.click("#previewSaveJson")
            d = dl.value
            data = json.loads(Path(d.path()).read_text(encoding="utf-8"))
            ok("download name", d.suggested_filename == "my-set.json", d.suggested_filename)
            q0, q1 = data["questions"]
            ok("json content", data.get("topic") == "Text set" and q0["correctAnswer"] == 0 and len(q0["choices"]) == 4
               and q0["explanation"].startswith("The charter") and q1["correctAnswer"] == 0 and q1["explanation"] == "Scope grows without control.", data)
            pg.click("#previewStart"); pg.wait_for_timeout(800)
            body = pg.inner_text("body")
            ok("quiz started", "Which document authorizes a project?" in body or "What does scope creep mean?" in body, body[:600])

            # 2. bad text file, and JSON hides Save as JSON
            pg.goto(url); pg.wait_for_timeout(1200)
            pg.set_input_files("#jsonFile", files=[{"name": "bad.txt", "mimeType": "text/plain", "buffer": BAD.encode()}])
            pg.click("#startFromFileBtn"); pg.wait_for_timeout(800)
            err = pg.inner_text("#jsonLoadError")
            ok("line-numbered error", "Line 7:" in err and "Answer:" in err, err)
            pg.set_input_files("#jsonFile", files=[{"name": "q.json", "mimeType": "application/json", "buffer": json.dumps(data).encode()}])
            pg.click("#startFromFileBtn"); pg.wait_for_selector("#filePreview:not(.d-none)", timeout=5000)
            ok("JSON file: no Save as JSON", not pg.is_visible("#previewSaveJson"))

            # 3. target recall
            ivl = pg.evaluate("""()=>{const F=window.OmnevumFSRS,ev=[{q:'1:deadbeef',t:1e12,r:3}];
              return [0.8,0.9,0.95].map(r=>F.replay(ev,r).get('1:deadbeef').intervalDays)}""")
            ok("lower target, longer gap", ivl[0] > ivl[1] > ivl[2], ivl)
            dflt = pg.evaluate("()=>window.OmnevumFSRS.replay([{q:'1:deadbeef',t:1e12,r:3}]).get('1:deadbeef').intervalDays")
            ok("default stays 0.9", dflt == ivl[1], (dflt, ivl))
            ago = (ivl[1] - 0.5) * DAY  # due at 95%, not yet at 90%
            pg.evaluate("""a=>{localStorage.setItem('pmquiz.save','1');localStorage.setItem('pmquiz.reviewlog',
              JSON.stringify({v:1,events:[{q:'1:deadbeef',d:1,t:Date.now()-a,r:3}]}))}""", ago)
            pg.reload(); pg.wait_for_timeout(1500)
            ok("select defaults to 90%", pg.input_value("#retention") == "0.9")
            ok("not due at 90%", pg.inner_text("#reviewStatus").startswith("0 due now"), pg.inner_text("#reviewStatus"))
            pg.select_option("#retention", "0.95"); pg.wait_for_timeout(300)
            ok("due at 95%", pg.inner_text("#reviewStatus").startswith("1 due now") and pg.is_enabled("#startReviewBtn"), pg.inner_text("#reviewStatus"))
            pg.reload(); pg.wait_for_timeout(1500)
            ok("choice kept", pg.input_value("#retention") == "0.95" and pg.evaluate("localStorage.getItem('pmquiz.retention')") == "0.95")
            pg.evaluate("localStorage.setItem('pmquiz.retention','0.5')"); pg.reload(); pg.wait_for_timeout(1200)
            ok("bad stored value falls back", pg.input_value("#retention") == "0.9")
            ok("no page errors", not errs, errs)
            b.close()
    finally:
        httpd.shutdown()
    print(f"{sum(res)}/{len(res)} passed")
    return 0 if all(res) else 1


if __name__ == "__main__":
    raise SystemExit(main())
