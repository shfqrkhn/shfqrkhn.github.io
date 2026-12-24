"""C6: compressed bytes per route, and a first open that pulls another route's files fails. Needs a built site/. Synthetic fixtures only."""
import tempfile
import unittest
from pathlib import Path

from builder import route_report
from builder.browser_harness import ORIGIN, SITE, OfflineFiles


class Judge(unittest.TestCase):
    """The judge on a small synthetic site, so the rule is proved apart from the real pages."""

    def site(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(d, ignore_errors=True))
        for name in ("courses/one", "courses/two", "library", "scripts/rebuild"):
            (d / name).mkdir(parents=True)
        for page in ("index.html", "courses/index.html", "courses/one/index.html", "courses/two/index.html", "library/index.html"):
            (d / page).write_text("<!doctype html>" + "x" * 3000, "utf-8")
        (d / "icon.svg").write_text("<svg/>", "utf-8")
        (d / "courses/one/lesson.js").write_text("1", "utf-8")
        (d / "courses/two/lesson.js").write_text("2", "utf-8")
        (d / "library/search.js").write_text("s", "utf-8")
        (d / "scripts/rebuild/reset.js").write_text("r", "utf-8")
        return d

    def test_own_folder_and_shared_files_are_allowed(self):
        d = self.site()
        urls = ["/courses/one/", "/courses/one/lesson.js", "/icon.svg", "/scripts/rebuild/reset.js"]
        self.assertEqual([], route_report.foreign(d, "courses/one", urls))

    def test_another_course_is_flagged(self):
        d = self.site()
        got = route_report.foreign(d, "courses/one", ["/courses/one/", "/courses/two/lesson.js"])
        self.assertEqual(["/courses/two/lesson.js"], got)

    def test_a_directory_is_flagged_too(self):
        d = self.site()
        self.assertEqual(["/library/search.js"], route_report.foreign(d, "courses/one", ["/library/search.js"]))

    def test_the_shelf_may_not_pull_a_course(self):
        d = self.site()
        self.assertEqual(["/courses/one/lesson.js"], route_report.foreign(d, "courses", ["/courses/", "/courses/one/lesson.js"]))

    def test_report_lists_compressed_bytes_per_route(self):
        rows = route_report.report(self.site())
        by = dict(rows)
        self.assertEqual({"", "courses", "courses/one", "courses/two", "library"}, set(by))
        self.assertTrue(all(0 < n < 3000 for n in by.values()))


class FirstOpen(OfflineFiles):
    def test_no_course_pulls_another_course_on_first_open(self):
        routes = route_report.course_routes(SITE)
        self.assertGreaterEqual(len(routes), 16)
        for route in routes + ["courses", "library"]:
            p = self.tab(hub=True)
            seen = []
            p.on("request", lambda r: seen.append(r.url[len(ORIGIN):]) if r.url.startswith(ORIGIN) else None)
            p.goto(ORIGIN + "/" + route + "/")
            p.wait_for_timeout(300)
            if route == "courses":
                # The old shelf address moves on to the Library, so it is judged as the Library.
                seen = [u for u in seen if u != "/courses/"]
                route = "library"
            self.assertEqual([], route_report.foreign(SITE, route, seen), route)
            p.context.close()


if __name__ == "__main__":
    unittest.main()
