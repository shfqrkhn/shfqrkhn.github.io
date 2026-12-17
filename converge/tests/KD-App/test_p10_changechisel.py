"""Phase 10 ChangeChisel: baseline order and review path without leaking unseen steps."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from p10_kd_course import fits, go, run

KIND, SLUG = "courses", "changechisel-change-control"


def test_changechisel_baseline(page):
    go(page, KIND, SLUG, "a-versions")
    assert "Order the baseline decision" in page.inner_text("main")
    go(page, KIND, SLUG, "a-review-path")
    assert "Trace a returned change request" in page.inner_text("main")
    fits(page)


def test_changechisel_2(page):
    go(page, KIND, SLUG, "a-versions")
    items = [
        "Propose revision B",
        "Review revision B",
        "Approve revision B",
        "Record revision B as the new baseline",
    ]
    shown = page.locator("main").inner_text()
    assert all(item in shown for item in items)
    page.get_by_role("button", name="Check", exact=True).click()
    page.wait_for_timeout(60)
    text = page.inner_text("main")
    assert "Feedback" in text
    assert "Approval and recording the baseline are separate steps" in text or "Record the decision" in text
    fits(page)


def test_changechisel_3(page):
    go(page, KIND, SLUG, "a-review-path")
    page.evaluate("() => { const k = Object.keys(localStorage).find(x => x.endsWith('.progress')); if (k) localStorage.removeItem(k); }")
    page.reload()
    page.wait_for_selector("[data-k]")
    assert "Version C is the recorded baseline" not in page.inner_text("main")
    page.get_by_role("button", name="Return for evidence").click()
    page.get_by_role("button", name="Review the revised proposal").click()
    figure = page.locator("figure", has_text="Paths you have tried")
    assert figure.count() == 1
    figure.locator("summary", has_text="Read this map as text").click()
    text = figure.inner_text()
    assert "Revision B is proposed" in text
    assert "Version C is the recorded baseline" not in text
    assert "Only a recorded baseline update" not in text
    fits(page)


if __name__ == "__main__":
    run([
        ("test_changechisel_baseline", test_changechisel_baseline),
        ("test_changechisel_2", test_changechisel_2),
        ("test_changechisel_3", test_changechisel_3),
    ])
