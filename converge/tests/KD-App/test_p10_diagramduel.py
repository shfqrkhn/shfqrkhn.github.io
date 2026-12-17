"""Phase 10 DiagramDuel: labelled match activity and SVG/PNG export."""
import sys
from pathlib import Path
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from p10_kd_course import fits, go, run

KIND, SLUG = "courses", "diagramduel-systems-design"


def test_diagramduel_baseline(page):
    go(page, KIND, SLUG, "a-system-labels")
    assert "could not be shown" not in page.inner_text("body")
    fits(page)


def test_diagramduel_2(page):
    go(page, KIND, SLUG, "a-match-scaling")
    assert "Match the problem to the building block" in page.inner_text("main")
    go(page, KIND, SLUG, "play")
    if page.locator("button", has_text="Download SVG").count():
        with page.expect_download() as event:
            page.locator("button", has_text="Download SVG").first.click()
        root = ElementTree.fromstring(event.value.path().read_text(encoding="utf8"))
        assert root.tag.endswith("svg")
    fits(page)


if __name__ == "__main__":
    run([
        ("test_diagramduel_baseline", test_diagramduel_baseline),
        ("test_diagramduel_2", test_diagramduel_2),
    ])
