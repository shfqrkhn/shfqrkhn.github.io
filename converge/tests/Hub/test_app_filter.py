"""Hub Apps name filter hides non-matching tiles."""
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
HUB = ROOT / "site/index.html"


def main():
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 390, "height": 844})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(HUB.resolve().as_uri())
        page.locator('.omn-tabs [data-omn-panel-target="apps"]').click()
        page.locator("#appFilter").wait_for()
        before = page.locator("#panel-apps li.launch").evaluate_all(
            "els => els.filter(e => e.getClientRects().length > 0).length"
        )
        assert before > 5, before
        page.fill("#appFilter", "zzzz-no-such-app")
        page.wait_for_timeout(50)
        assert page.locator("#panel-apps li.launch").evaluate_all(
            "els => els.filter(e => !e.hidden && e.getClientRects().length > 0).length"
        ) == 0
        page.fill("#appFilter", "Flexx")
        page.wait_for_timeout(50)
        visible = page.locator("#panel-apps li.launch:not([hidden]) .nm").all_text_contents()
        assert any("Flexx" in n for n in visible), visible
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not errors, errors
        browser.close()
    print("PASS hub app filter")


if __name__ == "__main__":
    main()
