"""MusingMug Phase 10: quiet writing, stats, streak, hide, and filter restore."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from p10_tools import run


def open_journal(page):
    page.evaluate("location.hash='journal'")
    page.wait_for_selector("#jt")


def save_entry(page, text, tags=""):
    page.locator("#jt").fill(text)
    if tags:
        page.locator("#jg").fill(tags)
    page.get_by_role("button", name="Save entry").click()
    page.wait_for_selector("#jst:has-text('Entry saved')")


def test_musingmug_baseline(page):
    open_journal(page)
    today = page.input_value("#jd")
    old = str(int(today[:4]) - 4) + today[4:]
    page.fill("#jd", old)
    save_entry(page, "older untagged note")
    save_entry(page, "newer tagged note", "work")
    page.locator(".nn-kinds button").nth(1).click()
    assert not page.is_checked("#jmem")
    page.fill("#jto", old)
    page.check("#juntagged")
    assert page.locator("#jlist li").count() == 1
    page.click("#jclear")
    assert page.locator("#jlist li").count() == 2
    page.locator(".nn-kinds button").last.click()
    with page.expect_download() as event:
        page.click("[data-f=json]")
    snapshot = json_load(event.value.path())
    assert len(snapshot["data"]["entries"]) == 2


def json_load(path):
    import json
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def test_quiet_writing(page):
    open_journal(page)
    entry = page.locator("#jt")
    entry.fill("    ")
    assert page.locator("#jwords").inner_text() == "0 words"
    entry.fill("two words")
    page.locator("#jquiet").click()
    assert entry.evaluate("node => node === document.activeElement")
    assert not page.locator("#jmood").is_visible()
    entry.press("Escape")
    assert entry.input_value() == "two words"
    assert page.locator("#jwords").inner_text() == "2 words"
    assert page.locator("#jquiet").evaluate("node => node === document.activeElement")
    assert page.locator("#jmood").is_visible()


def test_musingmug_2(page):
    open_journal(page)
    page.locator("#jt").fill("   ")
    page.get_by_role("button", name="Save entry").click()
    page.wait_for_timeout(200)
    before = page.inner_text("#jstats")
    save_entry(page, "alpha beta")
    assert "Words:" in page.inner_text("#jstats")
    assert page.inner_text("#jstats") != before or "2" in page.inner_text("#jstats")
    page.locator(".nn-kinds button").nth(1).click()
    page.locator("#jlist button").first.click()
    page.wait_for_selector("#jdel")
    page.click("#jdel")
    page.wait_for_timeout(300)
    after = page.inner_text("#jstats")
    assert "Entries with text" in after


def test_musingmug_3(page):
    open_journal(page)
    save_entry(page, "today one")
    save_entry(page, "today two")
    page.locator("#jstreak-btn").click()
    text = page.inner_text("#jstreak")
    assert text.startswith("Writing streak:")
    assert "1 day" in text or "days" in text
    assert page.inner_text("#jstreak") != ""


def test_musingmug_5(page):
    open_journal(page)
    page.locator("#jt").fill("private draft")
    page.locator("#jhide").click()
    assert page.locator("#nn-hide").count() == 1
    assert "private draft" not in page.inner_text("#nn-hide")
    page.locator("#nn-unhide").click()
    assert page.locator("#jt").input_value() == "private draft"


if __name__ == "__main__":
    run(
        "musingmug-journal",
        test_musingmug_baseline,
        test_quiet_writing,
        test_musingmug_2,
        test_musingmug_3,
        test_musingmug_5,
    )
