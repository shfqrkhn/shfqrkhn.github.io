"""Practice on Library quiz packs: FSRS-5 ids, local review log, Library due links (specs/practice.md)."""
import functools
import http.server
import json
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
GUIDE = {
    "schemaVersion": 1,
    "sections": [{"id": "start", "title": "Start here", "text": "Read this first."}],
}


def make(root, kind="quiz", item="demo-quiz", data=None, **change):
    folder = Path(root) / kind / item
    folder.mkdir(parents=True, exist_ok=True)
    name = item + ".json"
    payload = QUIZ if data is None and kind == "quiz" else GUIDE if data is None else data
    (folder / name).write_text(json.dumps(payload), encoding="utf-8")
    record = {"id": item, "kind": kind, "schemaVersion": 1, "revision": "1.0.0", "title": "Demo pack",
              "language": "en", "summary": "A demo pack.", "subjects": ["demo"], "relations": [],
              "renderer": "pack", "payload": {"file": name}, "attribution": "Written for a test.",
              "rights": {"basis": "MIT"}, "reviewed": "2026-12-24", "freshness": "No dated claim.",
              "assets": []}
    record.update(change)
    return record, folder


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

    def test_guide_page_has_no_practice(self):
        self.build(make(self.root, "guide", "demo-guide"))
        page = (self.out / "guides/demo-guide/index.html").read_text(encoding="utf-8")
        self.assertNotIn("packPractice", page)
        self.assertNotIn("Save progress", page)

    def test_quiz_page_keeps_the_closed_answer_and_adds_practice(self):
        self.build(make(self.root, "quiz", "demo-quiz"))
        page = (self.out / "quizzes/demo-quiz/index.html").read_text(encoding="utf-8")
        self.assertIn("<details>", page)
        self.assertIn("Show answer", page)
        self.assertIn('id="packPractice"', page)
        self.assertIn("Save progress", page)
        self.assertIn("Check", page)
        self.assertIn('id="practice"', page)  # the Library due link ends in #practice
        self.assertRegex(page, r"<details>[\s\S]*ANSWER-NEVER-INDEXED[\s\S]*</details>")

    def test_quiz_words_still_omit_answers(self):
        record, folder = make(self.root, "quiz", "demo-quiz")
        words = search_index.record_words(record, folder)
        self.assertNotIn("ANSWER-NEVER-INDEXED", words)

    @unittest.skipIf(sync_playwright is None, "Playwright is not installed")
    def test_answering_saves_an_fsrs_event_only_when_asked(self):
        self.build(make(self.root, "quiz", "demo-quiz"))
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0),
                                                 functools.partial(Quiet, directory=str(self.out.parent)))
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 320, "height": 640})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto("http://127.0.0.1:%d/library/quizzes/demo-quiz/" % server.server_address[1])
            page.set_default_timeout(6500)
            page.check('input[name="sky"][value="blue"]')
            page.click("#check-sky")
            self.assertIn("Right", page.inner_text("#result-sky"))
            self.assertIsNone(page.evaluate("() => localStorage.getItem('packquiz.demo-quiz.reviewlog')"))
            page.check("#save-progress")
            page.click('button[data-rate="3"]')
            log = json.loads(page.evaluate("() => localStorage.getItem('packquiz.demo-quiz.reviewlog')"))
            self.assertEqual(1, log["v"])
            self.assertEqual(1, len(log["events"]))
            event = log["events"][0]
            self.assertRegex(event["q"], r"^[1-8]:[0-9a-f]{8}$")
            self.assertEqual(event["d"], int(event["q"][0]))
            self.assertEqual(1, event["ok"])
            self.assertEqual(3, event["r"])
            self.assertTrue(page.evaluate("e => window.OmnevumFSRS.validLogEvent(e)", event))
            self.assertTrue(page.is_disabled('button[data-rate="3"]'), "one rating for each check")
            self.assertIn("Saved", page.inner_text("#result-sky"))
            page.click("#check-sky")
            self.assertFalse(page.is_disabled('button[data-rate="3"]'))
            page.uncheck("#save-progress")
            page.click('button[data-rate="3"]')
            self.assertIn("Not saved", page.inner_text("#result-sky"))
            page.check("#save-progress")
            page.reload()
            self.assertIn("due", page.inner_text("#practice-status").lower())
            self.assertEqual(errors, [])
            browser.close()


class Index(unittest.TestCase):
    def test_selftest_and_deploy_run_the_practice_module(self):
        root = Path(__file__).resolve().parents[1]
        selftest = (root / "builder" / "selftest.py").read_text(encoding="utf-8")
        deploy = (root / ".github" / "workflows" / "deploy.yml").read_text(encoding="utf-8")
        self.assertIn('"practice"', selftest)
        self.assertIn("test_practice", deploy)


if __name__ == "__main__":
    unittest.main()
