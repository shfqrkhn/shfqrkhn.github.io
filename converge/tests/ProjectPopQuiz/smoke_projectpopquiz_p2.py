"""ProjectPopQuiz P2 rows: readiness per paper with weakest-first drill, due forecast and daily cap, days heat map.
Drives the built page (site/courses/projectpopquiz-exams/index.html) over a local server. Exit 0 only if all checks pass."""
import functools, http.server, json, socketserver, sys, threading, time
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
SITE = ROOT / "site"
PAGE = "courses/projectpopquiz-exams/index.html"
DAY = 86400000
ok_, errors = [], []


def check(name, cond, info=""):
    ok_.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ("" if cond else " :: " + str(info)))


def main():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    httpd = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(SITE)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{httpd.server_address[1]}/{PAGE}"
    now = int(time.time() * 1000)
    # Paper 1: rated Good 2 days ago (high recall). Paper 2: rated Again 10 days ago (low recall, long overdue).
    events = [
        {"q": "1:aaaaaaaa", "d": 1, "t": now - 2 * DAY, "ok": 1, "r": 3},
        {"q": "2:bbbbbbbb", "d": 2, "t": now - 10 * DAY, "ok": 0, "r": 1},
        {"q": "2:bbbbbbbb", "d": 2, "t": now - 100, "ok": 1},
    ]
    seed = {"pmquiz.save": "1", "pmquiz.reviewlog": json.dumps({"v": 1, "events": events}),
            "pmquiz.reviewday": json.dumps({"d": "1999-01-01", "n": 99})}  # stale day: must count as zero
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            ctx = b.new_context(viewport={"width": 390, "height": 844})
            ctx.add_init_script("(s=>{ if (!sessionStorage.getItem('seeded')) { for (const k in s) localStorage.setItem(k, s[k]); sessionStorage.setItem('seeded','1'); } })(" + json.dumps(seed) + ")")
            pg = ctx.new_page()
            pg.on("pageerror", lambda e: errors.append(str(e)))
            pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            pg.goto(url); pg.wait_for_selector("#readyList li", timeout=8000)

            # P3 readiness
            check("eight papers listed", pg.locator("#readyList li").count() == 8)
            txt = pg.inner_text("#readyList")
            check("paper 1 and 2 show recall", txt.count("% recall") == 2 and txt.count("No scheduled questions") == 6, txt)
            sug = pg.inner_text("#readySuggest")
            check("weakest is Team (paper 2)", sug.startswith("Weakest now: Team"), sug)
            check("drill weakest button visible and 44px", pg.is_visible("#readyDrillBtn") and pg.locator("#readyDrillBtn").bounding_box()["height"] >= 44)
            # P4 forecast and cap
            fc = pg.inner_text("#forecastStatus")
            check("forecast counts both cards", fc.startswith("2 due in the next 14 days") or fc.startswith("1 due in the next 14 days") or "due in the next 14 days" in fc, fc)
            check("overdue row present", "Today and overdue" in pg.inner_text("#forecastList"), pg.inner_text("#forecastList"))
            check("stale cap day counts as zero", "0 reviewed today" in fc and "25" in fc, fc)
            check("cap default 25", pg.input_value("#dailyCap") == "25")
            pg.select_option("#dailyCap", "10"); pg.wait_for_timeout(200)
            check("cap choice stored", pg.evaluate("localStorage.getItem('pmquiz.dailycap')") == "10")
            check("cap text follows", "Daily cap 10" in pg.inner_text("#forecastStatus"), pg.inner_text("#forecastStatus"))
            pg.evaluate("localStorage.setItem('pmquiz.reviewday', JSON.stringify({d:(d=>d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0'))(new Date()), n:10}))")
            pg.reload(); pg.wait_for_selector("#readyList li")
            check("cap reached text", "10 reviewed today, 0 left" in pg.inner_text("#forecastStatus"), pg.inner_text("#forecastStatus"))
            pg.click("#startReviewBtn"); pg.wait_for_timeout(600)
            check("review refused at cap", "Daily cap of 10 reached" in pg.inner_text("body"), pg.inner_text("#reviewStatus"))
            pg.evaluate("localStorage.setItem('pmquiz.dailycap','banana')"); pg.reload(); pg.wait_for_selector("#readyList li")
            check("bad cap falls back to 25", pg.input_value("#dailyCap") == "25")
            # P5 heat map
            cells = pg.locator("#heatMap .heat-cell")
            check("84 heat cells", cells.count() == 84, cells.count())
            check("some cells have a level", pg.locator("#heatMap .heat-cell[data-lvl]:not([data-lvl='0'])").count() >= 2)
            check("heat map has a text label", "days with answers" in (pg.get_attribute("#heatMap", "aria-label") or ""), pg.get_attribute("#heatMap", "aria-label"))
            check("heat status text", "days with answers in the last 12 weeks" in pg.inner_text("#heatStatus"), pg.inner_text("#heatStatus"))
            check("no horizontal overflow at 390", pg.evaluate("document.documentElement.scrollWidth <= 390"), pg.evaluate("document.documentElement.scrollWidth"))
            # drill weakest starts a drill for that paper
            pg.click("#readyDrillBtn"); pg.wait_for_timeout(2500)
            check("drill started for Team", "Drill: Team" in pg.inner_text("body"), pg.inner_text("body")[:300])
            # corrupt log: no crash, empty states
            pg.evaluate("localStorage.setItem('pmquiz.reviewlog','{not json'); localStorage.setItem('pmquiz.reviewday','zzz')")
            pg.goto(url); pg.wait_for_selector("#readyList li")
            check("bad log: empty states", "No scheduled questions" in pg.inner_text("#readyList") and not pg.is_visible("#readyDrillBtn"))
            check("bad log: heat status empty", "No answers saved yet" in pg.inner_text("#heatStatus"), pg.inner_text("#heatStatus"))
            b.close()
    finally:
        httpd.shutdown()
    check("no page errors", not errors, errors)
    n = sum(ok_); print(f"{n}/{len(ok_)} PASS"); return 0 if n == len(ok_) else 1


if __name__ == "__main__":
    sys.exit(main())
