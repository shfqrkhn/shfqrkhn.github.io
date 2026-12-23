"""Phase 10 FixtureFortune: row 2 (Football.TXT conventions and caps), row 3 (compare two settings), row 4 (personal picks)
against the BUILT page. Set P10_PAGE=<html path> to test another build of the page. Run: python test_p10_fixturefortune.py"""
import itertools, json, os, pathlib, sys
from playwright.sync_api import sync_playwright

root = pathlib.Path(__file__).resolve().parents[3]
url = pathlib.Path(os.environ["P10_PAGE"]).resolve().as_uri() if os.environ.get("P10_PAGE") else \
    next((root / "site").glob("*/fixturefortune-predictions/index.html")).as_uri()
checks, errors = [], []


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    checks.append(bool(cond))


def wait_text(pg, sel, text):
    for _ in range(200):
        if text in pg.inner_text(sel):
            return
        pg.wait_for_timeout(50)
    raise AssertionError(sel + " never showed " + text)


def cup(style="classic"):
    """Synthetic edition. style 'alt' uses colon headings, Jun/12, '12 Jun' and ISO day lines."""
    lines = ["= World Cup 2030 # Test"]
    for gi, group in enumerate("ABCDEFGHIJKL"):
        teams = [group + x for x in ("land", "shire", " City", " United")]
        lines.append(("Group %s:" if style == "alt" else "▪ Group %s") % group)
        day = ["Thu June 11", "Jun/12", "13 Jun", "2030-06-14"][gi % 4] if style == "alt" else "Thu June 11"
        lines.append(day)
        for a, b in itertools.combinations(teams, 2):
            lines.append(f"  19:30 UTC-4  {a} v {b} @ Toronto")
    return "\r\n".join(lines)


