"""Phase 10 BatchBrigade: two-task schedule, cycle rejection and PDCA path map."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from p10_kd_course import fits, go, run, sim_ok

KIND, SLUG = "courses", "batchbrigade-operations-reader"


def test_batchbrigade_baseline(page):
    sim_ok(page, KIND, SLUG, "schedule", [
        ("B after A", 5, 0.01),
        ("A and B in parallel", 3, 0.01),
    ])
    go(page, KIND, SLUG, "a-task-schedule")
    body = page.inner_text("main")
    assert "Schedule two tasks" in body and "could not be shown" not in body
    assert "Project finish: 5 days" in body
    fits(page)


def test_batchbrigade_2(page):
    go(page, KIND, SLUG, "a-task-schedule")
    page.get_by_label("B starts after A").uncheck()
    page.wait_for_timeout(40)
    assert "Project finish: 3 days" in page.inner_text("main")
    page.get_by_label("B starts after A").check()
    page.wait_for_timeout(40)
    assert "Project finish: 5 days" in page.inner_text("main")
    page.get_by_role("button", name="Try a cycle").click()
    text = page.inner_text("main")
    assert "cycle" in text.lower() and "Project finish: 5 days" in text
    fits(page)


def test_batchbrigade_3(page):
    go(page, KIND, SLUG, "a-pdca-loop")
    page.evaluate("() => { const k = Object.keys(localStorage).find(x => x.endsWith('.progress')); if (k) localStorage.removeItem(k); }")
    page.reload()
    page.wait_for_selector("[data-k]")
    page.get_by_role("button", name="Plan a small trial").click()
    figure = page.locator("figure", has_text="Paths you have tried")
    assert figure.count() == 1
    page.get_by_role("button", name="Collect the observed wait").click()
    page.get_by_role("button", name="Continue the cycle").click()
    page.get_by_role("button", name="Finish the current review").click()
    figure = page.locator("figure", has_text="Paths you have tried")
    figure.locator("summary", has_text="Read this map as text").click()
    text = figure.inner_text()
    assert "Choose the first step" in text
    assert text.count("Choose the first step") == 1
    assert "The trial is recorded" in text
    fits(page)


if __name__ == "__main__":
    run([
        ("test_batchbrigade_baseline", test_batchbrigade_baseline),
        ("test_batchbrigade_2", test_batchbrigade_2),
        ("test_batchbrigade_3", test_batchbrigade_3),
    ])
