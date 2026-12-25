"""Text items in the Library: notes and prompts, userscripts, bookmarklets (specs/my-library.md)."""
import functools
import html
import http.server
import tempfile
import threading
import unittest
import urllib.parse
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

BODY = {"note": "# A prompt\n", "userscript": "// ==UserScript==\n// @name Demo\n// ==/UserScript==\n",
        "bookmarklet": "javascript:alert(1)\n"}


def make(root, kind="note", item="demo-item", body=None, **change):
    folder = Path(root) / kind / item
    folder.mkdir(parents=True, exist_ok=True)
    name = item + {"note": ".md", "userscript": ".user.js", "bookmarklet": ".js"}[kind]
    (folder / name).write_bytes((BODY[kind] if body is None else body).encode("utf-8"))
    record = {"id": item, "kind": kind, "schemaVersion": 1, "revision": "1.0.0", "title": "Demo item",
              "language": "en", "summary": "A demo.", "subjects": ["prompt"], "relations": [], "renderer": "text",
              "payload": {"file": name}, "attribution": "Written for a test.", "rights": {"basis": "MIT"},
              "reviewed": "2026-12-23", "freshness": "No dated claim.", "assets": []}
    record.update(change)
    return record, folder


class Records(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name

    def test_a_good_item_of_each_kind_has_no_problems(self):
        found = [make(self.root, kind, "demo-" + kind) for kind in BODY]
        self.assertEqual(catalogue.problems(found), [])

    def test_refusals(self):
        page = sorted(catalogue.registry_ids())[0]
        cases = {
            "licence": make(self.root, rights={"basis": "GPL-3.0"}),
            "missing file": make(self.root, item="gone", payload={"file": "other.md"}),
            "too large": make(self.root, item="big", body="x" * 102401),
            "no metadata": make(self.root, "userscript", "bare", body="alert(1)\n"),
            "empty": make(self.root, "bookmarklet", "empty", body="javascript:  \n"),
            "page id": make(self.root, item=page),
        }
        for name, one in cases.items():
            with self.subTest(name):
                found = catalogue.problems([one])
                self.assertEqual(len(found), 1, found)
                self.assertTrue(found[0].startswith(one[0]["id"] + ":"), found)

    def test_related_item_links_are_checked_like_any_record(self):
        for name, value in {"not a list": {"verb": "uses"}, "not an object": ["uses"],
                            "unknown item": [{"verb": "uses", "id": "no-such-item"}]}.items():
            with self.subTest(name):
                found = catalogue.problems([make(self.root, relations=value)])
                self.assertEqual(len(found), 1, found)
                self.assertIn("relation", found[0])

    def test_share_alike_rule_lists_can_be_published(self):
        for i, basis in enumerate(("CC-BY-SA-3.0", "CC-BY-SA-4.0", "OGL-Canada-2.0")):
            with self.subTest(basis):
                self.assertEqual(catalogue.problems([make(self.root, item="open-%d" % i, rights={"basis": basis})]), [])

    def test_attachments_are_checked_like_any_record(self):
        good, folder = make(self.root, item="kept", assets=["LICENSE.txt"])
        (folder / "LICENSE.txt").write_bytes(b"MIT License\n")
        self.assertEqual(catalogue.problems([(good, folder)]), [])
        (Path(self.root) / "outside.txt").write_bytes(b"x")
        for name in ("absent.txt", "../../outside.txt"):
            with self.subTest(name):
                found = catalogue.problems([make(self.root, item="bad", assets=[name])])
                self.assertEqual(found, ["bad: unsafe or absent attachment " + name])

    def test_listed_with_type_and_address(self):
        record, _ = make(self.root)
        row = search_index.entries([], [record])[0][0]
        self.assertEqual(row[1:3], ["library/notes/demo-item/", "notes"])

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

    def test_page_and_plain_file(self):
        record, folder = make(self.root, body="caf\u00e9\r\nline two\r\n")
        files = self.build((record, folder))
        self.assertEqual(sorted(files), ["notes/demo-item/demo-item.md", "notes/demo-item/index.html"])
        self.assertEqual((self.out / "notes/demo-item/demo-item.md").read_bytes(), (folder / "demo-item.md").read_bytes())
        self.assertIn("MIT", (self.out / "notes/demo-item/index.html").read_text(encoding="utf-8"))

    def test_markup_stays_text(self):
        nasty = "</pre><script>alert(1)</script>&"
        self.build(make(self.root, body=nasty, title="A <b> title"))
        page = (self.out / "notes/demo-item/index.html").read_text(encoding="utf-8")
        self.assertNotIn("<script>alert(1)", page)
        self.assertNotIn("<b> title", page)
        self.assertIn(html.escape(nasty), page)

    def test_links(self):
        code = "alert('#50% \"x\"')\n;void 0"
        self.build(make(self.root, "userscript", "demo-u"), make(self.root, "bookmarklet", "demo-b", body="javascript:" + code))
        script = (self.out / "userscripts/demo-u/index.html").read_text(encoding="utf-8")
        self.assertRegex(script, r'href="demo-u\.user\.js"[^>]*>Install<')
        mark = (self.out / "bookmarklets/demo-b/index.html").read_text(encoding="utf-8")
        # wrapped, so a last expression with a value can never replace the page the user is on
        wrapped = "(function(){\n" + code + "\n})();void 0"
        self.assertIn('href="javascript:%s"' % urllib.parse.quote(wrapped, safe=""), mark)

    def test_licence_text_travels_with_the_item(self):
        record, folder = make(self.root, assets=["LICENSE.txt"])
        (folder / "LICENSE.txt").write_bytes(b"MIT License\n")
        files = self.build((record, folder))
        self.assertIn("notes/demo-item/LICENSE.txt", files)
        self.assertEqual((self.out / "notes/demo-item/LICENSE.txt").read_bytes(), b"MIT License\n")
        self.assertIn('href="LICENSE.txt"', (self.out / "notes/demo-item/index.html").read_text(encoding="utf-8"))

    @unittest.skipIf(sync_playwright is None, "Playwright is not installed")
    def test_browser(self):
        body = "x" * 2000 + "\nsecond line & <tag>\n"
        self.build(make(self.root, body=body))
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0),
                                                 functools.partial(Quiet, directory=str(self.out.parent)))
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        with sync_playwright() as p:
            browser = p.chromium.launch()
            context = browser.new_context(viewport={"width": 320, "height": 640})
            context.grant_permissions(["clipboard-read", "clipboard-write"])
            page, errors = context.new_page(), []
            page.on("console", lambda m: m.type == "error" and "icon.svg" not in m.location.get("url", "") and errors.append(m.text))
            page.goto("http://127.0.0.1:%d/library/notes/demo-item/" % server.server_address[1])
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 320)
            page.click("#copy")
            page.wait_for_function("() => document.getElementById('copied').textContent !== ''")
            self.assertEqual(page.evaluate("navigator.clipboard.readText()").replace("\r\n", "\n"), body)
            self.assertEqual(errors, [])
            browser.close()


if __name__ == "__main__":
    unittest.main()
