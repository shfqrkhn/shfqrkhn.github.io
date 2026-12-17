"""Isolated Chromium sessions for offline games and personal tools."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright


def run_local(path, *checks):
    root = Path(__file__).resolve().parents[2]
    temp = os.environ.get("P10_PREVIEW")
    page_path = (Path(temp).resolve() / (path.split("/")[1].split("-")[0] + ".html")
                 if temp else root / "site" / path)
    assert page_path.is_file(), page_path
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for width, height in ((390, 844), (1280, 800)):
            page = browser.new_page(viewport={"width": width, "height": height})
            page.set_default_timeout(7000)
            errors = []
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            url = "https://offline.test/" + path
            page.route("http**", lambda r: r.fulfill(path=page_path) if r.request.url == url else r.abort())
            page.context.set_offline(True)
            page.goto("https://offline.test/" + path)
            for check in checks:
                check(page)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                assert not errors, errors
                print(width, check.__name__, "passed")
            page.context.close()
        browser.close()
