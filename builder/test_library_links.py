"""G0, G4, G7: the course shelf and the Library link to each other, TrialTrek opens from the shelf, CastCrumbs is
listed in the Library, and opening the Library or the shelf fetches no lesson file. Needs a built site/."""
import json
import unittest

from builder import route_report
from builder.browser_harness import ORIGIN, SITE, OfflineFiles

TRIALTREK = "trialtrek-accounting-reader"


class LibraryLinks(OfflineFiles):
    def open(self, route):
        p = self.tab(hub=True)
        seen = []
        p.on("request", lambda r: seen.append(r.url[len(ORIGIN):]) if r.url.startswith(ORIGIN) else None)
        p.goto(ORIGIN + "/" + route)
        p.wait_for_timeout(300)
        return p, seen

    def test_shelf_links_to_the_library_and_back(self):
        p, _ = self.open("courses/")
        self.assertEqual(1, p.locator('a[href="../library/"]').count())
        p.locator('a[href="../library/"]').click()
        p.wait_for_url(ORIGIN + "/library/")
        self.assertEqual(1, p.locator("#courses").count())  # the Library is the shelf now

    def test_trialtrek_opens_from_the_shelf_without_enrolment_and_back_returns(self):
        p, _ = self.open("courses/")
        p.locator('a.tile[href="./%s/"]' % TRIALTREK).click()
        p.wait_for_url(ORIGIN + "/courses/%s/" % TRIALTREK)
        p.go_back()
        p.wait_for_url(ORIGIN + "/courses/")

    def test_library_lists_every_course_and_castcrumbs(self):
        rows = json.loads((SITE / "library/index/titles.json").read_text("utf-8"))
        courses = [r for r in rows if r[2] == "courses" and not r[6]]
        self.assertEqual(16, len(courses))
        self.assertEqual(16, len({r[1] for r in courses}))
        self.assertIn(["CastCrumbs Atlas", "references/castcrumbs-atlas/"], [r[:2] for r in rows])

    def test_opening_the_library_or_the_shelf_fetches_no_lesson_file(self):
        for route in ("library/", "courses/"):
            _, seen = self.open(route)
            lessons = [u for u in seen if u.startswith("/courses/") and u != "/courses/"]
            self.assertEqual([], lessons, route)
            self.assertEqual([], route_report.foreign(SITE, route.strip("/"), seen), route)


if __name__ == "__main__":
    unittest.main()
