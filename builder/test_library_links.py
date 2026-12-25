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

    def test_old_shelf_addresses_land_in_the_library_without_a_bounce(self):
        for old, new in (("courses/", "library/#courses"), ("courses/#shelf-data-systems", "library/#shelf-data-systems"),
                         ("courses/#nonsense", "library/#courses")):
            with self.subTest(old):
                p = self.tab(hub=True)
                p.goto(ORIGIN + "/" + old)
                p.wait_for_url(ORIGIN + "/" + new)
                self.assertEqual(1, p.locator(new[new.index("#"):]).count())
                p.go_back()
                self.assertEqual(ORIGIN + "/", p.url)

    def test_the_old_shelf_address_links_to_the_library_without_scripts(self):
        text = (SITE / "courses/index.html").read_text("utf-8")
        self.assertIn('<a href="../library/#courses">', text)

    def test_every_old_course_address_opens_and_a_lesson_link_opens_its_lesson(self):
        courses = json.loads((SITE / "library/index/courses.json").read_text("utf-8"))
        self.assertEqual(16, len(courses))
        for c in courses:
            with self.subTest(c["id"]):
                p = self.tab(hub=True)
                self.assertTrue(p.goto(ORIGIN + "/" + c["href"]).ok)
                if c["lessons"]:
                    lesson, title = c["lessons"][-1]
                    p.goto(ORIGIN + "/" + c["href"] + "#c-" + lesson)
                    self.wait(p, "location.hash === %s && !!document.body && document.body.innerText.includes(%s)"
                              % (json.dumps("#c-" + lesson), json.dumps(title)))
                p.context.close()

    def test_trialtrek_opens_from_the_shelf_without_enrolment_and_back_returns(self):
        p, _ = self.open("library/")
        p.locator('#courses a[href="../courses/%s/"]' % TRIALTREK).click()
        p.wait_for_url(ORIGIN + "/courses/%s/" % TRIALTREK)
        p.go_back()
        p.wait_for_url(ORIGIN + "/library/")

    def test_library_lists_every_course_and_castcrumbs(self):
        rows = json.loads((SITE / "library/index/titles.json").read_text("utf-8"))
        courses = [r for r in rows if r[2] == "courses" and not r[6]]
        self.assertEqual(16, len(courses))
        self.assertEqual(16, len({r[1] for r in courses}))
        self.assertIn(["CastCrumbs Atlas", "apps/mellowmuffle-radio/castcrumbs/"], [r[:2] for r in rows])

    def test_opening_the_library_or_the_shelf_fetches_no_lesson_file(self):
        for route in ("library/", "courses/"):
            _, seen = self.open(route)
            lessons = [u for u in seen if u.startswith("/courses/") and u != "/courses/"]
            self.assertEqual([], lessons, route)
            # The old shelf address moves on to the Library, so both are judged as the Library.
            self.assertEqual([], route_report.foreign(SITE, "library", [u for u in seen if u != "/courses/"]), route)


if __name__ == "__main__":
    unittest.main()
