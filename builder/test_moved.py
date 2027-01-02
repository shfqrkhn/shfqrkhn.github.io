"""The forwarding map for retired pages: addresses, pins, offline copies and the remove gate. Synthetic data."""
import base64
import contextlib
import hashlib
import http.server
import io
import json
import re
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from playwright.sync_api import sync_playwright

OM = Path(__file__).resolve().parent
sys.path.insert(0, str(OM))
import archive  # noqa: E402
import modes  # noqa: E402
import moved  # noqa: E402

TABLE = {"guides/old": {"id": "old", "pin": "course-library", "aliases": ["guides/older"], "to": "library/guides/a",
                        "hash": {"two": "library/guides/b", "three": "library/guides/b#other"}},
         "games/gone": {"id": "gone", "pin": "dice", "aliases": [], "to": "apps/dice", "hash": {}, "fragment": "puzzles"}}
TARGETS = {"library/guides/a", "library/guides/b", "apps/dice"}
http.server.ThreadingHTTPServer.request_queue_size = 128  # why: test_offline_packs.Server
# a retired mode's address -> the page that hosted it
RETIRED_MODES = {
    "library/game-guides": "library",
    "apps/flexxfiles-workout-log/stepsleuth": "apps/flexxfiles-workout-log",
    "tools/trimtuck-tools/transcripttidy": "tools/trimtuck-tools",
    "library/fizzferret": "library",
    "library/bonjourbureaucrat": "library",
    "library/genregenie": "library",
    "library/mindmoose": "library",
    "library/body-atlas": "library",
}


class Map(unittest.TestCase):
    def test_good_table_has_no_problems(self):
        self.assertEqual(moved.problems(TABLE, set(), TARGETS), [])

    def test_missing_target_and_loop_are_problems(self):
        self.assertTrue(any("library/guides/b" in p for p in moved.problems(TABLE, set(), TARGETS - {"library/guides/b"})))
        loop = {"guides/old": {"id": "old", "aliases": [], "to": "guides/old", "hash": {}}}
        self.assertTrue(moved.problems(loop, set(), {"guides/old"}))

    def test_a_named_fragment_must_exist_on_its_page(self):
        table = {"guides/old": {"id": "old", "aliases": [], "to": "library/guides/a", "hash": {"x": "library/guides/a#here"}}}
        self.assertEqual([], moved.problems(table, set(), {"library/guides/a"}, {"library/guides/a": {"here"}}))
        self.assertTrue(any("#here" in p for p in moved.problems(table, set(), {"library/guides/a"}, {"library/guides/a": set()})))

    def test_nothing_forwards_while_the_page_is_live(self):
        live = {"guides/old"}
        self.assertNotIn("guides/old", moved.forwards(TABLE, live))
        self.assertNotIn("old", moved.forwards(TABLE, live))
        self.assertNotIn("guides/older", moved.forwards(TABLE, live))
        self.assertEqual(moved.retired(TABLE, live), ["gone"])
        self.assertEqual(moved.pins(TABLE, live), {"gone": "dice"})

    def test_a_retired_mode_has_the_offline_copy_named_after_its_address_deleted(self):
        table = {"apps/host/mo-de": {"id": "m", "to": "apps/host"}, "library/mo-de2": {"id": "n", "to": "library"}}
        found = moved.retired(table, set())
        for slug in ("apps_host_mo_de", "library_mo_de2"):  # the names build.py gives a mode's cache
            self.assertIn(slug, found)

    def test_every_shipped_entry_names_the_page_it_retires(self):
        self.assertEqual([k for k, e in moved.load().items() if not e.get("title")], [])

    def test_retired_rows_only_for_pages_no_longer_live(self):
        table = {"guides/old": dict(TABLE["guides/old"], title="Old")}
        self.assertEqual(moved.retired_rows(table, set()), [{"id": "old", "title": "Old"}])
        self.assertEqual(moved.retired_rows(table, {"guides/old"}), [])

    def test_the_shipped_map_loads(self):
        self.assertIsInstance(moved.load(), dict)


