"""PlaylistProf Phase 10 rows: course CSV export (L4), daily goal and streak (L8), review heat map (L9).
Drives the built page (site/references/playlistprof-youtube-channels/index.html) at 390 and 1280 wide.
Exit 0 only if all checks pass. Synthetic data only; external requests are blocked."""
import csv, io, json, re, sys
from datetime import datetime, timedelta
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
url = (ROOT / "site/references/playlistprof-youtube-channels/index.html").as_uri()
ok_, errors = [], []


def check(name, cond, info=""):
    ok_.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ("" if cond else " :: " + str(info)))


V = ["aaaaaaaaaaa", "bbbbbbbbbbb", "ccccccccccc"]
LIB = {"schemaVersion": 1, "added": [], "hidden": [], "courses": [{"id": "crs_p10", "title": "Maths, part 1", "description": "", "items": [
    {"videoId": V[0], "title": "Vectors, matrices and \"fields\""}, {"videoId": V[1], "title": "=SUM(A1)"}, {"videoId": V[2], "title": "Plain lesson"}]}]}
PROG = {"schemaVersion": 1, "videos": {V[0]: {"positionSec": 0, "durationSec": 600, "completed": False}, V[2]: {"positionSec": 0, "durationSec": 90, "completed": False}}}
OLD_REVIEW = {"schemaVersion": 1, "cards": [{"id": "c1", "prompt": "Q1", "answer": "A1"}, {"id": "c2", "prompt": "Q2", "answer": "A2"}]}


def day(offset=0):
    return (datetime.now() + timedelta(days=offset)).strftime("%Y-%m-%d")


