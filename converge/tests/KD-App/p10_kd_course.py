"""Shared Chromium runner for Phase 10 KD course tests."""
from pathlib import Path
import re
import sys
import traceback

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]


def page_url(kind, slug):
    return (ROOT / "site" / kind / slug / "index.html").as_uri()


def go(page, kind, slug, route):
    page.goto(page_url(kind, slug) + "#" + route)
    page.wait_for_function("r => location.hash === '#' + r && !!document.querySelector('main h1')", arg=route)
    page.wait_for_timeout(60)


def fits(page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), page.url


def skip_guess(page):
    button = page.get_by_role("button", name="Skip the guess")
    if button.count():
        button.first.click()


def num(text):
    match = re.search(r"-?\d+(?:\.\d+)?", (text or "").replace(",", ""))
    return float(match.group(0)) if match else None


def result(page, label):
    return num(page.locator("dt", has_text=re.compile("^" + re.escape(label) + "$")).locator("xpath=following-sibling::dd[1]").first.inner_text())


def setv(page, label, value):
    page.get_by_label(label, exact=True).fill("%g" % value)
    page.wait_for_timeout(40)


def sim_ok(page, kind, slug, aid, expect, steps=()):
    go(page, kind, slug, "a-" + aid)
    body = page.inner_text("body")
    assert "could not be shown" not in body
    found = re.search(r"(\d+) of (\d+) match", body)
    assert found and found.group(1) == found.group(2), body[:240]
    skip_guess(page)
    for label, value in steps:
        setv(page, label, value)
    for label, value, tol in expect:
        got = result(page, label)
        assert got is not None and abs(got - value) <= tol, (label, value, got)
    fits(page)


def pin_compare(page, kind, slug, aid, other=None):
    go(page, kind, slug, "a-" + aid)
    skip_guess(page)
    slider = page.locator("input[type=range]").first
    lo, hi, cur = (float(slider.get_attribute(key) or 0) for key in ("min", "max", "value"))
    slider.evaluate("node => node.focus()")
    page.get_by_role("button", name="Pin this run").click()
    assert page.locator("div.comparison table").count() == 1
    slider.fill("%g" % (hi if cur != hi else lo))
    page.wait_for_timeout(60)
    heads = page.locator("div.comparison th").all_inner_texts()
    assert heads == ["Measure", "Pinned", "Current"], heads
    cells = page.locator("div.comparison td").all_inner_texts()
    rows = [cells[i:i + 3] for i in range(0, len(cells), 3)]
    assert any(row[1] != row[2] for row in rows), rows
    page.get_by_role("button", name="Remove pin").click()
    assert page.locator("div.comparison table").count() == 0
    if other:
        page.get_by_role("button", name="Pin this run").click()
        go(page, kind, slug, "a-" + other)
        assert page.locator("div.comparison table").count() == 0
        go(page, kind, slug, "a-" + aid)
        assert page.locator("div.comparison table").count() == 0
    fits(page)


def place_all(page, kind, slug, aid, pairs, why):
    go(page, kind, slug, "a-" + aid)
    assert "could not be shown" not in page.inner_text("body")
    assert why not in page.inner_text("body")
    for item, bucket in pairs:
        page.get_by_role("button", name=item, exact=True).first.click()
        page.get_by_role("button", name="Put here in " + bucket, exact=True).click()
    page.get_by_role("button", name="Check", exact=True).first.click()
    page.wait_for_timeout(80)
    assert why in page.inner_text("body")
    fits(page)


def save_plan(page, kind, slug, aid, fields):
    go(page, kind, slug, "a-" + aid)
    assert "could not be shown" not in page.inner_text("body")
    for field in fields:
        page.locator("#pl-" + field).fill("Synthetic note for " + field)
    page.get_by_role("button", name="Save my plan").click()
    page.reload()
    page.wait_for_selector("#pl-" + fields[0])
    assert page.locator("#pl-" + fields[0]).input_value() == "Synthetic note for " + fields[0]
    fits(page)


def run(cases):
    passed = total = 0
    only = [arg for arg in sys.argv[1:] if arg != "-v"]
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for width, height in ((390, 844), (1280, 800)):
            for name, case in cases:
                if only and name not in only:
                    continue
                page = browser.new_page(viewport={"width": width, "height": height})
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.set_default_timeout(4000)
                total += 1
                try:
                    case(page)
                    assert not errors, errors
                    passed += 1
                    print("PASS", width, name)
                except Exception as error:
                    print("FAIL", width, name, str(error)[:400])
                    if "-v" in sys.argv:
                        traceback.print_exc()
                page.close()
        browser.close()
    print("%d/%d PASS" % (passed, total))
    sys.exit(0 if passed == total else 1)