class RetiredModes(unittest.TestCase):
    def test_a_retired_mode_forwards_to_its_host_and_keeps_its_row(self):
        live = {"%s/%s" % (p["kind"], p["slug"]) for p in json.loads((OM / "registry.json").read_text("utf-8"))["pages"]}
        table = moved.load()
        forwards = moved.forwards(table, live)
        rows = {r["id"] for r in moved.retired_rows(table, live)}
        for address, host in RETIRED_MODES.items():
            with self.subTest(address):
                self.assertNotIn(address, modes.load())
                self.assertEqual(forwards.get(address, {}).get("to"), host)
                owner = [e["id"] for k, e in table.items() if address == k or address in e.get("aliases", [])]
                self.assertEqual(len(owner), 1)
                self.assertIn(owner[0], rows)


    def test_no_built_page_links_to_it(self):
        site = OM.parent / "site"
        pages = [p for p in site.rglob("*.html") if p.name != "404.html"]
        self.assertTrue(pages)
        for address in RETIRED_MODES:
            name = address.rsplit("/", 1)[1]
            link = re.compile(r"""href=\\?["'][^"'#?]*(?<![\w-])%s/(?=["'#?\\])""" % re.escape(name))
            with self.subTest(address):
                self.assertFalse((site / address / "index.html").exists())
                self.assertEqual([str(p.relative_to(site)) for p in pages if link.search(p.read_text("utf-8"))], [])


class Server:
    def __init__(self, test, files, missing="<!doctype html>lost"):
        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                path = self.path.split("?")[0]
                body = files.get(path)
                self.send_response(200 if body is not None else 404)
                kind = "text/javascript" if path.endswith(".js") else "text/html; charset=utf-8"
                self.send_header("Content-Type", kind)
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write((missing if body is None else body).encode())

            def log_message(self, *args):
                pass

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        test.addCleanup(server.server_close)
        test.addCleanup(server.shutdown)
        self.base = "http://127.0.0.1:%d" % server.server_address[1]


