"""Offline Phase 10 checks for rootroutine."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from p10_local_pages import run_local


def test_rootroutine_baseline(page):
    from datetime import date, timedelta
    page.evaluate("document.querySelectorAll('details').forEach(node => node.open=true)")
    page.select_option("#citySelector", index=1)
    page.fill("#cal-year", "2028")
    def dates():
        with page.expect_download() as event:
            page.locator("#cal-file").click()
        text = event.value.path().read_text(encoding="utf8")
        return [date.fromisoformat(line.split(":")[1]) for line in text.splitlines() if line.startswith("DTSTART;VALUE=DATE:")]
    base = dates()
    page.locator("#frost-margin").evaluate("input => { input.value=1; input.dispatchEvent(new Event('input')); }")
    assert page.locator("#frost-margin-days").inner_text() == "+1 day"
    assert base and dates() == [day + timedelta(days=1) for day in base]


if __name__ == "__main__":
    run_local("guides/rootroutine-planting-calendar/index.html", test_rootroutine_baseline)
