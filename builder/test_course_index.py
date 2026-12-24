"""The course index the Library reads: the same lesson and card ids as the course pages, and words but no answers."""
import gzip
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from playwright.sync_api import sync_playwright

from builder import course_index

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"

FIXTURE = """<template data-kd="base">%s</template>""" % json.dumps({
    "meta": {"id": "fixture-1", "prevId": [111, 108, 100], "prevCh": [[80], "C"]},
    "levels": [{"id": 1, "chapters": [
        {"id": "C1", "title": "Ledger", "goal": "goalword", "explain": "explainword", "rule": {"text": "ruleword", "fails": "failword"},
         "examples": [{"t": "exampleword"}], "check": [{"q": "why", "a": "ANSWER-NEVER-INDEXED"}]},
        {"id": "C1", "title": "Twice"},
        {"id": "no good", "title": "Unnamed", "check": [{"q": "a", "a": "b"}]}]}],
    "glossary": [{"term": "Net Present Value", "def": "Money now"}, {"term": "net present value", "def": "again"},
                 {"term": "Empty", "def": " "}]})


class Parse(unittest.TestCase):
    def test_ids_match_the_engine_rules(self):
        c = course_index.read_kd(FIXTURE)
        self.assertEqual(["C1", "C1-2", "x2"], [i for i, _ in c["lessons"]])
        self.assertEqual(["C1:0", "x2:0", "gl-net-present-value", "glr-net-present-value"], c["cards"])
        self.assertEqual(("fixture-1", "old", ["P", "C"]), (c["key"], c["prev"], c["prevCh"]))

    def test_words_without_answers(self):
        words = " ".join(course_index.read_kd(FIXTURE)["words"].values()).split()
        for w in ("ledger", "goalword", "explainword", "ruleword", "failword", "exampleword"):
            self.assertIn(w, words)
        self.assertNotIn("answer", words)


class Built(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.courses = json.loads((SITE / "library/index/courses.json").read_text("utf-8"))

    def test_sixteen_courses(self):
        kinds = [c["kind"] for c in self.courses]
        self.assertEqual((16, 15, 1), (len(kinds), kinds.count("kd"), kinds.count("pmq")))
        for c in self.courses:
            self.assertTrue((SITE / c["href"] / "index.html").is_file(), c["href"])
            if c["kind"] == "kd":
                self.assertTrue(c["key"] and len(c["lessons"]) >= 7, c["id"])
        self.assertIn("sbca-3fad", [c["prev"] for c in self.courses])

    def test_ids_equal_the_built_pages(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page()
            for c in (c for c in self.courses if c["kind"] == "kd"):
                html = (SITE / c["href"] / "index.html").read_text("utf-8")
                html = re.sub(r'<meta http-equiv="Content-Security-Policy"[^>]*>', "", html)
                hook = "window.__ids={l:CH.map(function(x){return x._id}),c:QS.concat(glQs()).map(function(x){return x.id})};render(false);\n})();"
                head, mark, tail = html.rpartition("render(false);\n})();")
                self.assertTrue(mark, c["id"])
                (tmp / "page.html").write_text(head + hook + tail, "utf-8")
                page.goto((tmp / "page.html").as_uri())
                ids = page.evaluate("window.__ids")
                self.assertEqual(ids["l"], [i for i, _ in c["lessons"]], c["id"])
                self.assertEqual(ids["c"], c["cards"], c["id"])
            browser.close()

    def test_lesson_index_is_small(self):
        raw = (SITE / "library/index/lessons.json").read_bytes()
        self.assertGreater(len(json.loads(raw)), 300)
        self.assertLess(len(gzip.compress(raw)), 300_000)


if __name__ == "__main__":
    unittest.main()
