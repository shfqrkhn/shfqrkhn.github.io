"""Phase 10 SpecSpinner: vague-word lint flags whole words and leaves the draft unchanged."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from p10_kd_course import fits, go, place_all, run

KIND, SLUG = "courses", "specspinner-requirements-guide"


def test_specspinner_baseline(page):
    place_all(page, KIND, SLUG, "clarity-check", [
        ("The system must respond fast", "Vague"),
        ("The service must restore from backup within 4 hours", "Measurable"),
    ], "Fast has no number")


def test_specspinner_2(page):
    go(page, KIND, SLUG, "a-requirement-draft")
    page.locator("#pl-draft").fill("The system must respond fast after breakfast.")
    page.locator("#pl-criterion").fill("Restore within 4 hours.")
    page.get_by_role("button", name="Check wording").click()
    text = page.inner_text("main")
    assert "fast" in text.lower()
    assert "breakfast" in page.locator("#pl-draft").input_value()
    assert page.locator("#pl-draft").input_value() == "The system must respond fast after breakfast."
    assert "The draft is unchanged." in text
    assert page.locator("mark").all_text_contents() == ["fast"]
    fits(page)


if __name__ == "__main__":
    run([
        ("test_specspinner_baseline", test_specspinner_baseline),
        ("test_specspinner_2", test_specspinner_2),
    ])
