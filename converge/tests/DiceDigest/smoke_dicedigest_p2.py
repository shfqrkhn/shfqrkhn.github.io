"""DiceDigest P2 rows: play log with export and import, setup checklist, coin/dice/first-player tool, compare 2 to 4 games.
Runs on the built page. Optional argument: a page URL to test instead (for example a scratch copy)."""
import json, re, sys, pathlib, tempfile
from playwright.sync_api import sync_playwright

root = pathlib.Path(__file__).resolve().parents[3]
url = sys.argv[1] if len(sys.argv) > 1 else (root / "site/games/dicedigest-board-game-guides/index.html").as_uri()
ok, errors = [], []
def check(name, cond):
    ok.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name)

tmp = pathlib.Path(tempfile.mkdtemp(prefix="dd_p2_"))
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 390, "height": 844}, accept_downloads=True)
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append("pageerror:" + str(e)))
    pg.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
    pg.goto(url); pg.wait_for_selector("#tt-box")

    # coin, dice, first player
    pg.click("#tt-box summary")
    pg.click("#tt-coin")
    check("coin says heads or tails", re.fullmatch(r"Coin: (Heads|Tails)\.", pg.inner_text("#tt-out")))
    pg.select_option("#tt-dice", "3"); pg.select_option("#tt-sides", "20"); pg.click("#tt-roll")
    m = re.fullmatch(r"Rolled 3d20: (\d+), (\d+), (\d+)\. Total (\d+)\.", pg.inner_text("#tt-out"))
    check("roll text has three dice and a total", m)
    if m:
        v = [int(x) for x in m.groups()]
        check("dice in range and total adds up", all(1 <= x <= 20 for x in v[:3]) and sum(v[:3]) == v[3])
    pg.select_option("#tt-dice", "1"); pg.select_option("#tt-sides", "6")
    seen = set()
    for _ in range(60):
        pg.click("#tt-roll"); mm = re.fullmatch(r"Rolled 1d6: (\d)\.", pg.inner_text("#tt-out")); seen.add(int(mm.group(1)) if mm else -1)
    check("60 d6 rolls stay in 1 to 6 and vary", seen <= {1, 2, 3, 4, 5, 6} and len(seen) >= 3)
    pg.fill("#tt-names", "Ana, Bo, Cy"); pg.click("#tt-first")
    t = pg.inner_text("#tt-out"); fm = re.match(r"First player: (Ana|Bo|Cy)\. Seating order: (.+)\.$", t)
    check("first player is one of the names", fm)
    check("order lists all three once", fm and sorted(re.findall(r"\d (Ana|Bo|Cy)", fm.group(2))) == ["Ana", "Bo", "Cy"])
    pg.fill("#tt-names", "Solo"); pg.click("#tt-first")
    check("one name is refused", "at least 2 names" in pg.inner_text("#tt-out"))
    pg.fill("#tt-names", ""); pg.select_option("#tt-cnt", "5"); pg.click("#tt-first")
    check("no names uses Player 1 to 5", len(re.findall(r"Player \d", pg.inner_text("#tt-out"))) == 6)

    # compare
    pg.click("#cmp-box summary")
    check("compare asks for two games", "at least two" in pg.locator("#cmp-box [role=status]").inner_text())
    pg.select_option("#cmp-1", "7w"); pg.select_option("#cmp-2", "az")
    check("two games give a table", pg.locator(".cmp-t thead th[scope=col]").count() == 3)
    check("six comparison rows", pg.locator(".cmp-t tbody tr").count() == 6)
    pg.select_option("#cmp-3", "7w")
    check("a repeated game is not shown twice", pg.locator(".cmp-t thead th[scope=col]").count() == 3)
    pg.select_option("#cmp-3", "ca"); pg.select_option("#cmp-4", "tr")
    check("four games give five header cells", pg.locator(".cmp-t thead th").count() == 5)
    check("no horizontal page overflow at 390 px", pg.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0)

    # game view: setup checklist and play log
    pg.goto(url + "#game/azul"); pg.wait_for_selector(".setup-tool")
    if pg.locator(".setup-tool").count() == 0:
        pg.goto(url); pg.locator(".row").first.click(); pg.wait_for_selector(".setup-tool")
    sm = pg.locator(".setup-tool summary")
    n = int(re.search(r"\(0 of (\d+)\)", sm.inner_text()).group(1))
    check("checklist has steps", n >= 2)
    sm.click()
    boxes = pg.locator(".setup-list input[type=checkbox]")
    check("one box per step", boxes.count() == n)
    boxes.nth(0).check(); boxes.nth(1).check()
    check("summary counts ticks", "(2 of %d)" % n in sm.inner_text())
    pg.reload(); pg.wait_for_selector(".setup-tool")
    check("ticks survive a reload", "(2 of %d)" % n in pg.locator(".setup-tool summary").inner_text())
    pg.locator(".setup-tool summary").click(); pg.click("#su-reset")
    check("reset clears ticks", "(0 of %d)" % n in pg.locator(".setup-tool summary").inner_text())
    pg.evaluate("localStorage.setItem('dicedigest.setup.v1','not json')"); pg.reload(); pg.wait_for_selector(".setup-tool")
    check("bad tick data is ignored", "(0 of %d)" % n in pg.locator(".setup-tool summary").inner_text())

    title = pg.inner_text("#view-title")
    pg.fill("#pl-date", ""); pg.click("#pl-add")
    check("empty date refused", "valid date" in pg.locator("#ch-plays [role=status]").inner_text())
    pg.fill("#pl-date", "2026-12-10"); pg.fill("#pl-players", "3"); pg.fill("#pl-winner", "Ana"); pg.fill("#pl-note", "Close game"); pg.click("#pl-add")
    pg.fill("#pl-date", "2026-12-12"); pg.fill("#pl-players", "2"); pg.fill("#pl-winner", "Bo"); pg.fill("#pl-note", ""); pg.click("#pl-add")
    items = pg.locator("#ch-plays ul.plays li")
    check("two plays listed", items.count() == 2)
    check("newest first", items.nth(0).inner_text().startswith("2026-12-12"))
    check("note kept", "Close game" in items.nth(1).inner_text())
    pg.reload(); pg.wait_for_selector("#ch-plays")
    check("plays survive a reload", pg.locator("#ch-plays ul.plays li").count() == 2)
    pg.click("text=Back")
    pg.wait_for_selector(".row")
    meta = pg.locator(".row", has_text=title).first.inner_text()
    check("index row shows count and last date", "played 2 times, last 2026-12-12" in meta)

    # export
    pg.goto(url + "#help"); pg.wait_for_selector("input[type=file]", state="attached")
    with pg.expect_download() as dl:
        pg.get_by_role("button", name="Export", exact=True).click()
    f = tmp / "out.json"; dl.value.save_as(str(f))
    env = json.loads(f.read_text(encoding="utf8"))
    check("export parses with schema 2", env.get("schemaVersion") == 2 and env.get("app") == "MeepleMentor")
    check("export carries the play log", len(env["data"].get("dicedigest.playlog.v1", [])) == 2)
    check("export keeps the shelf key", isinstance(env["data"].get("codex_save_v7"), list))

    # import: delete one play, then merge the file back
    pg.goto(url + "#game/azul"); pg.wait_for_selector("#ch-plays")
    pg.locator("#ch-plays ul.plays li button").first.click()
    check("one play left", pg.locator("#ch-plays ul.plays li").count() == 1)
    pg.goto(url + "#help"); pg.wait_for_selector("input[type=file]", state="attached")
    pg.set_input_files("input[type=file]", str(f))
    pg.wait_for_selector(".import-preview")
    check("preview mentions plays", "Plays: add 1" in pg.inner_text(".import-preview"))
    pg.locator(".import-preview button", has_text="Merge").click()
    check("merge reports plays", "Plays: 1" in pg.locator("[role=status]").all_inner_texts().__str__())
    pg.goto(url + "#game/azul"); pg.wait_for_selector("#ch-plays")
    check("play restored by merge", pg.locator("#ch-plays ul.plays li").count() == 2)

    # A replace followed by Undo must recover the play records too.
    pg.goto(url + "#help")
    pg.wait_for_selector("input[type=file]", state="attached")
    before = pg.evaluate("localStorage.getItem('dicedigest.playlog.v1')")
    reduced = json.loads(f.read_text(encoding="utf8"))
    reduced["data"]["dicedigest.playlog.v1"] = []
    pg.set_input_files("input[type=file]", {"name":"empty-log.json","mimeType":"application/json","buffer":json.dumps(reduced).encode()})
    pg.locator(".import-preview button", has_text="Replace").click()
    pg.wait_for_timeout(100)
    check("replace clears log",pg.evaluate("localStorage.getItem('dicedigest.playlog.v1')")=="[]")
    pg.get_by_role("button", name="Undo", exact=True).click()
    pg.wait_for_timeout(100)
    check("undo recovers play records",pg.evaluate("localStorage.getItem('dicedigest.playlog.v1')")==before)
    # import: bad play log and old file without a log
    bad = json.loads(f.read_text(encoding="utf8")); bad["data"]["dicedigest.playlog.v1"][0]["d"] = "2026-13-45"
    fb = tmp / "bad.json"; fb.write_text(json.dumps(bad), encoding="utf8")
    pg.goto(url + "#help"); pg.wait_for_selector("input[type=file]", state="attached")
    pg.set_input_files("input[type=file]", str(fb))
    pg.wait_for_selector("[role=alert]")
    check("bad play log refused", "Bad play log" in pg.inner_text("body"))
    old = {"app": "MeepleMentor", "appVersion": "14.6.1", "schemaVersion": 1, "exportedAt": "2026-12-01T00:00:00Z", "data": {"codex_save_v7": ["7w"]}}
    fo = tmp / "old.json"; fo.write_text(json.dumps(old), encoding="utf8")
    pg.set_input_files("input[type=file]", str(fo))
    pg.wait_for_selector(".import-preview")
    check("old schema 1 file still previews", "no play log" in pg.inner_text(".import-preview"))
    check("help page fits 390 px", pg.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0)
    # hand-edited storage never crashes
    pg.evaluate("localStorage.setItem('dicedigest.playlog.v1', JSON.stringify([{id:'a',g:'zz',d:'x'},5,null,{id:'b',g:'az',d:'2026-01-02',p:99}]))")
    pg.goto(url + "#game/azul"); pg.reload(); pg.wait_for_selector("#ch-plays")
    check("bad stored plays are dropped", pg.locator("#ch-plays ul.plays li").count() == 0)
    pg.screenshot(path=str(pathlib.Path(__file__).with_name("dicedigest-p2.png")), full_page=True)
    b.close()
check("no page errors", not errors); print(errors)
n = sum(1 for _, c in ok if c); print(f"{n}/{len(ok)} PASS"); sys.exit(0 if n == len(ok) else 1)
