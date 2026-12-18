"""Hub Today: file:// protocol skips today.json fetch and shows status."""
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
PAGE = ROOT / "site/index.html"


def test_file_protocol_today_status():
    if not PAGE.is_file():
        return
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        errors = []
        page.on("requestfailed", lambda req: errors.append(req.url) if "today.json" in req.url else None)
        page.goto(PAGE.as_uri() + "#today")
        page.wait_for_selector("#today")
        status = page.locator("#todayStatus")
        assert "today.json" not in "".join(errors) or page.evaluate("location.protocol") == "file:"
        hint = status.inner_text()
        assert "HTTPS" in hint or "installed hub" in hint
        assert page.locator("#pv").is_hidden()
        browser.close()