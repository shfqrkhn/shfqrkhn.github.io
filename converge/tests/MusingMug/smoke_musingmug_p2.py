"""Phase 9 MusingMug checks against the built page."""
import json
import pathlib
import sys

from playwright.sync_api import sync_playwright

page = pathlib.Path(__file__).resolve().parents[3] / "site/apps/musingmug-journal/index.html"
url = page.as_uri()
ok, errors = [], []


def check(name, cond):
    ok.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name)


with sync_playwright() as p:
    browser = p.chromium.launch()
    pg = browser.new_page(viewport={"width": 390, "height": 844})
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)

    def download(selector):
        with pg.expect_download() as event:
            pg.click(selector)
        return event.value.path().read_text(encoding="utf-8-sig")

    pg.goto(url + "#journal")
    pg.wait_for_selector("#jt")
    prompt = pg.inner_text("#jp-text")
    pg.click("#jpin")
    pg.reload()
    pg.wait_for_selector("#jt")
    check("prompt pinned", pg.inner_text("#jp-text") == prompt and pg.get_attribute("#jpin", "aria-pressed") == "true")
    today = pg.input_value("#jd")
    old = str(int(today[:4]) - 4) + today[4:]
    pg.fill("#jd", old)
    pg.fill("#jt", "Mood: Happy\n" + "text " * 90 + "needle")
    pg.select_option("#jmood", "Calm")
    pg.select_option("#jtemplate", "gratitude")
    pg.click("#jinsert")
    check("template appends", "needle" in pg.input_value("#jt") and "grateful" in pg.input_value("#jt"))
    pg.wait_for_selector("#jst:has-text('Draft saved')")
    pg.reload()
    pg.wait_for_selector("#jt")
    check("draft mood", pg.input_value("#jmood") == "Calm")
    pg.get_by_role("button", name="Save entry").click()
    pg.wait_for_selector("#jst:has-text('Entry saved')")
    pg.fill("#jt", "Today")
    pg.fill("#jg", "work")
    pg.get_by_role("button", name="Save entry").click()
    pg.wait_for_selector("#jst:has-text('Entry saved')")
    pg.locator(".nn-kinds button").nth(1).click()
    check("anniversary off", not pg.is_checked("#jmem") and not pg.is_visible("#jmemories"))
    pg.check("#jmem")
    check("past year only", pg.locator("#jmemories li").count() == 1)
    pg.fill("#jfrom", today)
    check("from date", pg.locator("#jlist li").count() == 1)
    pg.check("#juntagged")
    check("empty", "No entries match" in pg.inner_text("#jcount"))
    pg.click("#jclear")
    pg.fill("#jto", old)
    pg.fill("#jq", "needle")
    check("snippet and mood", "needle" in pg.inner_text("#jlist .nn-jsnip") and "Calm" in pg.inner_text("#jlist"))
    pg.click("#jclear")
    check("all restored", pg.locator("#jlist li").count() == 2)
    pg.locator(".nn-kinds button").last.click()
    snapshot = json.loads(download("[data-f=json]"))
    data = snapshot["data"]
    legacy = json.loads(json.dumps(snapshot))
    legacy["data"].pop("pins", None)
    for entry in legacy["data"]["entries"]:
        entry.pop("mood", None)
    fresh = browser.new_page(viewport={"width": 390, "height": 844})
    fresh.goto(url + "#journal/data")
    fresh.set_input_files("#jimp", {"name":"legacy.json","mimeType":"application/json","buffer":json.dumps(legacy).encode()})
    fresh.click("#jimpapply", timeout=5000)
    fresh.wait_for_selector("#jimsg:has-text('Imported')")
    fresh.reload()
    with fresh.expect_download() as restored:
        fresh.click("[data-f=json]")
    saved = json.loads(restored.value.path().read_bytes())["data"]
    check("legacy journal without mood or pins",len(saved["entries"])==2 and not saved.get("pins") and all(not e.get("mood") for e in saved["entries"]))
    fresh.close()
    check("JSON mood and pins", data["entries"][0]["mood"] == "Calm" and data["pins"])
    for fmt in ("md", "txt"):
        text = download(f"[data-f={fmt}]")
        pg.set_input_files("#jimp", {"name": "test." + fmt, "mimeType": "text/plain", "buffer": text.encode()})
        pg.wait_for_selector("#jimpapply")
        check(fmt + " readable", "2 entries" in pg.inner_text("#jprev") and "Mood: Calm" in text)
        pg.click("#jimpcancel")
    password = "test-only passphrase"
    pg.fill("#jxp1", password)
    pg.fill("#jxp2", password)
    pg.check("#jxack")
    encrypted = download("#jxgo")
    check("sealed JSON", json.loads(encrypted)["header"]["count"] == 2 and "needle" not in encrypted)
    # Restore into an empty browser so duplicate detection cannot conceal a lost mood or pin.
    pg = browser.new_page(viewport={"width": 390, "height": 844})
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    pg.goto(url + "#journal/data")
    pg.set_input_files("#jimp", {"name": "sealed.json", "mimeType": "application/json", "buffer": encrypted.encode()})
    pg.fill("#jimpp", password)
    pg.click("#jimpgo")
    pg.click("#jimpapply")
    pg.wait_for_selector("#jimsg:has-text('Imported')")
    check("encrypted restore", json.loads(download("[data-f=json]"))["data"] == data)
    pg.locator(".nn-kinds button").nth(1).click()
    check("anniversary stays opt-in after import", not pg.is_checked("#jmem"))
    pg.fill("#jq", "calm")
    check("find by mood", pg.locator("#jlist li").count() == 1)
    pg.click("#jlist button")
    pg.wait_for_selector("#jt")
    check("edit preserves mood", pg.input_value("#jmood") == "Calm")
    check("writer fits phone", pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
    pg.goto(url + "#assessments")
    pg.locator("[data-nav=assessment]").first.click()
    pg.wait_for_selector(".nn-q")
    check("missing count", "missing" in pg.inner_text(".nn-progress"))
    pg.locator(".nn-q").evaluate_all("qs => qs.forEach(q => q.querySelector('input').click())")
    pg.click('form [type=submit]')
    pg.wait_for_selector("#scoreText")
    check("chart alternative", pg.locator("#scoreText li").count() > 1 and "0 missing" in pg.inner_text("#scoreMissing"))
    check("phone width", pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
    check("no errors " + str(errors), not errors)
    browser.close()

print(f"{sum(ok)}/{len(ok)} PASS")
sys.exit(0 if all(ok) else 1)
