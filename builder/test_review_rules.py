"""One copy of the review rules, shared by the courses, ProjectPopQuiz and the Library."""
import unittest
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
ENG = ROOT / "sources" / "engine"
KD = (ENG / "ENGN-KD-App-1.6.0.js")
PMQ = ROOT / "sources" / "apps" / "APPS-WORK-ProjectPopQuiz-v1.9.0.html"


class ReviewRules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()
        cls.page = cls.browser.new_page()
        for name in ("ENGN-KD-Due.js", "ENGN-FSRS-5.js"):
            cls.page.add_script_tag(content=(ENG / name).read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()

    def due(self, rating, card):
        return self.page.evaluate("a => OmnevumKdDue.dueDay(a[0], a[1], '2027-01-10')", [rating, card])

    def test_due_day(self):
        self.assertEqual(self.due("review", {"b": 5, "d": "2027-06-01"}), "2027-01-10")
        self.assertEqual(self.due("got", None), "2027-01-10")
        self.assertEqual(self.due("got", {"b": 2, "d": "2027-01-12"}), "2027-01-12")
        self.assertEqual(self.due("got", {"b": 2, "d": "2027-01-01"}), "2027-01-10")
        self.assertEqual(self.due("got", {"b": 2, "d": "2029-01-01"}), "2027-01-10", "a date too far ahead is due now")

    def test_legacy_card(self):
        self.assertEqual(self.page.evaluate("OmnevumKdDue.legacyCard('2027-01-01')"), {"b": 2, "d": "2027-01-04"})

    def test_log_event(self):
        ok = lambda e: self.page.evaluate("e => OmnevumFSRS.validLogEvent(e)", e)
        self.assertTrue(ok({"q": "1:0a1b2c3d", "d": 1, "t": 1, "ok": 1, "r": 3}))
        self.assertFalse(ok({"q": "x"}))
        self.assertFalse(ok({"q": "1:0a1b2c3d", "d": 2, "t": 1, "ok": 1}), "domain must match the id")
        self.assertFalse(ok({"q": "1:0a1b2c3d", "d": 1, "t": 1}), "an event needs an answer or a rating")

    def test_no_second_copy(self):
        self.assertNotIn("[1,3,7,21,60][o.b-1]", KD.read_text(encoding="utf-8"))
        self.assertNotIn("[1-8]:[0-9a-f]{8}", PMQ.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
