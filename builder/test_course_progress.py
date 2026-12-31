"""Course reading progress (hub qqz item 91): the shared KD engine shows a passive
scroll-progress meter on every course page. Built site, Chromium."""
import unittest

from builder.browser_harness import ORIGIN, OfflineFiles


class CourseProgress(OfflineFiles):
    def open_course(self, slug):
        page = self.tab(hub=True)
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(ORIGIN + "/courses/%s/" % slug)
        self.wait(page, "()=>{const m=document.getElementById('readProgress'); return m && m.tagName==='METER'}")
        return page

    def test_reading_progress_meter_tracks_scroll(self):
        page = self.open_course("ratiorodeo-accounting-calculators")
        top = page.evaluate("()=>document.getElementById('readProgress').value")
        self.assertLess(top, 50)
        page.evaluate("()=>window.scrollTo(0, document.documentElement.scrollHeight)")
        self.wait(page, "()=>document.getElementById('readProgress').value>=99")
        self.assertGreaterEqual(page.evaluate("()=>document.getElementById('readProgress').value"), 99)

    def test_meter_present_on_other_courses(self):
        for slug in ("trialtrek-accounting-reader", "debtdial-capital", "mendmentor-equipment-decisions"):
            with self.subTest(slug=slug):
                page = self.open_course(slug)
                self.assertTrue(page.locator("#readProgress").is_visible())


if __name__ == "__main__":
    unittest.main()
