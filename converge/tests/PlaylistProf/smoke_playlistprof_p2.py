"""PlaylistProf P2 rows: filter lessons by length (L3), cloze card from a transcript cue (L6), target recall and interval preview (L7).
Drives the built page (site/references/playlistprof-youtube-channels/index.html). Exit 0 only if all checks pass."""
import json, re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
url = (ROOT / "site/references/playlistprof-youtube-channels/index.html").as_uri()
ok_, errors = [], []


def check(name, cond, info=""):
    ok_.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ("" if cond else " :: " + str(info)))


VIDS = ["aaaaaaaaaaa", "bbbbbbbbbbb", "ccccccccccc", "ddddddddddd"]
LIB = {"schemaVersion": 1, "added": [], "hidden": [], "courses": [{"id": "crs_p2", "title": "Length course", "description": "", "items": [
    {"videoId": VIDS[0], "title": "Short one"}, {"videoId": VIDS[1], "title": "Medium one"},
    {"videoId": VIDS[2], "title": "Long one"}, {"videoId": VIDS[3], "title": "Unknown one"}]}]}
PROG = {"schemaVersion": 1, "videos": {
    VIDS[0]: {"positionSec": 0, "durationSec": 120, "completed": False},
    VIDS[1]: {"positionSec": 0, "durationSec": 600, "completed": False},
    VIDS[2]: {"positionSec": 0, "durationSec": 2400, "completed": False}}}
VTT = "WEBVTT\n\n00:00:01.000 --> 00:00:04.000\nThe determinant scales area. The determinant can be zero.\n\n00:00:05.000 --> 00:00:08.000\nRank matters.\n"


def titles(pg):
    return [t.split(". ", 1)[-1] for t in pg.locator("#courses-list-container ol.study-list > li .study-title").all_inner_texts()]


