"""Phase 10 RatioRodeo: pin and compare on break-even and variance calculators."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from p10_kd_course import go, pin_compare, result, sim_ok, skip_guess, fits, run

KIND, SLUG = "courses", "ratiorodeo-accounting-calculators"


def test_ratiorodeo_baseline(page):
    sim_ok(page, KIND, SLUG, "sim-cvp", [("Break-even units", 5000, 0.01)])
    skip_guess(page)
    page.get_by_label("Total fixed costs", exact=True).fill("100000")
    page.get_by_label("Selling price per unit", exact=True).fill("20")
    page.get_by_label("Variable cost per unit", exact=True).fill("5")
    page.wait_for_timeout(50)
    assert abs(result(page, "Break-even units") - (100000 / 15)) <= 1
    fits(page)


def test_ratiorodeo_2(page):
    go(page, KIND, SLUG, "a-sim-cvp")
    skip_guess(page)
    page.get_by_label("Total fixed costs", exact=True).fill("100000")
    page.get_by_label("Selling price per unit", exact=True).fill("20")
    page.get_by_label("Variable cost per unit", exact=True).fill("5")
    page.wait_for_timeout(40)
    page.get_by_role("button", name="Pin this run").click()
    page.get_by_label("Selling price per unit", exact=True).fill("15")
    page.wait_for_timeout(40)
    assert abs(result(page, "Break-even units") - 10000) <= 1
    text = page.locator("div.comparison").inner_text()
    assert "6666.67" in text
    assert "10000.00" in text or "10000" in text
    go(page, KIND, SLUG, "a-sim-variances")
    assert page.locator("div.comparison table").count() == 0
    pin_compare(page, KIND, SLUG, "sim-cvp", other="sim-variances")


if __name__ == "__main__":
    run([
        ("test_ratiorodeo_baseline", test_ratiorodeo_baseline),
        ("test_ratiorodeo_2", test_ratiorodeo_2),
    ])
