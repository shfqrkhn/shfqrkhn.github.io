"""Library guide and quiz packs: data only, checked by the build (specs/pack-format.md)."""
import functools
import gzip
import html
import http.server
import json
import os
import tempfile
import threading
import unittest
from pathlib import Path

from builder import search_index
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import catalogue  # noqa: E402
import library_items  # noqa: E402

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

GUIDE = {
    "schemaVersion": 1,
    "sections": [{"id": "start", "title": "Start here", "text": "Read this first."}],
    "sources": [{"title": "Example source", "href": "https://example.com/guide"}],
}
QUIZ = {
    "schemaVersion": 1,
    "questions": [{
        "id": "sky",
        "type": "choice",
        "prompt": "What colour is a clear sky?",
        "options": [{"id": "blue", "text": "Blue"}, {"id": "green", "text": "Green"}],
        "answer": "blue",
        "explanation": "ANSWER-NEVER-INDEXED",
    }],
}


def make(root, kind="guide", item="demo-pack", data=None, **change):
    folder = Path(root) / kind / item
    folder.mkdir(parents=True, exist_ok=True)
    name = item + ".json"
    payload = GUIDE if data is None and kind == "guide" else QUIZ if data is None else data
    (folder / name).write_text(json.dumps(payload), encoding="utf-8")
    record = {"id": item, "kind": kind, "schemaVersion": 1, "revision": "1.0.0", "title": "Demo pack",
              "language": "en", "summary": "A demo pack.", "subjects": ["demo"], "relations": [],
              "renderer": "pack", "payload": {"file": name}, "attribution": "Written for a test.",
              "rights": {"basis": "MIT"}, "reviewed": "2026-12-24", "freshness": "No dated claim.",
              "assets": []}
    record.update(change)
    return record, folder


TABLE = {
    "schemaVersion": 1,
    "columns": [{"id": "name", "title": "Name", "type": "text", "filter": True, "list": True, "key": True},
                {"id": "link", "title": "Link", "type": "link", "filter": False},
                {"id": "seen", "title": "Seen", "type": "date", "filter": False},
                {"id": "n", "title": "Count", "type": "number", "filter": False}],
    "rows": [["One", "https://example.com/a", "2026-12-25", [1, None]], ["Two", None, None, 2]],
    "details": {"notes": {"One": ["A note."]}},
    "sources": [{"title": "Example source", "href": "https://example.com/t"}],
}


def make_table(root, item="demo-table", data=TABLE):
    record, folder = make(root, "table", item, data={}, payload={"file": item + ".json.gz"})
    (folder / (item + ".json.gz")).write_bytes(gzip.compress(json.dumps(data).encode(), mtime=0))
    return record, folder


class ScamSalami(unittest.TestCase):
    def test_the_guide_covers_checking_the_caller_and_what_to_do_after(self):
        folder = Path(__file__).resolve().parent.parent / "sources" / "library" / "guide" / "scam-safety"
        record = json.loads((folder / "record.json").read_text(encoding="utf-8"))
        data = json.loads((folder / record["payload"]["file"]).read_text(encoding="utf-8"))
        self.assertTrue(record["title"].startswith("ScamSalami"))
        ids = {section["id"] for section in data["sections"]}
        self.assertLessEqual({"code-word", "call-drill", "links", "lockout", "paid", "report"}, ids)
        self.assertTrue(all(source["href"].startswith("https://") for source in data["sources"]))


