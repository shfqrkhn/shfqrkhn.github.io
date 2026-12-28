"""FlexxFiles shows start and end pictures for an exercise that has them, with credit and licence, and none for one that does not."""
import pathlib
import unittest
from playwright.sync_api import sync_playwright

PAGE = pathlib.Path(__file__).resolve().parents[1] / "site/apps/flexxfiles-workout-log/index.html"
LOADED = "els=>Promise.all(els.map(i=>i.decode().then(()=>i.naturalWidth,()=>0)))"

class ExercisePictures(unittest.TestCase):
    def test_first_card_shows_credited_pictures(self):
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page(viewport={"width": 390, "height": 844})
            errors = []
            pg.on("pageerror", lambda e: errors.append(str(e)))
            pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            pg.goto(PAGE.as_uri()); pg.wait_for_selector("body.ready")
            pg.click("[data-action=start-workout]")
            pg.wait_for_selector("#view-train details.guide")
            name = pg.locator("#view-train .current-exercise").first.inner_text()
            pg.locator("#view-train details.guide summary").first.click()
            first = pg.locator("#view-train details.guide").first
            imgs = first.locator(".expics img")
            assert imgs.count() == 2, ("two pictures for the first exercise", name, imgs.count())
            assert all(w > 0 for w in imgs.evaluate_all(LOADED)), "pictures load under the page policy"
            assert [imgs.nth(i).get_attribute("alt") for i in (0, 1)] == [name + ", start position", name + ", end position"]
            assert "CC BY-SA 4.0" in first.locator(".expics").inner_text()
            assert pg.evaluate("exercisePicsHtml('No Such Lift')") == ""
            for lift in ("Chest Press", "Shoulder Press", "DB Bench Press", "DB RDL", "Incline DB Press",
                         "Seated DB Press", "45-Degree Back Extension", "Neutral-Grip Pulldown"):
                html = pg.evaluate("n=>exercisePicsHtml(n)", lift)
                assert html.count("<img") == 2 and "CC BY-SA 4.0" in html, lift
            for lift in ("Incline Chest Press", "Incline Machine Press"):
                html = pg.evaluate("n=>exercisePicsHtml(n)", lift)
                assert html.count("<img") == 2 and "3D view" in html and "MIT" in html and "CC BY-SA" not in html, lift
            # no drawing shows these as done here (lying curl, barbell row, unsupported split squat)
            for lift in ("Standing Leg Curl", "Chest-Supported DB Row", "Supported Split Squat"):
                assert pg.evaluate("n=>exercisePicsHtml(n)", lift) == "", lift
            assert pg.evaluate("document.documentElement.scrollWidth<=document.documentElement.clientWidth+1")
            pg.click("[data-action=show-licences]") if pg.is_visible("[data-action=show-licences]") else pg.evaluate("showLicences()")
            assert "Everkinetic" in pg.inner_text("#modal-content")
            assert not errors, errors
            b.close()


if __name__ == "__main__":
    unittest.main()
