"""Crock Clock (kimchi) and Rise Rewinder (dough) timing in SpoonSpool.

Source page with the vendor markers expanded, served over a local port so its own CSP applies. Synthetic data."""
import unittest

from playwright.sync_api import expect

from builder import test_week_timer_bill as base

UGA = "https://fieldreport.caes.uga.edu/publications/C1362/homemade-kimchi-a-science-based-guide-to-safe-fermentation/"


class Timing(base.Page):
    PATTERN = "*-SpoonSpool-v*.html"

    def keys(self):
        return self.page.evaluate("Object.keys(localStorage).filter(k => k.startsWith('spoon.'))")

    def test_resume_restores_scroll_after_reload(self):
        self.page.set_viewport_size({"width": 390, "height": 400})
        self.page.evaluate("()=>window.scrollTo(0, 1000000000)")
        self.page.wait_for_timeout(450)
        before = self.page.evaluate("()=>window.scrollY")
        self.assertGreater(before, 100)
        saved = self.page.evaluate("()=>JSON.parse(localStorage.getItem('omn.resume.spoonspool.v1')||'null')")
        self.assertIsNotNone(saved)
        self.assertEqual(saved["schemaVersion"], 1)
        self.assertAlmostEqual(saved["y"], before, delta=60)
        self.page.reload()
        self.page.wait_for_timeout(400)
        restored = self.page.evaluate("()=>({y: window.scrollY, max: document.documentElement.scrollHeight - innerHeight})")
        self.assertGreater(restored["y"], 100)
        self.assertAlmostEqual(restored["y"], min(before, restored["max"]), delta=60)

    def test_crock_clock_counts_from_packing(self):
        self.page.locator("#kimchi summary").click()
        out = self.page.locator("#kimchi-out")
        expect(out).to_contain_text("when you packed")
        self.page.locator("#kimchi-start").fill("2026-06-01T18:00")
        for part in ("Jun 3", "6:00", "Jun 6", "Jun 8", "Jun 15", "4.6"):
            expect(out).to_contain_text(part)
        box = self.page.locator("#kimchi")
        for part in ("University of Georgia", "2025", "loosely covered", "5 \u00b0C", "mould", "Throw it out"):
            expect(box).to_contain_text(part)
        self.assertEqual(box.locator("a").get_attribute("href"), UGA)
        self.assertEqual(self.keys(), [])
        self.assert_fits_phone("#kimchi")

    def test_rise_rewinder_works_back_from_the_bake(self):
        self.page.locator("#rise summary").click()
        out = self.page.locator("#rise-out")
        expect(out).to_contain_text("your recipe")
        self.page.locator("#rise-eat").fill("2030-06-03T18:00")
        for key, value in (("bulk", "2"), ("cold", "24"), ("proof", "1.5"), ("bake", "30")):
            self.page.locator("#rise-" + key).fill(value)
        rows = out.locator("li")
        expect(rows).to_have_count(5)
        text = rows.all_inner_texts()
        for row, step, day, clock in zip(text, ("Mix", "fridge", "Shape", "Bake", "Eat"),
                                         ("Jun 2", "Jun 2", "Jun 3", "Jun 3", "Jun 3"),
                                         ("2:00", "4:00", "4:00", "5:30", "6:00")):
            self.assertIn(step, row)
            self.assertIn(day, row)
            self.assertIn(clock, row)
        self.page.locator("#rise-cold").fill("0")
        expect(rows).to_have_count(4)
        self.page.locator("#rise-eat").fill("2001-01-01T12:00")
        expect(out).to_contain_text("already passed")
        self.page.locator("#rise-bulk").fill("-1")
        expect(out).to_contain_text("your recipe")
        self.assertEqual(self.keys(), [])
        self.assert_fits_phone("#rise")


if __name__ == "__main__":
    unittest.main()
