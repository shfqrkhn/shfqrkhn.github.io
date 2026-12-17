"""Offline Phase 10 checks for nesteggninja."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from p10_local_pages import run_local


def test_nesteggninja_baseline(page):
    page.goto(page.url + "#calc/retirement-planner")
    f = page.frame_locator("#ff-retire-frame")
    f.locator("#nc-save-A").wait_for(state="attached")
    assert f.locator("#nc-assumptions").count() == 1


if __name__ == "__main__":
    run_local("apps/stashsensei-budget/index.html", test_nesteggninja_baseline)
