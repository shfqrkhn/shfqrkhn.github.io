"""Phase 10 PivotPassport: strategy and wedge placement grids."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from p10_kd_course import place_all, run

KIND, SLUG = "courses", "pivotpassport-strategy-reader"


def test_pivotpassport_baseline(page):
    place_all(page, KIND, SLUG, "strategy", [
        ("A budget airline selling the cheapest seat on every route", "Cost leadership: industry-wide, lower cost"),
        ("A luxury brand sold worldwide for its image", "Differentiation: industry-wide, unique value"),
        ("A low-cost clinic that serves only one rural region", "Focused cost leadership: narrow segment, lower cost"),
        ("A boutique that fits custom bikes for tall riders", "Focused differentiation: narrow segment, unique value"),
    ], "Wide scope, with lower cost as the basis.")


def test_pivotpassport_2(page):
    place_all(page, KIND, SLUG, "wedges", [
        ("Loyal customers pay a premium and scale keeps unit cost low", "High buyer value, low supplier cost"),
        ("Superior service earns a premium, but staff costs are high", "High buyer value, high supplier cost"),
        ("A plain product that a lean process makes very cheaply", "Low buyer value, low supplier cost"),
        ("A product with no loyal buyers made in a small, inefficient plant", "Low buyer value, high supplier cost"),
    ], "Value is high but so is cost.")


if __name__ == "__main__":
    run([
        ("test_pivotpassport_baseline", test_pivotpassport_baseline),
        ("test_pivotpassport_2", test_pivotpassport_2),
    ])
