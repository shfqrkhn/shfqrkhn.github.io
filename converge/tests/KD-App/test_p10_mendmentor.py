"""Phase 10 MendMentor: availability, spares and weighted lens scores."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from p10_kd_course import sim_ok, run

KIND, SLUG = "courses", "mendmentor-equipment-decisions"


def test_mendmentor_baseline(page):
    sim_ok(page, KIND, SLUG, "uptime", [
        ("Availability", 99, 0.01),
        ("Hours down in a year at this rate", 87.6, 0.1),
    ])


def test_mendmentor_2(page):
    sim_ok(page, KIND, SLUG, "spares", [
        ("Availability without a spare", 91.24, 0.01),
        ("Availability with a spare", 99.21, 0.01),
    ])


def test_mendmentor_3(page):
    sim_ok(page, KIND, SLUG, "lens-weights", [
        ("Score of option A (low cost)", 3, 0.01),
        ("Score of option B (with a spare)", 3.75, 0.01),
        ("Higher score (1 = A, 2 = B, 0 = tie)", 2, 0.01),
    ])


if __name__ == "__main__":
    run([
        ("test_mendmentor_baseline", test_mendmentor_baseline),
        ("test_mendmentor_2", test_mendmentor_2),
        ("test_mendmentor_3", test_mendmentor_3),
    ])
