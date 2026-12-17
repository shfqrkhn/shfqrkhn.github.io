"""Offline two-width harness for the Phase 10 tool fixtures."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright


def run(slug, *checks):
    site = Path(os.getenv("P10_TEST_SITE", Path(__file__).resolve().parents[2] / "site"))
    url = next(site.glob("*/" + slug + "/index.html")).as_uri()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for width, height in [(390, 844), (1280, 800)]:
            page = browser.new_page(viewport=dict(width=width, height=height))
            page.set_default_timeout(6000)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.route("http**", lambda route: route.abort())
            page.goto(url)
            page.keyboard.press("Tab")
            page.keyboard.press("Shift+Tab")
            for check in checks:
                check(page)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), check
                assert not errors, errors
                print(slug, width, check.__name__, "passed")
            page.reload()
            page.wait_for_timeout(200)
            assert not errors, errors
            page.close()
        browser.close()


def poll(page, expression):
    for _ in range(120):
        if page.evaluate(expression):
            return
        page.wait_for_timeout(50)
    raise AssertionError(expression)