class Browser(unittest.TestCase):
    def setUp(self):
        pw = sync_playwright().start()
        self.addCleanup(pw.stop)
        browser = pw.chromium.launch()
        self.addCleanup(browser.close)
        self.page = browser.new_page()

    def land(self, base, address):
        self.page.goto("about:blank")
        self.page.goto(base + address, wait_until="load")
        self.page.wait_for_load_state("load")
        return self.page.url[len(base):]

    def test_old_addresses_land_on_the_new_home(self):
        script = moved.nf_script(moved.forwards(TABLE, set()))
        lost = "<!doctype html><title>Lost</title><script>%s</script>" % script
        home = "<!doctype html><title>Home</title>"
        base = Server(self, {"/%s/" % t: home for t in TARGETS}, lost).base
        for h in ("#r-two", "#c-two", "#qz-two", "#steps-two", "#chapter/two", "#read/two", "#lesson/two", "#quiz/two", "#two",
                  "#lv-two", "#gl-two", "#a-two", "#level/two", "#glossary/two", "#activity/two", "#section/two",
                  "#part/two", "#guide/two", "#chart/two", "#myth/two", "#faq/two", "#plan/two"):
            self.assertEqual(self.land(base, "/guides/old/" + h), "/library/guides/b/#two", h)
        self.assertEqual(self.land(base, "/guides/old/#r-three"), "/library/guides/b/#other")
        self.assertEqual(self.land(base, "/guides/old/?q=1#one"), "/library/guides/a/?q=1#one")
        self.assertEqual(self.land(base, "/guides/older/"), "/library/guides/a/")
        self.assertEqual(self.land(base, "/old/"), "/library/guides/a/")
        self.assertEqual(self.land(base, "/older/"), "/library/guides/a/")
        self.assertEqual(self.land(base, "/guides/old/#__proto__"), "/library/guides/a/#__proto__")
        self.assertEqual(self.land(base, "/nothing/here/"), "/nothing/here/")
        self.assertEqual(self.land(base, "/games/gone/"), "/apps/dice/#puzzles")
        self.assertEqual(self.land(base, "/games/gone/#puzzle/7"), "/apps/dice/#puzzle/7")

    def test_a_retired_mode_three_parts_deep_lands_on_its_host(self):
        table = {"apps/host/mode": {"id": "mode", "aliases": [], "to": "apps/host", "hash": {}}}
        lost = "<!doctype html><title>Lost</title><script>%s</script>" % moved.nf_script(moved.forwards(table, set()))
        base = Server(self, {"/apps/host/": "<!doctype html>host"}, lost).base
        self.assertEqual(self.land(base, "/apps/host/mode/"), "/apps/host/")
        self.assertEqual(self.land(base, "/apps/host/mode/?q=1#part"), "/apps/host/?q=1#part")
        self.assertEqual(self.land(base, "/apps/host/other/"), "/apps/host/other/")

    def test_identical_retired_destinations_are_stored_once(self):
        destination = {"to": "library/guides/a", "hash": {"part": "library/guides/a#part"}}
        table = {"guides/first": destination, "guides/second": dict(destination)}
        script = moved.nf_script(table)
        self.assertEqual(script.count('"to":"library/guides/a"'), 1)
        lost = "<!doctype html><title>Lost</title><script>%s</script>" % script
        base = Server(self, {"/library/guides/a/": "<!doctype html>home"}, lost).base
        self.assertEqual(self.land(base, "/guides/first/#part"), "/library/guides/a/#part")
        self.assertEqual(self.land(base, "/guides/second/#part"), "/library/guides/a/#part")

    def test_pins_and_recents_move_to_the_new_tile(self):
        state = {"schemaVersion": 1, "pins": ["old", "course-library", "kept"],
                 "recent": [{"id": "old", "at": "2026-02-02"}, {"id": "course-library", "at": "2026-01-01"}]}
        base = Server(self, {"/": "<!doctype html>x"}).base
        self.page.goto(base + "/")
        self.page.evaluate("s=>localStorage.setItem('hub.yours.v1',s)", json.dumps(state))
        self.page.evaluate(moved.pin_script(moved.pins(TABLE, set())))
        got = json.loads(self.page.evaluate("()=>localStorage.getItem('hub.yours.v1')"))
        self.assertEqual(got["pins"], ["course-library", "kept"])
        self.assertEqual(got["recent"], [{"id": "course-library", "at": "2026-02-02"}])

    def test_broken_saved_pins_are_left_alone(self):
        base = Server(self, {"/": "<!doctype html>x"}).base
        self.page.goto(base + "/")
        self.page.evaluate("()=>localStorage.setItem('hub.yours.v1','{oops')")
        self.page.evaluate(moved.pin_script(moved.pins(TABLE, set())))
        self.assertEqual(self.page.evaluate("()=>localStorage.getItem('hub.yours.v1')"), "{oops")

    def test_retired_offline_copy_is_deleted(self):
        template = (OM / "sw.template.js").read_text(encoding="utf-8")
        home = "<!doctype html><title>Home</title>home"
        digests = {"./": "sha256-" + base64.b64encode(hashlib.sha256(home.encode()).digest()).decode()}
        worker = (template.replace("@@VERSION@@", "1").replace("@@SHELL@@", json.dumps(["./"]))
                  .replace("@@SHELL_DIGESTS@@", json.dumps(digests)).replace("@@PAGES@@", "{}")
                  .replace("/*@@RETIRED@@*/", '"old-two-words"'))
        base = Server(self, {"/": home, "/sw.js": worker}).base
        self.page.goto(base + "/")
        live = ["app-old-two-words-viewer-v1-cccc", "app-tickletodo-tasks-v1-bbbb"]
        self.page.evaluate("names=>Promise.all(names.map(n=>caches.open(n)))", live + ["app-old-two-words-v1-aaaa"])
        self.page.evaluate("()=>Promise.race([navigator.serviceWorker.register('./sw.js').then(()=>navigator.serviceWorker.ready),"
                           "new Promise((_,fail)=>setTimeout(()=>fail(new Error('service worker not ready')),60000))])")
        deadline = time.monotonic() + 15  # wait_for_function does not await a promise
        while not self.page.evaluate("()=>caches.keys().then(k=>!k.includes('app-old-two-words-v1-aaaa'))"):
            assert time.monotonic() < deadline, 'the retired cache was never deleted'
            self.page.wait_for_timeout(50)
        kept = self.page.evaluate("()=>caches.keys()")
        for name in live:
            self.assertIn(name, kept)


