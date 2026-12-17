"""Phase 10 TrialTrek: one-cent journal imbalance stays unbalanced."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from p10_kd_course import sim_ok, run

KIND, SLUG = "courses", "trialtrek-accounting-reader"


def test_trialtrek_baseline(page):
    sim_ok(page, KIND, SLUG, "entry", [
        ("Debits minus credits", 1, 0.01),
        ("Balanced? (1 = yes, 0 = no)", 0, 0.01),
    ])


def test_trialtrek_2(page):
    sim_ok(page, KIND, SLUG, "entry", [
        ("Debits minus credits", 0, 0.01),
        ("Balanced? (1 = yes, 0 = no)", 1, 0.01),
    ], steps=[("Credit: Sales revenue", 10)])


if __name__ == "__main__":
    run([
        ("test_trialtrek_baseline", test_trialtrek_baseline),
        ("test_trialtrek_2", test_trialtrek_2),
    ])
