"""After builder/build.py run python converge/tests/check_bookmarks.py."""
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

SITE = Path(__file__).resolve().parents[2] / "site"


def check(page):
    pages = {p.parent.name.split("-")[0]: p for p in SITE.glob("*/*/index.html")}
    errors = []
    page.on("pageerror", lambda exc: errors.append((page.url, str(exc))))
    chapters = 0
    for name, path in sorted(pages.items()):
        page.goto(path.as_uri())
        expect(page.locator("body")).not_to_be_empty()
        if path.parent.parent.name == "courses" and name != "projectpopquiz":
            chapter = page.locator('a[href^="#c-"]').first
            expect(chapter).to_be_attached()
            fragment = chapter.get_attribute("href")
            page.goto(path.as_uri() + fragment)
            page.reload()
            expect(page).to_have_url(path.as_uri() + fragment)
            expect(page.locator("#main")).not_to_be_empty()
            chapters += 1
    assert chapters >= 15, chapters
    for name, fragment, title in [
        ("projectpopquiz", "#paper/stakeholder", "Stakeholder"),
        ("spoonspool", "#recipe/eggspress-egg-salad", "Instant Pot Egg Salad"),
        ("sourcesifter", "#view/library", "Complete library"),
        ("levellore", "#guide/boonbuilder-hades", "Hades"),
    ]:
        page.goto(pages[name].as_uri() + fragment)
        page.wait_for_function("s => document.title.includes(s)", arg=title)
        assert page.url.endswith(fragment)
    page.goto(pages["stashsensei"].as_uri())
    links = page.locator('a[href^="#calc/"]').evaluate_all("els=>els.map(e=>[e.hash,e.innerText])")
    assert len(set(h for h, _ in links)) >= 12
    for h, label in links:
        page.goto(pages["stashsensei"].as_uri() + h)
        page.reload()
        expect(page).to_have_url(pages["stashsensei"].as_uri() + h)
        assert page.title() != "StashSensei Budget", (h, label)
    page.goto(pages["stepsleuth"].as_uri() + "#activity/badminton_game")
    expect(page.locator("#activity")).to_have_value("badminton_game")
    page.locator("#tab-factors").click()
    assert page.url.endswith("#factors")
    page.reload()
    expect(page.locator("#view-factors")).to_be_visible()
    page.go_back()
    expect(page.locator("#view-estimate")).to_be_visible()
    expect(page.locator("#activity")).to_have_value("badminton_game")
    page.goto(pages["fixturefortune"].as_uri() + "#groups")
    expect(page.locator("#groups")).to_be_visible()
    page.locator('#tabs [data-tab="sim"]').click()
    assert page.url.endswith("#sim")
    page.go_back()
    expect(page.locator("#groups")).to_be_visible()
    # Unknown names must fall back without blocking the next valid route.
    for app, valid, title in [
        ("mellowmuffle", "relax", "Relax"),
        ("musingmug", "journal", "Journal"),
    ]:
        url = pages[app].as_uri()
        for name in ("constructor", "toString", "__proto__"):
            page.goto(url + "#" + name)
            page.wait_for_function("() => !location.hash")
        page.goto(url + "#" + valid)
        page.wait_for_function("s => document.title.startsWith(s)", arg=title)
        assert page.url.endswith("#" + valid)
    assert not errors, errors
    print(f"OK: {len(pages)} pages, {chapters} course chapters, {len(links)} calculator links and selected detail routes")


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        tab = browser.new_page(viewport={"width": 320, "height": 740})
        tab.set_default_timeout(5000)
        check(tab)
        browser.close()
