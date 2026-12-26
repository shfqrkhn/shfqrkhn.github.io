"""Levy Lasagna (where your property tax goes) in StashSensei.

Source page with the vendor markers expanded, served over a local port so its own CSP applies. Synthetic data."""
import unittest

from playwright.sync_api import expect

from builder import test_week_timer_bill as base

PDF = "https://www.toronto.ca/wp-content/uploads/2020/01/8ca8-Property-Tax-Brochure.pdf"


class LevyLasagna(base.Page):
    PATTERN = "*-StashSensei-v*.html"

    def start(self):
        self.page.goto(self.url + "#calc/levy-lasagna")
        self.page.wait_for_selector(".fc-form")

    def table(self):
        return [r.split("\t") for r in self.page.locator(".fc-out tbody tr").all_inner_texts()]

    def paste(self, text):
        box = self.page.locator("#levy-paste")
        if not box.is_visible():
            self.page.locator("#levy summary").click()
        box.fill(text)
        self.page.get_by_role("button", name="Use these lines").click()

    def test_pasted_percentages_split_the_bill(self):
        expect(self.page.locator("#ff-calc-h")).to_contain_text("Levy Lasagna")
        self.paste("Police, 25%\nTransit\t20.5 %\nEverything else: 54.5%\nno number here")
        expect(self.page.locator("#levy-msg")).to_contain_text("1 line could not be read")
        self.page.locator("#i-levy-lasagna-total").fill("2000")
        expect(self.page.locator(".fc-out tbody tr").first).to_contain_text("500.00")
        self.assertEqual([r[0] for r in self.table()], ["Police", "Transit", "Everything else"])
        self.assertIn("410.00", self.table()[1])
        expect(self.page.locator(".fc-warn")).to_have_count(0)
        self.page.reload()
        self.page.wait_for_selector(".fc-out tbody tr")
        self.assertEqual(len(self.table()), 3)
        saved = self.page.evaluate("JSON.parse(localStorage.getItem('pennyplanner.calc.v1'))['levy-lasagna']")
        self.assertEqual([r["name"] for r in saved["parts"]], ["Police", "Transit", "Everything else"])
        self.assert_fits_phone("#ff-calc")

    def test_amounts_are_scaled_and_bad_paste_changes_nothing(self):
        self.paste("Water $1,500.00\nRoads 500")
        self.page.locator("#i-levy-lasagna-total").fill("100")
        expect(self.page.locator(".fc-out tbody tr").first).to_contain_text("75.00")
        self.paste("Water 50%\nRoads 500")
        expect(self.page.locator("#levy-msg")).to_contain_text("not both")
        self.paste("nothing to read")
        expect(self.page.locator("#levy-msg")).to_contain_text("No lines")
        self.assertEqual([r[0] for r in self.table()], ["Water", "Roads"])
        self.paste("<img src=x onerror=alert(1)> 5")
        self.assertEqual(self.page.locator("#ff-calc img").count(), 0)

    def test_toronto_example_is_cited_and_adds_up(self):
        self.page.locator("#levy summary").click()
        self.page.get_by_role("button", name="Load the Toronto 2026 example").click()
        expect(self.page.locator("#i-levy-lasagna-total")).to_have_value("4252")
        rows = self.table()
        self.assertEqual(len(rows), 9)
        self.assertEqual([rows[0][0], rows[0][-2]], ["Transit", "814.00"])
        self.assertEqual(sum(round(float(r[-2].replace(",", ""))) for r in rows), 4252)
        box = self.page.locator("#levy")
        for part in ("City of Toronto", "April 2026", "$692,140", "education", "not per household"):
            expect(box).to_contain_text(part)
        self.assertEqual(box.locator("a").get_attribute("href"), PDF)


if __name__ == "__main__":
    unittest.main()