class Records(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name

    def test_a_good_guide_and_quiz_have_no_problems(self):
        found = [make(self.root, "guide", "demo-guide"), make(self.root, "quiz", "demo-quiz")]
        self.assertEqual(catalogue.problems(found), [])

    def test_refusals(self):
        page = sorted(catalogue.registry_ids())[0]
        big = dict(GUIDE, sections=[{"id": "start", "title": "Start", "text": "x" * 204801}])
        unknown = dict(GUIDE, script="alert(1)")
        bad_href = dict(GUIDE, sources=[{"title": "Bad", "href": "javascript:alert(1)"}])
        bad_answer = json.loads(json.dumps(QUIZ))
        bad_answer["questions"][0]["answer"] = "red"
        dup = dict(GUIDE, sections=[{"id": "start", "title": "A", "text": "a"},
                                    {"id": "start", "title": "B", "text": "b"}])
        cases = {
            "missing file": make(self.root, item="gone", payload={"file": "other.json"}),
            "too large": make(self.root, item="big", data=big),
            "unknown key": make(self.root, item="extra", data=unknown),
            "bad source": make(self.root, item="href", data=bad_href),
            "bad answer": make(self.root, "quiz", "answer", data=bad_answer),
            "duplicate id": make(self.root, item="dup", data=dup),
            "page id": make(self.root, item=page),
            "licence": make(self.root, item="gpl", rights={"basis": "GPL-3.0"}),
            "kind mismatch": make(self.root, item="note-pack", kind="note", renderer="pack",
                                  payload={"file": "note-pack.json"}),
        }
        for name, one in cases.items():
            with self.subTest(name):
                found = catalogue.problems([one])
                self.assertTrue(found, name)
                self.assertTrue(found[0].startswith(one[0]["id"] + ":") or found[0].startswith("duplicate"), found)

    def test_an_id_that_is_not_text_is_refused_without_crashing(self):
        for bad in (123, ["demo-pack"]):
            record, folder = make(self.root)
            record["id"] = bad
            self.assertTrue(any("id is not text" in line for line in catalogue.problems([(record, folder)])), bad)

    def test_table_rules(self):
        self.assertEqual([], catalogue.problems([make_table(self.root)]))

        def refused(item, data):
            found = catalogue.problems([make_table(self.root, item, data)])
            self.assertEqual(1, len(found), item)
            return found[0]

        def change(**new):
            return dict(TABLE, **new)

        self.assertIn("row 1", refused("short", change(rows=[["One"]])))
        for item, row in (("script", ["One", "javascript:alert(1)", None, 1]), ("date", ["One", None, "soon", 1]),
                          ("number", ["One", None, None, "1"]), ("nested", [{"a": 1}, None, None, 1])):
            self.assertIn("row 1", refused(item, change(rows=[row])))
        self.assertIn("link", refused("script-link", change(rows=[["One", "javascript:alert(1)", None, 1]])))
        self.assertIn("column", refused("code", change(columns=[dict(TABLE["columns"][0], run="x")])))
        self.assertIn("key", refused("extra", change(script="alert(1)")))
        number = {"id": "price", "title": "Price", "type": "number", "filter": False, "sum": True}
        quantity = {"id": "qty", "title": "Quantity", "type": "number", "filter": False}
        summed = change(columns=[number, quantity], rows=[[5, 2]])
        self.assertEqual([], catalogue.problems([make_table(self.root, "summed", summed)]))
        for item, columns in (("no-qty", [number, dict(quantity, id="count")]), ("two-sums", [number, dict(quantity, sum=True)]),
                              ("text-sum", [dict(number, type="text"), quantity]), ("sum-word", [dict(number, sum="yes"), quantity])):
            rows = [["5" if columns[0]["type"] == "text" else 5, 2]]
            self.assertIn("column", refused(item, change(columns=columns, rows=rows)))
        noise = change(rows=[["One", None, None, 1]], details={"blob": os.urandom(1200 * 1024).hex()})
        self.assertIn("1 MiB", refused("over", noise))
        unpacked = change(details={"blob": "x" * (17 * 1024 * 1024)})
        self.assertIn("unpacked", refused("bomb", unpacked))

    def test_live_records_stay_valid(self):
        self.assertEqual(catalogue.problems(catalogue.records()), [])


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class Pages(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name
        self.out = Path(tmp.name) / "site" / "library"

    def build(self, *found):
        return library_items.write(self.out, list(found), "", "H", "L", "/*look*/")

    def test_guide_page_and_plain_file(self):
        record, folder = make(self.root, "guide", "demo-guide")
        files = self.build((record, folder))
        self.assertEqual(sorted(files), ["guides/demo-guide/demo-guide.json", "guides/demo-guide/index.html"])
        page = (self.out / "guides/demo-guide/index.html").read_text(encoding="utf-8")
        self.assertIn("Start here", page)
        self.assertIn("Read this first.", page)
        self.assertIn("MIT", page)
        self.assertIn('href="https://example.com/guide"', page)

    def test_markup_stays_text(self):
        nasty = dict(GUIDE, sections=[{"id": "start", "title": "A <b> title", "text": "</pre><script>alert(1)</script>&"}])
        self.build(make(self.root, "guide", "demo-guide", data=nasty, title="A <b> pack"))
        page = (self.out / "guides/demo-guide/index.html").read_text(encoding="utf-8")
        self.assertNotIn("<script>alert(1)", page)
        self.assertNotIn("<b> title", page)
        self.assertIn(html.escape("</pre><script>alert(1)</script>&"), page)

    def test_quiz_answer_stays_in_a_closed_disclosure(self):
        self.build(make(self.root, "quiz", "demo-quiz"))
        page = (self.out / "quizzes/demo-quiz/index.html").read_text(encoding="utf-8")
        self.assertIn("What colour is a clear sky?", page)
        self.assertIn("<details>", page)
        self.assertIn("Show answer", page)
        self.assertRegex(page, r"<details>[\s\S]*ANSWER-NEVER-INDEXED[\s\S]*</details>")

    def test_listed_with_type_and_address(self):
        guide, _ = make(self.root, "guide", "demo-guide")
        quiz, _ = make(self.root, "quiz", "demo-quiz")
        rows = [row for row, _ in search_index.entries([], [guide, quiz])]
        self.assertEqual(rows[0][1:3], ["library/guides/demo-guide/", "guides"])
        self.assertEqual(rows[1][1:3], ["library/quizzes/demo-quiz/", "quizzes"])

    @unittest.skipIf(sync_playwright is None, "Playwright is not installed")
    def test_browser(self):
        self.build(make(self.root, "quiz", "demo-quiz"))
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0),
                                                 functools.partial(Quiet, directory=str(self.out.parent)))
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        with sync_playwright() as p:
            browser = p.chromium.launch()
            context = browser.new_context(viewport={"width": 320, "height": 640})
            page, errors = context.new_page(), []
            page.on("console", lambda m: m.type == "error" and "icon.svg" not in m.location.get("url", "") and errors.append(m.text))
            page.goto("http://127.0.0.1:%d/library/quizzes/demo-quiz/" % server.server_address[1])
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 320)
            self.assertFalse(page.locator("details").evaluate("d => d.open"))
            page.click("summary")
            self.assertTrue(page.locator("details").evaluate("d => d.open"))
            self.assertIn("ANSWER-NEVER-INDEXED", page.locator("details").inner_text())
            self.assertEqual(errors, [])
            browser.close()


class Search(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name

    def test_guide_words_include_section_text(self):
        record, folder = make(self.root, "guide", "demo-guide")
        words = search_index.record_words(record, folder)
        self.assertIn("Read this first.", words)
        self.assertIn("Start here", words)

    def test_quiz_words_omit_answers(self):
        record, folder = make(self.root, "quiz", "demo-quiz")
        words = search_index.record_words(record, folder)
        self.assertIn("What colour is a clear sky?", words)
        self.assertIn("Blue", words)
        self.assertNotIn("ANSWER-NEVER-INDEXED", words)

    def test_guides_shelf_lists_quizzes(self):
        self.assertIn("quizzes", dict((ident, types) for ident, _, types in
                                      ((s[0], s[1], s[2]) for s in search_index.SECTIONS))["guides"])


class Registered(unittest.TestCase):
    def test_selftest_and_deploy_run_the_pack_module(self):
        root = Path(__file__).resolve().parents[1]
        selftest = (root / "builder" / "selftest.py").read_text(encoding="utf-8")
        deploy = (root / ".github" / "workflows" / "deploy.yml").read_text(encoding="utf-8")
        self.assertIn('"packs"', selftest)
        self.assertIn("test_packs", deploy)


if __name__ == "__main__":
    unittest.main()
