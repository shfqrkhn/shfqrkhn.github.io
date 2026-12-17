"""Phase 10 AmpAuditor: pin and compare on the payback simulator."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from p10_kd_course import pin_compare, result, sim_ok, skip_guess, go, fits, run

KIND, SLUG = "courses", "ampauditor-energy-audit"


def test_ampauditor_baseline(page):
    sim_ok(page, KIND, SLUG, "simple-payback", [
        ("Simple payback", 6.0, 0.01),
        ("Annual energy savings", 1000.0, 0.01),
    ])
    skip_guess(page)
    page.get_by_label("Electricity rate", exact=True).fill("0")
    page.wait_for_timeout(40)
    body = page.inner_text("body")
    assert "could not be shown" not in body
    fits(page)


def test_ampauditor_2(page):
    pin_compare(page, KIND, SLUG, "simple-payback")
    go(page, KIND, SLUG, "a-simple-payback")
    skip_guess(page)
    page.get_by_role("button", name="Pin this run").click()
    pinned = result(page, "Simple payback")
    page.get_by_label("Installed cost", exact=True).fill("8000")
    page.wait_for_timeout(40)
    cells = page.locator("div.comparison td").all_inner_texts()
    assert str(int(pinned)) in "".join(cells) or any("6" in cell for cell in cells)
    fits(page)


if __name__ == "__main__":
    run([
        ("test_ampauditor_baseline", test_ampauditor_baseline),
        ("test_ampauditor_2", test_ampauditor_2),
    ])