def main():
    with sync_playwright() as p:
        b = p.chromium.launch()
        for width, height in [(390, 844), (1280, 800)]:
            ctx = b.new_context(viewport={"width": width, "height": height}, accept_downloads=True)
            ctx.route("http**", lambda r: r.abort())
            ctx.add_init_script("(s=>{ if (!sessionStorage.getItem('seeded')) { for (const k in s) localStorage.setItem(k, JSON.stringify(s[k])); sessionStorage.setItem('seeded','1'); } })(" + json.dumps({
                "playlistprof.library.v1": LIB, "playlistprof.progress.v1": PROG, "playlistprof.review.v1": OLD_REVIEW}) + ")")
            pg = ctx.new_page(); pg.set_default_timeout(6000)
            pg.on("pageerror", lambda e: errors.append(str(e)))
            pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            pg.goto(url); pg.wait_for_selector("#tab-courses")
            tag = f"[{width}] "

            # old save opens, no activity key is created just by opening
            check(tag + "old save opens without an activity record", pg.evaluate("localStorage.getItem('playlistprof.activity.v1')") is None)

            # L4 CSV
            pg.click("#tab-courses")
            btn = pg.get_by_role("button", name=re.compile("as CSV"))
            check(tag + "export button 44px", btn.bounding_box()["height"] >= 43.5)
            with pg.expect_download() as d:
                btn.click()
            raw = Path(d.value.path()).read_bytes().decode("utf-8")
            rows = list(csv.reader(io.StringIO(raw, newline="")))
            check(tag + "csv header", rows[0] == ["position", "title", "duration_seconds", "url"], rows[:1])
            check(tag + "csv keeps order and urls", [r[3] for r in rows[1:]] == ["https://www.youtube.com/watch?v=" + v for v in V], rows)
            check(tag + "comma and quotes in a title survive", rows[1][1] == 'Vectors, matrices and "fields"', rows[1])
            check(tag + "formula-looking title is neutralised", rows[2][1] == "'=SUM(A1)", rows[2])
            check(tag + "durations", [r[2] for r in rows[1:]] == ["600", "", "90"], rows)
            check(tag + "positions", [r[0] for r in rows[1:]] == ["1", "2", "3"])
            check(tag + "csv file name", d.value.suggested_filename.endswith(".csv"), d.value.suggested_filename)
            check(tag + "status says exported", "as CSV" in pg.inner_text("#course-status"), pg.inner_text("#course-status"))
            check(tag + "export left saved data alone", json.loads(pg.evaluate("localStorage.getItem('playlistprof.library.v1')")) == LIB)

            # L8 goal and streak (pure logic first)
            check(tag + "pausing adds zero watch time", pg.evaluate("PlaylistProf.watchDelta(10, 310, true)") == 0)
            check(tag + "a seek adds zero watch time", pg.evaluate("[PlaylistProf.watchDelta(10, 310, false), PlaylistProf.watchDelta(310, 5, false)]") == [0, 0])
            check(tag + "normal playback adds time", abs(pg.evaluate("PlaylistProf.watchDelta(10, 10.25, false)") - 0.25) < 1e-9)
            pg.click("#tab-review")
            summary = pg.inner_text("#goal-summary")
            check(tag + "goal summary at zero", "0 of 20 min" in summary and "0 of 10 cards" in summary and "Streak: 0 days" in summary, summary)
            pg.evaluate("PlaylistProf.recordActivity(Date.now(), 25 * 60, 0)")
            pg.evaluate("document.querySelector('#tab-courses').click(); document.querySelector('#tab-review').click()")
            pg.reload(); pg.click("#tab-review")
            summary = pg.inner_text("#goal-summary")
            check(tag + "watch goal met and streak 1", "25 of 20 min watched (goal met)" in summary and "Streak: 1 day." in summary, summary)
            # past days: two earlier days meeting the card goal make a three-day streak
            seeded = {"schemaVersion": 1, "days": {day(0): {"sec": 1500, "cards": 0}, day(-1): {"sec": 0, "cards": 12}, day(-2): {"sec": 1300, "cards": 0}, day(-4): {"sec": 3000, "cards": 40}}}
            pg.evaluate("v => localStorage.setItem('playlistprof.activity.v1', JSON.stringify(v))", seeded)
            pg.reload(); pg.click("#tab-review")
            check(tag + "streak stops at a missed day", "Streak: 3 days." in pg.inner_text("#goal-summary"), pg.inner_text("#goal-summary"))
            # goal inputs
            pg.fill("#goal-min", "30"); pg.press("#goal-min", "Tab")
            check(tag + "goal change stored in prefs", json.loads(pg.evaluate("localStorage.getItem('playlistprof.prefs.v1')")).get("goalMin") == 30)
            check(tag + "higher goal changes the summary", "of 30 min" in pg.inner_text("#goal-summary") and "Streak: 1 day." in pg.inner_text("#goal-summary"), pg.inner_text("#goal-summary"))
            pg.fill("#goal-min", "0"); pg.press("#goal-min", "Tab")
            check(tag + "bad goal falls back", pg.input_value("#goal-min") == "20", pg.input_value("#goal-min"))
            check(tag + "goal labels", pg.locator("label[for=goal-min]").count() == 1 and pg.locator("label[for=goal-cards]").count() == 1)
            check(tag + "goal inputs 44px", pg.locator("#goal-min").bounding_box()["height"] >= 43.5)
            check(tag + "summary is a live region", pg.get_attribute("#goal-summary", "aria-live") == "polite")

            # rating a card counts it
            pg.evaluate("localStorage.removeItem('playlistprof.activity.v1')")
            pg.reload(); pg.click("#tab-review")
            pg.click("#review-show-answer"); pg.locator("[data-fsrs-rate='3']").click()
            pg.wait_for_selector("#review-show-answer")
            pg.click("#review-show-answer"); pg.locator("[data-fsrs-rate='3']").click()
            act = json.loads(pg.evaluate("localStorage.getItem('playlistprof.activity.v1')"))
            check(tag + "two ratings stored under today", act["days"][day(0)]["cards"] == 2, act)
            check(tag + "summary shows two cards", "2 of 10 cards" in pg.inner_text("#goal-summary"), pg.inner_text("#goal-summary"))

            # L9 heat map: two reviews before midnight are one day, the next day is separate
            check(tag + "day key is local and padded", pg.evaluate("PlaylistProf.dayKey(new Date(2026, 0, 5, 23, 59).getTime())") == "2026-01-05")
            late = pg.evaluate("""() => { const a = new Date(2026, 0, 5, 23, 10).getTime(), b = new Date(2026, 0, 5, 23, 55).getTime(), c = new Date(2026, 0, 6, 0, 5).getTime();
                localStorage.removeItem('playlistprof.activity.v1');
                PlaylistProf.recordActivity(a, 0, 1); PlaylistProf.recordActivity(b, 0, 1); PlaylistProf.recordActivity(c, 0, 1);
                return JSON.parse(localStorage.getItem('playlistprof.activity.v1')).days; }""")
            check(tag + "two before midnight make one day, next is separate", late == {"2026-01-05": {"sec": 0, "cards": 2}, "2026-01-06": {"sec": 0, "cards": 1}}, late)
            pg.evaluate("v => localStorage.setItem('playlistprof.activity.v1', JSON.stringify(v))", {"schemaVersion": 1, "days": {day(0): {"sec": 0, "cards": 4}, day(-1): {"sec": 0, "cards": 12}, day(-9): {"sec": 0, "cards": 1}, "junk": {"cards": 5}, day(-3): "bad"}})
            pg.reload(); pg.click("#tab-review")
            cells = pg.locator("#review-heat td[data-day]")
            n = cells.count()
            check(tag + "heat map covers 12 weeks", 78 <= n <= 84, n)
            check(tag + "today cell shows its count", pg.locator(f"#review-heat td[data-day='{day(0)}']").get_attribute("data-cards") == "4")
            check(tag + "levels differ", pg.locator(f"#review-heat td[data-day='{day(-1)}']").get_attribute("class") == "heat-4" and pg.locator(f"#review-heat td[data-day='{day(0)}']").get_attribute("class") == "heat-2")
            check(tag + "cells have a text label", "12 cards" in (pg.locator(f"#review-heat td[data-day='{day(-1)}']").get_attribute("aria-label") or ""))
            check(tag + "junk days ignored", pg.locator("#review-heat td[data-day='junk']").count() == 0)
            check(tag + "heat map has a caption and weekday headers", pg.locator("#review-heat caption").count() == 1 and pg.locator("#review-heat th[scope=row]").count() == 7)
            check(tag + "heat map fits", pg.evaluate("(() => { const r = document.getElementById('review-heat').getBoundingClientRect(); return r.right <= innerWidth && r.left >= 0; })()"))

            # backup and restore carry the activity
            bk = pg.evaluate("PlaylistProf.exportBackupObject()")
            check(tag + "activity is in the backup", "playlistprof.activity.v1" in bk["keys"])
            json.loads(json.dumps(bk))
            pg.evaluate("localStorage.removeItem('playlistprof.activity.v1')")
            res = pg.evaluate("t => PlaylistProf.restoreBackupText(t)", json.dumps(bk))
            check(tag + "restore brings it back", res["ok"] and pg.evaluate("!!localStorage.getItem('playlistprof.activity.v1')"), res)
            pg.evaluate("localStorage.setItem('playlistprof.activity.v1', '[1,2')")
            pg.reload(); pg.click("#tab-review")
            check(tag + "broken activity does not crash", "Streak: 0 days" in pg.inner_text("#goal-summary"))

            # keyboard: goal field reachable, no overflow
            pg.focus("#goal-min")
            check(tag + "goal field takes focus", pg.evaluate("document.activeElement.id") == "goal-min")
            check(tag + "no overflow", pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), pg.evaluate("document.documentElement.scrollWidth"))
            ctx.close()
        b.close()
    check("no page errors", not errors, errors)
    n = sum(ok_); print(f"{n}/{len(ok_)} PASS"); return 0 if n == len(ok_) else 1


if __name__ == "__main__":
    sys.exit(main())
