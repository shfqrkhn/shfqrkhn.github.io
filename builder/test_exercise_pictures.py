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
            assert pg.evaluate("document.documentElement.scrollWidth<=document.documentElement.clientWidth+1")
            pg.click("[data-action=show-licences]") if pg.is_visible("[data-action=show-licences]") else pg.evaluate("showLicences()")
            assert "Everkinetic" in pg.inner_text("#modal-content")
            assert not errors, errors
            b.close()


if __name__ == "__main__":
    unittest.main()