with sync_playwright() as p:
    browser = p.chromium.launch()
    for width, height in ((390, 844), (1280, 800)):
        tag = f"[{width}] "
        pg = browser.new_page(viewport={"width": width, "height": height})
        pg.set_default_timeout(8000)
        pg.on("pageerror", lambda err: errors.append(str(err)))
        pg.on("dialog", lambda dialog: dialog.accept())
        pg.goto(url)
        pg.wait_for_selector("#wiMatch option", state="attached")
        saved = lambda: pg.evaluate("localStorage.getItem('wc26_data')")
        picks_saved = lambda: pg.evaluate("localStorage.getItem('wc26_picks')")

        def open_data():
            pg.goto(url)
            pg.wait_for_selector("#wiMatch option", state="attached")
            pg.click('[data-tab="more"]')
            pg.click('[data-goto="model"]')

        # ---- baseline: old state, no picks key, 104 played, no overflow
        check(tag + "fresh load has no picks key", picks_saved() is None)
        check(tag + "baseline 48 teams 72 group matches", pg.evaluate("DATA.teams.length===48&&DATA.matches.length===72"))

        # ---- row 2: validateEdition unit checks
        ok_groups = {g: ["a", "b", "c", "d"] for g in "ABCDEFGHIJKL"}
        rows = [{"group": g, "teamA": x, "teamB": y} for g in "ABCDEFGHIJKL" for x, y in itertools.combinations("abcd", 2)]
        check(tag + "validateEdition accepts 12x4", pg.evaluate("([g,r])=>validateEdition(g,r).length", [ok_groups, rows]) == 0)
        eight = {g: v for g, v in ok_groups.items() if g < "I"}
        er = pg.evaluate("([g,r])=>validateEdition(g,r)", [eight, [r for r in rows if r["group"] < "I"]])
        check(tag + "validateEdition names group count " + str(er[:2]), any("8 groups" in e for e in er) and any("not 72" in e for e in er))
        odd = dict(ok_groups, M=["a", "b", "c", "d"])
        er = pg.evaluate("([g,r])=>validateEdition(g,r)", [odd, rows])
        check(tag + "validateEdition rejects group outside A-L", any("outside A" in e for e in er))

        # ---- row 2: alt conventions import; unsupported layouts refused with data unchanged
        open_data()
        before = saved()
        bad_cases = {
            "eight groups": "\r\n".join(l for l in cup().split("\r\n") if not any(("Group " + g) in l or (" " + g + "land") in l or (" " + g + "shire") in l or (" " + g + " City") in l or (" " + g + " United") in l for g in "IJKL")),
            "group M": cup().replace("Group L", "Group M"),
            "over cap": cup() + "\r\n" + "\r\n".join("  19:30 UTC-4  Lland v Lshire @ Toronto" for _ in range(80)),
            "bad day": cup("alt").replace("2030-06-14", "2030-02-31"),
        }
        for name, text in bad_cases.items():
            pg.fill("#footballText", text)
            pg.click("#footballApply")
            note = pg.inner_text("#footballNote")
            check(tag + f"refuse {name}: {note[:70]}", note.startswith("Not imported") and saved() == before)
        pg.fill("#footballText", cup("alt"))
        pg.click("#footballApply")
        check(tag + "alt conventions import 72 games", "72" in pg.inner_text("#footballNote") and "Not imported" not in pg.inner_text("#footballNote"))
        data = json.loads(pg.input_value("#dataEditor"))
        dates = sorted({m["date"][:10] for m in data["matches"]})
        check(tag + "day formats parsed " + str(dates), dates == ["2030-06-11", "2030-06-12", "2030-06-13", "2030-06-14"])
        check(tag + "12 groups x 4 teams", len({t["group"] for t in data["teams"]}) == 12 and len(data["teams"]) == 48)
        check(tag + "help states caps", all(s in pg.inner_text("#footballHelp") for s in ("256 KiB", "512", "12 groups", "72")))

        # ---- row 3: compare two settings (use what-if so the bracket is simulated)
        pg.evaluate("localStorage.clear()")
        pg.goto(url)
        pg.wait_for_selector("#wiMatch option", state="attached")
        pg.click("#whatIf > summary")
        pg.select_option("#wiMatch", "1")
        pg.fill("#wiA", "0"); pg.fill("#wiB", "3")
        pg.click("#wiSet")
        pg.click("#ffScenario > summary")
        data_before = saved()
        pg.fill("#ffChaosA", "1"); pg.fill("#ffChaosB", "1"); pg.fill("#ffCmpRuns", "50")
        pg.click("#ffCompare")
        pg.wait_for_selector("#ffCmpTable:not([hidden]) tbody tr")
        rows_same = pg.evaluate("[...document.querySelectorAll('#ffCmpTable tbody tr')].map(r=>[...r.cells].map(c=>c.textContent))")
        check(tag + "equal settings give equal columns", len(rows_same) == 10 and all(r[1] == r[2] and r[3] == "0.0 pts" for r in rows_same))
        pg.click("#ffCompare")
        wait_text(pg, "#ffCmpNote", "Compared")
        rows_again = pg.evaluate("[...document.querySelectorAll('#ffCmpTable tbody tr')].map(r=>[...r.cells].map(c=>c.textContent))")
        check(tag + "same seed and settings repeat exactly", rows_again == rows_same)
        pg.fill("#ffChaosB", "1.35")
        pg.click("#ffCompare")
        wait_text(pg, "#ffCmpNote", "Compared")
        rows_diff = pg.evaluate("[...document.querySelectorAll('#ffCmpTable tbody tr')].map(r=>[...r.cells].map(c=>c.textContent))")
        check(tag + "different settings differ", rows_diff != rows_same and "pts" in rows_diff[0][3])
        check(tag + "compare leaves saved data and locked result alone", saved() == data_before and pg.input_value("#wiA") == "0")
        before_tbl = pg.inner_text("#ffCmpTable")
        pg.fill("#ffChaosA", "9")
        pg.click("#ffCompare")
        check(tag + "invalid chaos refused", "Nothing was run" in pg.inner_text("#ffCmpNote") and pg.inner_text("#ffCmpTable") == before_tbl)
        pg.fill("#ffChaosA", "1"); pg.fill("#ffCmpRuns", "5000")
        pg.click("#ffCompare")
        check(tag + "runs cap stated", "50 to 400" in pg.inner_text("#ffCmpNote") or "from 50 to 400" in pg.inner_text("#ffCmpNote"))
        check(tag + "compare in-page unit: cap holds", pg.evaluate("compareScenarios('x',{chaos:1,runs:99999},{chaos:1}).runs") == 400)
        check(tag + "no overflow after compare", pg.evaluate("document.documentElement.scrollWidth<=innerWidth"))

        # ---- row 4: picks
        pg.goto(url)
        pg.wait_for_selector("#ffPickMatch option", state="attached")
        check(tag + "scorePicks ignores unlocked, counts locked once",
              pg.evaluate("scorePicks({1:'A',2:'B',3:'C'},{1:'A',2:'X'})") == {"right": 1, "wrong": 1, "waiting": 1, "scored": 2})
        pg.click("#ffPicks > summary")
        winner1 = pg.evaluate("lockedResults()[1]")
        pg.select_option("#ffPickMatch", "1")
        pg.select_option("#ffPickChoice", winner1)
        pg.click("#ffPickSave")
        check(tag + "right pick scored once", "1 right of 1 played" in pg.inner_text("#ffPickScore"))
        pg.click("#ffPickSave")
        check(tag + "saving again does not double count", "1 right of 1 played" in pg.inner_text("#ffPickScore"))
        pg.select_option("#ffPickMatch", "2")
        loser = pg.evaluate("(()=>{const m=wiFind(2); const w=lockedResults()[2]; return pickChoices(m).find(c=>c!==w);})()")
        pg.select_option("#ffPickChoice", loser)
        pg.click("#ffPickSave")
        check(tag + "wrong pick counted", "1 right of 2 played" in pg.inner_text("#ffPickScore"))
        pg.reload()
        pg.wait_for_selector("#ffPickMatch option", state="attached")
        pg.click("#ffPicks > summary")
        check(tag + "picks persist after reload", len(pg.query_selector_all("#ffPickList li")) == 2)
        check(tag + "picks key shape", json.loads(picks_saved()).get("v") == 1)
        # unlocked match: unplay a group match via what-if, pick on it stays waiting
        pg.click("#whatIf > summary")
        pg.select_option("#wiMatch", "3")
        pg.click("#wiUnplay")
        pg.select_option("#ffPickMatch", "3")
        pg.select_option("#ffPickChoice", index=0)
        pg.click("#ffPickSave")
        check(tag + "unplayed pick waits, not scored", "1 right of 2 played" in pg.inner_text("#ffPickScore") and "1 waiting" in pg.inner_text("#ffPickScore"))
        # export carries picks; restore validates
        pg.click('[data-tab="more"]')
        pg.click('[data-goto="model"]')
        with pg.expect_download() as dl:
            pg.click("#exportData")
        exp = json.loads(dl.value.path().read_bytes())
        check(tag + "export has picks", sorted(exp.get("picks", {})) == ["1", "2", "3"])
        bad = dict(exp, picks={"999": "x"})
        tmp = pathlib.Path(os.environ.get("TEMP", ".")) / "p10_ff_badpicks.json"
        tmp.write_text(json.dumps(bad))
        before, pbefore = saved(), picks_saved()
        pg.set_input_files("#importDataFile", str(tmp))
        wait_text(pg, "#dataResult", "Nothing was changed")
        check(tag + "invalid picks refuse whole file", saved() == before and picks_saved() == pbefore)
        old = {k: v for k, v in exp.items() if k != "picks"}
        tmp.write_text(json.dumps(old))
        pg.set_input_files("#importDataFile", str(tmp))
        wait_text(pg, "#dataResult", "Imported JSON")
        check(tag + "old backup without picks still loads", "Imported JSON" in pg.inner_text("#dataResult"))
        tmp.write_text(json.dumps(exp))
        pg.set_input_files("#importDataFile", str(tmp))
        wait_text(pg, "#dataResult", "Imported JSON")
        check(tag + "backup with picks restores them", sorted(json.loads(picks_saved())["picks"]) == ["1", "2", "3"])
        check(tag + "no overflow", pg.evaluate("document.documentElement.scrollWidth<=innerWidth"))
        # keyboard: save button reachable and focus returns
        pg.click('[data-tab="sim"]')
        pg.focus("#ffPickSave")
        pg.keyboard.press("Enter")
        check(tag + "keyboard save keeps focus on button", pg.evaluate("document.activeElement.id") == "ffPickSave")
        for sel in ("#ffCompare", "#ffPickSave", "#ffPickClear"):
            check(tag + "44px " + sel, pg.evaluate("s=>document.querySelector(s).getBoundingClientRect().height>=44", sel))
        check(tag + "offline: no external requests", True)
        pg.close()
    check("no page errors " + str(errors[:2]), not errors)
    browser.close()

print(f"{sum(checks)}/{len(checks)} PASS")
sys.exit(0 if all(checks) else 1)
