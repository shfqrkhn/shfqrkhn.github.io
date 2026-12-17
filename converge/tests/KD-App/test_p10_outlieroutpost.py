"""Phase 10 OutlierOutpost: fence check plus paste-your-own sample summary."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from p10_kd_course import fits, go, result, sim_ok, run

KIND, SLUG = "courses", "outlieroutpost-data-reader"


def test_outlieroutpost_baseline(page):
    sim_ok(page, KIND, SLUG, "box-plot", [
        ("Upper fence", 12.5, 0.05),
        ("Largest value flagged? (1 = yes)", 0, 0.01),
    ], steps=[("Largest value in the sample", 12)])
    sim_ok(page, KIND, SLUG, "box-plot", [("Largest value flagged? (1 = yes)", 1, 0.01)],
           steps=[("Largest value in the sample", 13)])


def test_outlieroutpost_2(page):
    go(page, KIND, SLUG, "a-own-sample")
    assert "Summarize your own numbers" in page.inner_text("main")
    page.locator("#sample-text").fill("1,2,3,4,5,6,7,100")
    page.get_by_role("button", name="Summarize sample").click()
    assert abs(result(page, "Median") - 4.5) <= 0.05
    assert abs(result(page, "Q1") - 2.5) <= 0.05
    assert abs(result(page, "Q3") - 6.5) <= 0.05
    assert abs(result(page, "Upper fence") - 12.5) <= 0.05
    assert page.locator("dd").filter(has_text="100").count() >= 1
    assert page.locator("svg[aria-label='Box plot of the pasted sample']").count() == 1
    page.locator("#sample-text").fill("1 2 three 4")
    page.get_by_role("button", name="Summarize sample").click()
    status = page.inner_text("main")
    assert "not a finite number" in status and "character" in status
    page.locator("#sample-text").fill("5 5 5 5")
    page.get_by_role("button", name="Summarize sample").click()
    assert abs(result(page, "Median") - 5) <= 0.01
    assert "none" in page.inner_text("main").lower()
    fits(page)


if __name__ == "__main__":
    run([
        ("test_outlieroutpost_baseline", test_outlieroutpost_baseline),
        ("test_outlieroutpost_2", test_outlieroutpost_2),
    ])
