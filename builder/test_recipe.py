"""B2/B3: the SpoonSpool recipe that the Library record points to, on the built page. Synthetic data only."""
import unittest

from builder import browser_harness as base, catalogue
from builder.browser_harness import ORIGIN

RECORDS = [record for record, _ in catalogue.records() if record["kind"] == "recipe"]
RECORD = RECORDS[0]
HOME = ORIGIN + "/library/cook/#recipe/"
ROUTE = HOME + RECORD["id"]


class Recipe(base.OfflineFiles):

    def opened(self):
        page = self.tab(hub=True)
        page.set_viewport_size({"width": 320, "height": 720})
        page.goto(ROUTE)
        page.wait_for_load_state("load")
        page.wait_for_timeout(500)
        return page

    def keys(self, page):
        # The platform's one-time migration marker and the scroll-resume courtesy key are not records of the person.
        return page.evaluate("""()=>Object.fromEntries(Object.entries(localStorage)
            .filter(([k])=>k!=='omnevum.vault.migrated.v1' && !k.startsWith('omn.resume.')))""")

    def text(self, page, name):
        return page.locator("#ing li", has_text=name).first.inner_text()

    def test_reading_writes_no_record(self):
        page = self.opened()
        self.assertEqual(self.keys(page), {})
        page.reload()
        page.wait_for_timeout(500)
        self.assertEqual(self.keys(page), {})

    def test_two_to_five_scaling_leaves_times_and_taste_items_alone(self):
        page = self.opened()
        first = catalogue.payload(RECORD)["ingredients"][0]
        self.assertIn(first["amt"] + " " + first["units"], self.text(page, "large egg"))
        for _ in range(3):
            page.click("#b-up")
        self.assertEqual(page.locator("#b-val").inner_text().replace("\xa0", " "), "2 1/2x")
        self.assertIn("15 large eggs", self.text(page, "large egg"))
        self.assertIn("to taste", self.text(page, "cayenne"))
        self.assertIn("5 minutes on High Pressure", page.locator("body").inner_text())
        self.assertEqual(self.keys(page), {"egg-salad-batch": "5"})
        self.assertEqual(page.evaluate("document.documentElement.scrollWidth-innerWidth"), 0)

    def test_a_saved_batch_and_note_survive(self):
        page = self.opened()
        page.evaluate("()=>{localStorage.setItem('egg-salad-batch','4');localStorage.setItem('egg-salad-user-notes','synthetic note')}")
        page.reload()
        page.wait_for_timeout(500)
        self.assertEqual(page.locator("#b-val").inner_text(), "2x")
        self.assertEqual(self.keys(page), {"egg-salad-batch": "4", "egg-salad-user-notes": "synthetic note"})

    def test_every_record_opens_directly_with_its_own_ingredients(self):
        for record in RECORDS:
            with self.subTest(record["id"]):
                page = self.tab(hub=True)
                page.goto(HOME + record["id"])
                page.wait_for_load_state("load")
                page.wait_for_timeout(500)
                self.assertIn(record["title"], page.title())
                self.assertEqual(page.locator("#ing li").count(), len(catalogue.payload(record)["ingredients"]))
                self.assertEqual(self.keys(page), {})

    def test_print_shows_the_recipe_without_controls(self):
        page = self.opened()
        page.emulate_media(media="print")
        self.assertTrue(page.locator("#ing li").first.is_visible())
        self.assertFalse(page.locator("#cook-open").is_visible())


if __name__ == "__main__":
    unittest.main()
