"""Smoke for SourceSifter 4.7.0 (Phase 9): pinned commit and licence on cards and in the detail panel,
compare two or three repositories, and library filters kept in the URL hash. Built page, phone width."""
import json, pathlib, re, sys
from urllib.parse import quote
from playwright.sync_api import sync_playwright

here = pathlib.Path(__file__).resolve().parent
page = here.parents[2] / "site/references/sourcesifter-github-catalogue/index.html"
html = page.read_text(encoding="utf-8")
pins = json.loads(re.search(r'<script[^>]*id="ssPins"[^>]*>(.*?)</script>', html, re.S).group(1))["pins"]
slug, pin = sorted(pins.items())[0]
checks, errors = [], []


def check(name, cond, detail=""):
    checks.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ("" if cond else " | " + str(detail)[:300]))


with sync_playwright() as p:
    browser = p.chromium.launch()
    pg = browser.new_page(viewport={"width": 390, "height": 844})
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    base = page.as_uri()
    pg.goto(base + "#view/library"); pg.wait_for_selector(".repo-row")
    check("pins embedded for catalogue repos", len(pins) >= 50, len(pins))

    pg.fill("#search", slug)
    pg.wait_for_function("s => [...document.querySelectorAll('.repo-row')].some(r => r.dataset.repoId === s)", arg=slug)
    row = pg.locator(f'.repo-row[data-repo-id="{slug}"]')
    check("card shows the pinned commit and licence", ("Pinned " + pin["commit"][:7] + " · " + pin["licence"]) in row.inner_text(), row.inner_text())
    check("search is kept in the hash", pg.evaluate("() => location.hash").startswith("#library?search="), pg.evaluate("() => location.hash"))
    row.locator("button.rtitle").click()
    pg.wait_for_selector("#detailPanel:not([hidden])")
    d = pg.inner_text("#detailPanel")
    check("detail panel names the full pinned commit", "at commit " + pin["commit"] in d and "not legal clearance" in d, d[-600:])
    href = pg.locator("#detailPanel a", has_text="Open the pinned commit").get_attribute("href")
    check("pinned commit link", href == "https://github.com/" + pin["slug"] + "/tree/" + pin["commit"], href)
    pg.keyboard.press("Escape")
    pg.wait_for_selector("#detailPanel", state="hidden")
    check("closing the panel keeps the filter hash", pg.evaluate("() => location.hash").startswith("#library?search="), pg.evaluate("() => location.hash"))

    # Compare
    pg.click("#reset")
    pg.wait_for_function("() => document.querySelectorAll('.repo-row').length >= 4")
    check("reset clears the filter hash", not pg.evaluate("() => location.hash").startswith("#library?"), pg.evaluate("() => location.hash"))
    btns = pg.locator(".repo-row .cmp-toggle")
    btns.nth(0).click()
    check("one pick asks for more", "Pick one or two more" in pg.inner_text("#compareNote") and pg.is_visible("#compareBox"), pg.inner_text("#compareNote"))
    btns.nth(1).click(); btns.nth(2).click()
    heads = pg.locator("#compareTable thead th").count()
    check("three repositories side by side", heads == 4, heads)
    labels = pg.locator("#compareTable tbody th").all_inner_texts()
    check("compare rows include licence, archived, last push and pin", all(x in labels for x in ["Licence", "Archived on GitHub", "Last push", "Pinned commit"]), labels)
    check("toggle shows pressed state", btns.nth(0).get_attribute("aria-pressed") == "true" and "Comparing" in btns.nth(0).inner_text())
    btns.nth(3).click()
    check("a fourth pick is refused in words", "holds three" in pg.inner_text("#compareNote") and pg.locator("#compareTable thead th").count() == 4)
    pg.locator("#compareTable thead button", has_text="Remove").first.click()
    check("remove from the table", pg.locator("#compareTable thead th").count() == 3 and btns.nth(0).get_attribute("aria-pressed") == "false")
    ov = pg.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
    check("no page overflow at 390px with compare open", ov <= 0, ov)
    pg.click("#compareClear")
    check("clear compare hides the box", pg.is_hidden("#compareBox"))

    # Filter hash round trip
    pg.select_option("#licFilter", "permissive"); pg.fill("#search", "agent")
    h = pg.evaluate("() => location.hash")
    count = pg.inner_text("#matchCount").split(" ")[0]
    check("two filters in the hash", "licFilter=permissive" in h and "search=agent" in h, h)
    pg2 = browser.new_page(viewport={"width": 390, "height": 844})
    pg2.on("pageerror", lambda e: errors.append(str(e)))
    pg2.goto(base + h); pg2.wait_for_selector(".repo-row")
    check("a bookmarked hash restores the filters", pg2.input_value("#licFilter") == "permissive" and pg2.input_value("#search") == "agent", (pg2.input_value("#licFilter"), pg2.input_value("#search")))
    check("same match count after reload", pg2.inner_text("#matchCount").split(" ")[0] == count, (pg2.inner_text("#matchCount"), count))
    pg2.goto(base + "#library?licFilter=" + quote("<evil>") + "&archFilter=only"); pg2.reload(); pg2.wait_for_selector("#matchCount")
    check("an unknown value falls back to all", pg2.input_value("#licFilter") == "all" and pg2.input_value("#archFilter") == "only", (pg2.input_value("#licFilter"), pg2.input_value("#archFilter")))
    pg2.click("#reset")
    dom = pg2.locator("#domain option").nth(1).get_attribute("value")
    pg2.select_option("#domain", dom)
    check("one domain alone keeps the category link", pg2.evaluate("() => location.hash").startswith("#category/"), pg2.evaluate("() => location.hash"))
    browser.close()

check("no console or page errors", not errors, errors)
print(f"{sum(checks)}/{len(checks)} PASS")
sys.exit(0 if all(checks) else 1)
