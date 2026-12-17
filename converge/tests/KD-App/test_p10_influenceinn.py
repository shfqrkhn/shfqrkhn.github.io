"""Phase 10 InfluenceInn: perception-check plan keeps observation separate from explanation."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from p10_kd_course import save_plan, run

KIND, SLUG = "courses", "influenceinn-leadership-reader"


def test_influenceinn_baseline(page):
    save_plan(page, KIND, SLUG, "perception-check", ["observation", "explanation", "check"])


if __name__ == "__main__":
    run([("test_influenceinn_baseline", test_influenceinn_baseline)])