def main():
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 390, "height": 844})
        ctx.add_init_script("(s=>{ if (!sessionStorage.getItem('seeded')) { for (const k in s) localStorage.setItem(k, JSON.stringify(s[k])); sessionStorage.setItem('seeded','1'); } })(" + json.dumps({
            "playlistprof.library.v1": LIB, "playlistprof.progress.v1": PROG}) + ")")
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        pg.goto(url); pg.wait_for_selector("#tab-courses")

        # L3 filter by length
        pg.click("#tab-courses")
        sel = "#len-filter-crs_p2"
        pg.wait_for_selector(sel)
        check("filter has 6 choices and a label", pg.locator(sel + " option").count() == 6 and pg.locator("label[for='len-filter-crs_p2']").count() == 1)
        check("all four shown first", len(titles(pg)) == 4, titles(pg))
        pg.select_option(sel, "u5"); check("under 5 min", titles(pg) == ["Short one"], titles(pg))
        check("focus stays on the filter", pg.evaluate("document.activeElement && document.activeElement.id") == "len-filter-crs_p2")
        check("count message", "Showing 1 of 4" in pg.inner_text("#courses-list-container"), pg.inner_text("#courses-list-container")[:300])
        pg.select_option(sel, "5-15"); check("5 to 15 min", titles(pg) == ["Medium one"], titles(pg))
        pg.select_option(sel, "15-30"); check("15 to 30 min empty", titles(pg) == [] and "No lessons match" in pg.inner_text("#courses-list-container"))
        pg.select_option(sel, "o30"); check("over 30 min", titles(pg) == ["Long one"], titles(pg))
        pg.select_option(sel, "unk"); check("unknown length", titles(pg) == ["Unknown one"], titles(pg))
        pg.select_option(sel, "all"); check("all again", len(titles(pg)) == 4)
        check("lengthMatches edge: 300 s is 5 to 15", pg.evaluate("[PlaylistProf.lengthMatches('u5',299),PlaylistProf.lengthMatches('u5',300),PlaylistProf.lengthMatches('5-15',300),PlaylistProf.lengthMatches('o30',1800)]") == [True, False, True, True])

        # L6 cloze
        pg.click("#tab-notes")
        pg.fill("#vtt-paste-input", VTT); pg.click("#vtt-parse-btn")
        pg.wait_for_selector("#transcript-cue-list .cue-row")
        row = pg.locator("#transcript-cue-list .cue-row").first
        row.get_by_role("button", name=re.compile("cloze card", re.I)).click()
        inp = row.locator(".cloze-form input")
        check("suggests the longest word", inp.input_value() == "determinant", inp.input_value())
        inp.fill("nothere"); row.get_by_role("button", name="Add cloze card").click()
        check("missing words refused", "appear in the cue" in row.locator(".cloze-form .status-msg").inner_text())
        inp.fill("determinant"); row.get_by_role("button", name="Add cloze card").click()
        check("cloze saved status", "Saved cloze card" in pg.inner_text("#vtt-status") and "2 gaps" in pg.inner_text("#vtt-status"), pg.inner_text("#vtt-status"))
        cards = json.loads(pg.evaluate("localStorage.getItem('playlistprof.review.v1')"))["cards"]
        check("card prompt hides both words", cards and cards[-1]["prompt"] == "The [...] scales area. The [...] can be zero." and cards[-1]["answer"].startswith("The determinant scales"), cards)
        check("hiding everything refused", pg.evaluate("PlaylistProf.makeCloze('Rank', 'rank')") is None)
        check("case-insensitive", pg.evaluate("PlaylistProf.makeCloze('Rank matters', 'RANK').prompt") == "[...] matters")

        # L7 target recall and interval preview
        pg.click("#tab-review")
        check("default 90", pg.input_value("#review-retention") == "0.9")
        def good_days():
            pg.click("#review-show-answer")
            t = pg.locator("[data-fsrs-rate='3']").inner_text()
            return int(re.search(r"\((\d+)d\)", t).group(1))
        pg.wait_for_selector("#review-show-answer")
        d90 = good_days()
        pg.select_option("#review-retention", "0.8"); pg.wait_for_selector("#review-show-answer")
        d80 = good_days()
        pg.select_option("#review-retention", "0.95"); pg.wait_for_selector("#review-show-answer")
        d95 = good_days()
        check("lower target gives longer gap", d80 > d90 > d95, (d80, d90, d95))
        check("button names the gap for screen readers", "next review in" in (pg.locator("[data-fsrs-rate='3']").get_attribute("aria-label") or ""))
        check("choice stored in prefs", json.loads(pg.evaluate("localStorage.getItem('playlistprof.prefs.v1')")).get("targetRetention") == 0.95)
        backup = pg.evaluate("PlaylistProf.exportBackupObject()")
        check("choice is in the backup", backup["keys"]["playlistprof.prefs.v1"]["targetRetention"] == 0.95)
        json.loads(json.dumps(backup))
        pg.reload(); pg.click("#tab-review")
        check("choice survives reload", pg.input_value("#review-retention") == "0.95")
        pg.evaluate("localStorage.setItem('playlistprof.prefs.v1', JSON.stringify({schemaVersion:1,targetRetention:0.5}))")
        pg.reload(); pg.click("#tab-review")
        check("bad stored value falls back to 90", pg.input_value("#review-retention") == "0.9")
        pg.evaluate("localStorage.setItem('playlistprof.prefs.v1', '[1,2')")
        pg.reload(); pg.click("#tab-review")
        check("broken prefs do not crash", pg.input_value("#review-retention") == "0.9")
        check("no overflow at 390", pg.evaluate("document.documentElement.scrollWidth <= 390"), pg.evaluate("document.documentElement.scrollWidth"))
        b.close()
    check("no page errors", not errors, errors)
    n = sum(ok_); print(f"{n}/{len(ok_)} PASS"); return 0 if n == len(ok_) else 1


if __name__ == "__main__":
    sys.exit(main())
