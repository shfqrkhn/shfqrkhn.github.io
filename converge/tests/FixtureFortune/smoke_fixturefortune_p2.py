"""Offline Football.TXT import, refusal and backup round trip on a phone."""
import itertools, re
import json
import pathlib
import sys
from playwright.sync_api import sync_playwright, expect

root = pathlib.Path(__file__).resolve().parents[3]
url = next((root / "site").glob("*/fixturefortune-predictions/index.html")).as_uri()
checks, errors = [], []


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    checks.append(bool(cond))


# Match the openfootball/worldcup 2026 cup.txt layout (CC0), with a new field.
lines = ["= World Cup 2030 # Test", "Group A | Mexico  South Africa  North  West", "▪ Matchday 1 | Thu Jun 11"]
for group in "ABCDEFGHIJKL":
    teams = ["Mexico", "South Africa", "North", "West"] if group == "A" else [group + x for x in ("land", "shire", " City", " United")]
    lines.extend(["▪ Group " + group, "Thu June 11"])
    for a, b in itertools.combinations(teams, 2):
        if a == "Mexico" and b == "South Africa":
            lines.extend(["  13:00 UTC-6     Mexico  2-0 (1-0)  South Africa        @ Mexico City", "     (Player 9'", "       Other 67')"])
        else:
            lines.append(f"  19:30 UTC-4  {a} v {b} @ Toronto")
cup = "\r\n".join(lines)

with sync_playwright() as p:
    browser = p.chromium.launch()
    pg = browser.new_page(viewport={"width": 390, "height": 844})
    pg.on("pageerror", lambda err: errors.append(str(err)))
    pg.on("dialog", lambda dialog: dialog.accept())

    def open_data():
        pg.goto(url)
        pg.click('[data-tab="more"]')
        pg.click('[data-goto="model"]')

    def saved():
        return pg.evaluate("localStorage.getItem('wc26_data')")

    open_data()
    check("Football.TXT import available", pg.locator("#footballText").count() == 1)
    if not checks[-1]:
        sys.exit(1)
    before = saved()
    for name, bad in [("short", cup[:-100]), ("duplicate", cup + "\n" + lines[-1]),
                      ("bad score", cup.replace("2-0", "100-0")), ("unsafe", cup.replace("North", "constructor"))]:
        pg.fill("#footballText", bad)
        pg.click("#footballApply")
        check("reject " + name, "Not imported" in pg.inner_text("#footballNote") and before == saved())
    pg.fill("#footballText", cup)
    pg.press("#footballApply", "Enter")
    check("keyboard paste import", "72" in pg.inner_text("#footballNote"))
    check("no overflow", pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
    open_data()
    data = json.loads(pg.input_value("#dataEditor"))
    check("new roster persisted", len(data["teams"]) == 48 and "L United" in [t["name"] for t in data["teams"]])
    first = data["matches"][0]
    check("score, date, venue", first["scoreA"] == 2 and first["date"].startswith("2030-06-11") and first["venue"] == "Mexico City")
    check("unplayed matches", sum(m["played"] for m in data["matches"] + data["knockout"]) == 1)
    with pg.expect_download() as download:
        pg.click("#exportData")
    backup = download.value.path().read_bytes()
    check("export matches", json.loads(backup)["data"]["matches"] == data["matches"])
    pg.set_input_files("#footballFile", {"name": "cup.txt", "mimeType": "text/plain", "buffer": cup.replace("North", "Northern").encode()})
    expect(pg.locator('#footballText')).to_have_value(re.compile('Northern'))
    pg.click("#footballApply")
    check("file import", "Northern" in pg.input_value("#dataEditor"))
    pg.set_input_files("#importDataFile", {"name": "backup.json", "mimeType": "application/json", "buffer": backup})
    expect(pg.locator('#dataResult')).to_contain_text('Imported JSON')
    check("backup restored", json.loads(pg.input_value("#dataEditor"))["teams"] == data["teams"])
    pg.reload()
    pg.click('[data-tab="sim"]')
    pg.click("#whatIf > summary")
    check("what-if has imported matches", "L United" in pg.text_content("#wiMatch"))
    pg.click("#wiReal")
    check("restore 2026 roster", pg.inner_text("#runNote").startswith("All 104") and "L United" not in pg.text_content("#wiMatch"))
    check("no page errors " + str(errors[:2]), not errors)
    browser.close()

print(f"{sum(checks)}/{len(checks)} PASS")
sys.exit(0 if all(checks) else 1)
