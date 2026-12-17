"""Offline Phase 10 checks for towertinkerer."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from p10_local_pages import run_local


def test_towertinkerer_baseline(page):
    page.evaluate("document.querySelectorAll('details').forEach(el => el.open=true)")
    for name, quantity in (("First build", "1"), ("Second build", "2")):
        page.locator("#cpu-qty").fill(quantity)
        page.locator("#tt-build-name").fill(name)
        page.locator("#tt-save-build").click()
    assert "1 → 2" in page.locator("#tt-build-diff").inner_text()
    saved = page.evaluate("localStorage.getItem('towertinkerer.builds.v1')")
    assert "price" not in saved
    page.locator("#cpu-qty").fill("0")
    assert page.evaluate("localStorage.getItem('towertinkerer.builds.v1')") == saved
    page.reload()
    assert page.locator("#tt-build-a option").count() == 2


if __name__ == "__main__":
    run_local("guides/towertinkerer-pc-workstation-guide/index.html", test_towertinkerer_baseline)