class Stub(unittest.TestCase):
    """A retired address that other tools read without JavaScript answers with a real page and a visible link."""
    setUp = Browser.setUp
    TABLE = {"guides/old": dict(TABLE["guides/old"], stub=True), "games/gone": TABLE["games/gone"]}

    def test_only_marked_retired_pages_get_a_stub(self):
        self.assertEqual(moved.stubs(self.TABLE, set()), {"guides/old": "library/guides/a"})
        self.assertEqual(moved.stubs(self.TABLE, {"guides/old"}), {})

    def test_stub_shows_a_link_without_javascript_and_keeps_the_hash_with_it(self):
        script = moved.nf_script(moved.forwards(self.TABLE, set()))
        sha = "sha256-" + base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
        base = Server(self, {"/guides/old/": moved.stub_page("library/guides/a", script, sha),
                             "/library/guides/a/": "<!doctype html>a", "/library/guides/b/": "<!doctype html>b"}).base
        fetched = self.page.request.get(base + "/guides/old/")  # what a reader without JavaScript gets
        self.assertEqual(fetched.status, 200)
        self.assertIn('<meta name="description" content="This page has moved to its new address shown below.">', fetched.text())
        self.assertIn('<a href="/library/guides/a/">', fetched.text())
        self.assertIn('<noscript><meta http-equiv="refresh" content="0; url=/library/guides/a/">', fetched.text())
        self.page.goto(base + "/guides/old/#two")
        self.page.wait_for_url(base + "/library/guides/b/#two")


class RemoveGate(unittest.TestCase):
    def remove(self, table):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        folder = Path(temp.name)
        page = {"id": "old", "slug": "old", "kind": "guides", "title": "Old", "form": "remote"}
        reg = {"pages": [page]}
        (folder / "registry.json").write_text(json.dumps(reg), "utf-8")
        (folder / "moved.json").write_text(json.dumps(table), "utf-8")
        out = io.StringIO()
        with mock.patch.object(archive, "REG", str(folder / "registry.json")), mock.patch.object(archive, "SUP", str(folder / "history")), \
                mock.patch.object(moved, "MOVED", str(folder / "moved.json")), mock.patch.object(sys, "argv", ["archive.py", "--yes"]), \
                contextlib.redirect_stdout(out):
            code = archive.remove(reg, [dict(src="registry", data=page, id="old", slug="old", title="Old", kind="guides")], ["old"], False)
        left = json.loads((folder / "registry.json").read_text("utf-8"))["pages"]
        return code, out.getvalue(), left

    def test_refuses_a_page_without_a_forward(self):
        code, text, left = self.remove({})
        self.assertEqual(code, 1)
        self.assertIn("no forward", text)
        self.assertEqual(len(left), 1)

    def test_removes_a_page_with_a_forward(self):
        code, _, left = self.remove({"guides/old": TABLE["guides/old"]})
        self.assertEqual(code, 0)
        self.assertEqual(left, [])


class Wiring(unittest.TestCase):
    """The built site carries the three generated pieces."""

    def test_built_site_uses_the_map(self):
        site = OM.parent / "site"
        live = {"%s/%s" % (p["kind"], p["slug"]) for p in json.loads((OM / "registry.json").read_text("utf-8"))["pages"]}
        table = moved.load()
        self.assertIn(moved.pin_script(moved.pins(table, live)), (site / "index.html").read_text("utf-8"))
        self.assertIn('"tickletodo-tasks":"apps/tickletodo-tasks"', (site / "404.html").read_text("utf-8"))
        self.assertIn("h.call(t.hash", (site / "404.html").read_text("utf-8"))
        worker = (site / "sw.js").read_text("utf-8")
        self.assertIn("const RETIRED = [", worker)
        self.assertNotIn("/*@@RETIRED@@*/", worker)


if __name__ == "__main__":
    unittest.main()
