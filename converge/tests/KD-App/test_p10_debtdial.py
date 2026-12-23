"""Phase 10 DebtDial: loan payoff and four-rate payment set, plus pin and compare."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from p10_kd_course import pin_compare, sim_ok, run

KIND, SLUG = "courses", "debtdial-capital"


def test_debtdial_baseline(page):
    sim_ok(page, KIND, SLUG, "sim-amortize", [("Monthly payment", 5303.28, 0.05)])
    sim_ok(page, KIND, SLUG, "sim-rate-set", [
        ("Payment at the lowest rate", 100, 0.01),
        ("Payment at 2 points higher", 101.1, 0.1),
    ])


def test_debtdial_2(page):
    pin_compare(page, KIND, SLUG, "sim-rate-set")


if __name__ == "__main__":
    run([
        ("test_debtdial_baseline", test_debtdial_baseline),
        ("test_debtdial_2", test_debtdial_2),
    ])
