"""Phase 10 BargainBout: bargaining zone includes the endpoints and rejects an outside offer."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from p10_kd_course import sim_ok, run

KIND, SLUG = "courses", "bargainbout-negotiation-guide"


def test_bargainbout_baseline(page):
    sim_ok(page, KIND, SLUG, "offer", [
        ("Offer works for both? (1 = yes)", 1, 0.01),
        ("Size of the zone (buyer max minus seller min)", 20, 0.01),
    ])


def test_bargainbout_2(page):
    sim_ok(page, KIND, SLUG, "offer", [("Offer works for both? (1 = yes)", 1, 0.01)], steps=[("Offer on the table", 80)])
    sim_ok(page, KIND, SLUG, "offer", [("Offer works for both? (1 = yes)", 1, 0.01)], steps=[("Offer on the table", 100)])
    sim_ok(page, KIND, SLUG, "offer", [("Offer works for both? (1 = yes)", 0, 0.01)], steps=[("Offer on the table", 101)])


if __name__ == "__main__":
    run([
        ("test_bargainbout_baseline", test_bargainbout_baseline),
        ("test_bargainbout_2", test_bargainbout_2),
    ])
