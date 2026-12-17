"""Phase 10 DiceDigest: row 7 (filter by mechanism and type), row 9 (turn timer, chime off by default),
plus the Phase 8/9 baseline (shelf replace + undo, 101 plays merge keeps 100 with a notice).
Runs on the BUILT page. Set P10_PAGE=<html path> to test another build. Run: python test_p10_dicedigest.py"""
import json, os, pathlib, sys, tempfile
from playwright.sync_api import sync_playwright

root = pathlib.Path(__file__).resolve().parents[3]
url = pathlib.Path(os.environ["P10_PAGE"]).resolve().as_uri() if os.environ.get("P10_PAGE") else \
    (root / "site/games/dicedigest-board-game-guides/index.html").as_uri()
checks, errors = [], []
tmp = pathlib.Path(tempfile.mkdtemp(prefix="dd_p10_"))
PK = "dicedigest.playlog.v1"


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    checks.append(bool(cond))


def rows(pg):
    return pg.locator("ul.rows li").count()


def no_overflow(pg):
    return pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")


with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 390, "height": 844}, accept_downloads=True)
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append("pageerror:" + str(e)))
    pg.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
    pg.clock.install()
    pg.goto(url); pg.wait_for_selector("#f-cat")
    total = rows(pg)
    check("all games listed at start", total == 18)
    check("no horizontal overflow at 390px", no_overflow(pg))

    # Row 7: filter
    cats = pg.locator("#f-cat option").all_inner_texts()
    types = pg.locator("#f-type option").all_inner_texts()
    check("mechanism options: All plus 11", cats[0] == "All" and len(cats) == 12 and "Drafting" in cats)
    check("type options: All plus 5", types[0] == "All" and len(types) == 6 and "Technical" in types)
    pg.select_option("#f-cat", "Drafting")
    check("drafting shows 2", rows(pg) == 2)
    check("count announced", "2 games shown" in pg.inner_text("#f-count"))
    pg.select_option("#f-type", "Social")
    check("drafting and social is a subset (0 or more)", rows(pg) <= 2)
    pg.click("#f-clear")
    check("clear returns all", rows(pg) == total and pg.input_value("#f-cat") == "All" and pg.input_value("#f-type") == "All")
    pg.select_option("#f-type", "Social")
    check("type social shows 4", rows(pg) == 4)
    pg.fill("#q", "zzzzzz")
    check("empty result shown", rows(pg) == 0 and pg.locator(".empty").count() == 1)
    pg.fill("#q", "")
    pg.click("#f-clear")
    pg.fill("#q", "azul"); pg.select_option("#f-cat", "Abstract")
    check("filter works with search", rows(pg) <= 1)
    pg.fill("#q", ""); pg.click("#f-clear")
    for sel in ("#f-cat", "#f-type"):
        bb = pg.locator(sel).bounding_box()
        check(sel + " is at least 44px tall", bb["height"] >= 43.5)
    check("labels present", pg.locator("label[for=f-cat]").count() == 1 and pg.locator("label[for=f-type]").count() == 1)
    pg.locator("#f-cat").focus(); pg.keyboard.press("ArrowDown")
    check("keyboard changes mechanism", pg.input_value("#f-cat") != "All")
    pg.click("#f-clear")

    # Row 9: timer
    pg.click("#tt-box summary")
    check("timer starts off, chime unticked", pg.inner_text("#tm-show") == "1:00" and not pg.locator("#tm-chime").is_checked())
    audio = pg.evaluate("(()=>{window.__chimes=0;const C=window.AudioContext;if(C){window.AudioContext=function(){window.__chimes++;return new C()};}return !!C})()")
    pg.click("#tm-start")
    check("running message", "running" in pg.inner_text("#tm-msg"))
    pg.clock.fast_forward(10000)
    pg.wait_for_timeout(50)
    t = pg.inner_text("#tm-show")
    check("time counts down (about 0:50)", t in ("0:50", "0:49", "0:51"))
    pg.click("#tm-pause")
    left = pg.inner_text("#tm-show")
    pg.clock.fast_forward(5000); pg.wait_for_timeout(50)
    check("pause holds the time", pg.inner_text("#tm-show") == left and "paused" in pg.inner_text("#tm-msg"))
    check("button says Resume", pg.inner_text("#tm-start") == "Resume")
    pg.click("#tm-start")
    pg.clock.fast_forward(70000); pg.wait_for_timeout(100)
    check("ends at 0:00 with message", pg.inner_text("#tm-show") == "0:00" and "Time is up" in pg.inner_text("#tm-msg"))
    check("no chime when off", pg.evaluate("window.__chimes") == 0)
    pg.click("#tm-reset")
    check("reset restores length", pg.inner_text("#tm-show") == "1:00")
    pg.select_option("#tm-len", "30")
    check("length 30 shows 0:30", pg.inner_text("#tm-show") == "0:30")
    pg.check("#tm-chime")
    pg.click("#tm-start"); pg.clock.fast_forward(31000); pg.wait_for_timeout(100)
    check("chime plays once when ticked", (not audio) or pg.evaluate("window.__chimes") == 1)
    check("timer writes no storage", pg.evaluate("Object.keys(localStorage).filter(k=>/timer|tm-/i.test(k)).length") == 0)
    for sel in ("#tm-start", "#tm-pause", "#tm-reset", "#tm-len"):
        check(sel + " 44px", pg.locator(sel).bounding_box()["height"] >= 43.5)
    check("no overflow with timer open", no_overflow(pg))

    # Baseline: replace the shelf with one play, undo, compare arrays.
    ids = pg.evaluate("KNOWN_IDS")
    saved0 = json.dumps(ids[:3])
    play = lambda i, g, d: {"id": "p%d" % i, "g": g, "d": d, "p": 2, "w": "", "n": ""}
    plays0 = [play(0, ids[0], "2026-01-01")]
    pg.evaluate("([s,pl,k])=>{localStorage.setItem('codex_save_v7',s);localStorage.setItem(k,pl)}", [saved0, json.dumps(plays0), PK])
    pg.goto(url + "#help"); pg.reload(); pg.wait_for_selector("input[type=file]", state="attached")
    one = {"app": "MeepleMentor", "appVersion": "x", "schemaVersion": 2, "exportedAt": "2026-12-16T00:00:00Z",
           "data": {"codex_save_v7": [ids[5]], PK: [play(1, ids[5], "2026-02-01")]}}
    pg.set_input_files("input[type=file]", {"name": "one.json", "mimeType": "application/json", "buffer": json.dumps(one).encode()})
    pg.locator(".import-preview button", has_text="Replace").click(); pg.wait_for_timeout(100)
    check("replace gives one shelf item and one play",
          pg.evaluate("localStorage.getItem('codex_save_v7')") == json.dumps([ids[5]]) and len(json.loads(pg.evaluate("localStorage.getItem('%s')" % PK))) == 1)
    pg.get_by_role("button", name="Undo", exact=True).click(); pg.wait_for_timeout(100)
    check("undo restores shelf array", json.loads(pg.evaluate("localStorage.getItem('codex_save_v7')")) == json.loads(saved0))
    check("undo restores play array", json.loads(pg.evaluate("localStorage.getItem('%s')" % PK)) == plays0)

    # Baseline: merge 101 unique dated plays (1 local + 100 incoming) -> 100 kept, omission notice.
    inc = [play(100 + i, ids[i % len(ids)], "2026-%02d-%02d" % (3 + i // 28, 1 + i % 28)) for i in range(100)]
    big = {"app": "MeepleMentor", "appVersion": "x", "schemaVersion": 2, "exportedAt": "2026-12-16T00:00:00Z",
           "data": {"codex_save_v7": ids[:3], PK: inc}}
    pg.set_input_files("input[type=file]", {"name": "big.json", "mimeType": "application/json", "buffer": json.dumps(big).encode()})
    pg.wait_for_selector(".import-preview")
    check("preview warns about one skipped play", "skips 1 older" in pg.inner_text(".import-preview"))
    pg.locator(".import-preview button", has_text="Merge").click(); pg.wait_for_timeout(100)
    merged = json.loads(pg.evaluate("localStorage.getItem('%s')" % PK))
    check("merge keeps exactly 100 plays", len(merged) == 100)
    check("merge notice names the omission", "Skipped 1 over the limit" in pg.inner_text("body"))
    check("oldest incoming play omitted", all(m["id"] != "p100" for m in merged))
    check("sorted newest first", [m["d"] for m in merged] == sorted((m["d"] for m in merged), reverse=True))

    check("no page errors", not errors)
    if errors:
        print(errors[:5])
    b.close()

print("%d/%d PASS" % (sum(checks), len(checks)))
sys.exit(0 if all(checks) else 1)
