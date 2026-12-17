"""Phase 10 ScrupleScale: STAR and resume reflection plans survive reload."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from p10_kd_course import save_plan, run

KIND, SLUG = "courses", "scruple-scale-ethics-guide"


def test_scruplescale_baseline(page):
    save_plan(page, KIND, SLUG, "star", ["situation", "task", "action", "result"])


def test_scruplescale_2(page):
    save_plan(page, KIND, SLUG, "resume", ["action", "result"])


if __name__ == "__main__":
    run([
        ("test_scruplescale_baseline", test_scruplescale_baseline),
        ("test_scruplescale_2", test_scruplescale_2),
    ])
