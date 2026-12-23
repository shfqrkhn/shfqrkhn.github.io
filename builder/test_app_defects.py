"""Task 12: app and content defects. One class per row, each asserted before its fix."""
import copy
import functools
import http.server
import threading
import unittest
from pathlib import Path

from builder import catalogue

SITE = Path(__file__).resolve().parents[1] / "site"


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class Browser(unittest.TestCase):
    """The built site on a local server and one Chromium page. Needs `python builder/build.py` first."""

    def setUp(self):
        from playwright.sync_api import sync_playwright

        self.requests = []
        outer = self

        class Handler(Quiet):
            def do_GET(self):
                outer.requests.append(self.path)
                super().do_GET()

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=str(SITE)))
        server.daemon_threads = True
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        self.base = "http://127.0.0.1:%d/" % server.server_address[1]
        play = sync_playwright().start()
        self.addCleanup(play.stop)
        browser = play.chromium.launch()
        self.addCleanup(browser.close)
        self.context = browser.new_context(viewport={"width": 390, "height": 800}, service_workers="block")
        self.page = self.context.new_page()
        self.errors = []
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))

    def open(self, path):
        self.page.goto(self.base + path)
        self.page.wait_for_load_state("load")
        return self.page


# ROW flexx
class FlexxFilesRest(Browser):
    PATH = "apps/flexxfiles-workout-log/"

    def test_rest_timer_survives_reload(self):
        page = self.open(self.PATH)
        page.wait_for_function("() => document.body.classList.contains('ready')")
        page.evaluate("startTimer(120, 'Rest')")
        page.wait_for_timeout(1600)
        page.reload()
        page.wait_for_function("() => document.body.classList.contains('ready')")
        page.wait_for_selector("#timer.show .timer-time")
        clock = page.inner_text("#timer .timer-time")
        minutes, seconds = (int(x) for x in clock.split(":"))
        self.assertTrue(0 < minutes * 60 + seconds < 120, clock)
        self.assertLessEqual(minutes * 60 + seconds, 119)
        self.assertEqual(page.inner_text("#timer .caps"), "Rest")

    def test_stopped_or_finished_timer_is_not_brought_back(self):
        page = self.open(self.PATH)
        page.wait_for_function("() => document.body.classList.contains('ready')")
        page.evaluate("startTimer(60, 'Rest'); stopTimer()")
        page.reload()
        page.wait_for_function("() => document.body.classList.contains('ready')")
        self.assertFalse(page.evaluate("document.getElementById('timer').classList.contains('show')"))


# ROW catalogue
class CatalogueShape(unittest.TestCase):
    def problems(self, change):
        records = copy.deepcopy(catalogue.records())
        change(next(r for r, _ in records if r["id"] == "eggspress-egg-salad"))
        return catalogue.problems(records)

    def test_non_object_rights_and_relations_are_named(self):
        for name, change in {
            "rights list": lambda r: r.update(rights=["MIT"]),
            "rights text": lambda r: r.update(rights="MIT"),
            "relation text": lambda r: r.update(relations=["uses"]),
            "relations object": lambda r: r.update(relations={"verb": "uses"}),
        }.items():
            with self.subTest(name):
                found = self.problems(change)
                self.assertTrue(any(p.startswith("eggspress-egg-salad:") for p in found), found)

    def test_unknown_units_are_named(self):
        def unit(value, **more):
            return lambda r: r.update(quantities=[dict({"id": "x", "amt": "1", "unit": value}, **more)])

        for name, change in {"unknown word": unit("zorp"), "not text": unit(5), "markup": unit("<b>cup")}.items():
            with self.subTest(name):
                found = self.problems(change)
                self.assertTrue(any(p.startswith("eggspress-egg-salad:") and "unit" in p for p in found), found)
        self.assertEqual(self.problems(unit("cup")), [])
        self.assertEqual(self.problems(unit("pinch", units="pinches")), [])


# ROW musing
class MusingMugDebugFill(Browser):
    PATH = "apps/musingmug-journal/"

    def state(self, page):
        return page.evaluate("JSON.stringify([Object.entries(localStorage).sort(), document.body.innerText])")

    def test_random_fill_confirms_first_and_is_absent_without_flag(self):
        page = self.open(self.PATH + "?debug")
        page.locator('[data-nav="settings"]').first.dispatch_event("click")
        page.wait_for_selector('[data-debug-action="fill-random"]', state="attached")
        before = self.state(page)
        seen = []
        page.on("dialog", lambda d: (seen.append(d.type), d.dismiss()))
        page.locator('[data-debug-action="fill-random"]').dispatch_event("click")
        page.wait_for_timeout(500)
        self.assertEqual(seen, ["confirm"])
        self.assertEqual(self.state(page), before)

    def test_no_debug_panel_without_flag(self):
        page = self.open(self.PATH)
        page.wait_for_timeout(800)
        self.assertEqual(page.locator('[data-debug-action="fill-random"]').count(), 0)


# ROW pmquiz
class ProjectPopQuizBank(Browser):
    PATH = "courses/projectpopquiz-exams/"

    def test_anki_headers_and_label(self):
        page = self.open(self.PATH)
        page.wait_for_function("() => window.PMQ_API && PMQ_API.exportBank")
        text = page.evaluate("PMQ_API.exportBank([{questionText:'Q',choices:['a','b'],correctAnswer:1,explanation:'E'}])")
        lines = text.split("\n")
        self.assertTrue(lines[0].startswith("#"), lines[0])
        self.assertEqual(lines[0], "#separator:tab")
        self.assertTrue(any(l.startswith("#columns:") for l in lines[:4]), lines[:4])
        self.assertEqual(lines[-2], "Q\tb\tE")
        body = page.evaluate("document.body.textContent")
        self.assertIn("PMBOK 7th Edition outline; the PMP exam changed on 9 July 2026", " ".join(body.split()))


# ROW playlist
class PlaylistProfBackends(Browser):
    PATH = "references/playlistprof-youtube-channels/"
    DEAD = ("inv.nadeko.net", "yewtu.be", "invidious.nerdvpn.de", "pipedapi.kavin.rocks")

    def test_no_dead_backend_and_youtube_default(self):
        hosts = []
        self.context.route("**/*", lambda route: (hosts.append(route.request.url), route.abort()) if not route.request.url.startswith(self.base) else route.continue_())
        page = self.open(self.PATH)
        page.wait_for_timeout(1500)
        csp = page.get_attribute('meta[http-equiv="Content-Security-Policy"]', "content")
        source = page.content()
        for host in self.DEAD:
            self.assertFalse(any(host in u for u in hosts), host)
            self.assertNotIn(host, csp)
            self.assertNotIn(host, source)
        self.assertIn("api.piped.private.coffee", csp)
        self.assertIn("youtube.com", page.get_attribute("#open-on-youtube", "href"))
        self.assertIn("piped.private.coffee", page.get_attribute("#open-on-instance", "href"))

    def test_oversize_import_is_refused(self):
        page = self.open(self.PATH)
        for field, status in (("#import-file-input", "#import-status"), ("#backup-restore-input", "#backup-status")):
            page.set_input_files(field, files=[{"name": "big.json", "mimeType": "application/json", "buffer": b" " * (5 * 1024 * 1024 + 1)}])
            page.wait_for_function("s => document.querySelector(s).textContent.trim().length > 0", arg=status)
            self.assertIn("5 MB", page.inner_text(status))


# ROW sounds
AUDIO_STUB = """
window.__osc = 0;
window.AudioContext = window.webkitAudioContext = class {
  constructor() { this.currentTime = 0; this.state = 'running'; this.destination = {}; }
  resume() { return Promise.resolve(); }
  createGain() { return { gain: { setValueAtTime() {}, exponentialRampToValueAtTime() {}, linearRampToValueAtTime() {}, value: 0 }, connect() {} }; }
  createOscillator() { window.__osc++; return { type: '', frequency: { value: 0, setValueAtTime() {} }, connect() {}, start() {}, stop() {} }; }
};
"""


class TimerSound(Browser):
    def setUp(self):
        super().setUp()
        self.context.add_init_script(AUDIO_STUB)
        self.page.emulate_media(reduced_motion="reduce")

    def start_free(self, page, seconds):
        page.evaluate("s => { document.querySelector('#timer-minutes').value = 0; document.querySelector('#timer-seconds').value = s; document.querySelector('#free-timer .t-go').click(); }", seconds)

    def ring(self, page):
        self.start_free(page, 1)
        page.wait_for_timeout(1800)

    def test_spoonspool_alert_plays_with_reduced_motion(self):
        page = self.open("recipes/spoonspool-recipes/")
        self.ring(page)
        self.assertGreater(page.evaluate("window.__osc"), 0)

    def test_spoonspool_sound_has_its_own_setting(self):
        page = self.open("recipes/spoonspool-recipes/")
        page.evaluate("() => document.querySelector('#sound').click()")
        self.assertEqual(page.get_attribute("#sound", "aria-pressed"), "false")
        self.ring(page)
        self.assertEqual(page.evaluate("window.__osc"), 0)

    def test_tickletodo_alert_plays_with_reduced_motion(self):
        page = self.open("apps/tickletodo-tasks/")
        page.click("#barAddBtn")
        page.fill("#itemText", "Sound task")
        page.click('#itemForm [type="submit"]')
        page.clock.install(time="2026-12-16T12:00:00-05:00")
        page.reload()
        if not page.is_visible("#focusMinutes"):
            page.click("#tools summary")
        page.fill("#focusMinutes", "1")
        page.dispatch_event("#focusMinutes", "change")
        page.locator('.task:has-text("Sound task") .focus-btn').first.dispatch_event("click")
        page.clock.run_for(61000)
        self.assertTrue(page.is_visible("#focusBreakBtn"))
        self.assertGreater(page.evaluate("window.__osc"), 0)


# ROW persist
PERSIST_STUB = """
window.__persist = 0;
StorageManager.prototype.persist = function () { window.__persist++; return Promise.resolve(true); };
"""


class PersistAfterSave(Browser):
    def setUp(self):
        super().setUp()
        self.context.add_init_script(PERSIST_STUB)

    def asks_on_open(self, path):
        page = self.open(path)
        page.wait_for_timeout(1500)
        return page.evaluate("window.__persist")

    def test_dicedigest_does_not_ask_on_open(self):
        self.assertEqual(self.asks_on_open("games/dicedigest-board-game-guides/"), 0)

    def test_spoonspool_does_not_ask_on_open_but_asks_after_a_save(self):
        self.assertEqual(self.asks_on_open("recipes/spoonspool-recipes/"), 0)
        self.page.evaluate("() => { document.querySelector('#timer-minutes').value = 0; document.querySelector('#timer-seconds').value = 30; document.querySelector('#free-timer .t-go').click(); }")
        self.assertEqual(self.page.evaluate("window.__persist"), 1)

    def test_agendaanchor_does_not_ask_on_open(self):
        self.assertEqual(self.asks_on_open("apps/agendaanchor-sessions/"), 0)


# ROW model
class AgendaAnchorModels(Browser):
    PATH = "apps/agendaanchor-sessions/"

    def panel(self, provider):
        page = self.open(self.PATH)
        page.locator('[data-route="settings"]').dispatch_event("click")
        page.locator("#byoai-toggle").dispatch_event("click")
        page.select_option("#byoai-sel-provider", provider)
        return page

    def test_default_gemini_model_is_current(self):
        page = self.panel("gemini")
        models = page.eval_on_selector_all("#byoai-sel-model option", "o => o.map(x => x.value)")
        self.assertTrue(models)
        self.assertFalse(models[0].startswith("gemini-2.0-flash"), models)
        self.assertFalse(any(m.startswith("gemini-2.0") for m in models), models)

    def test_o_series_uses_max_completion_tokens(self):
        bodies = []

        def reply(route):
            bodies.append(route.request.post_data_json)
            route.fulfill(status=200, content_type="application/json", body='{"choices":[{"message":{"content":"ok"}}]}')

        self.context.route("https://api.openai.com/**", reply)
        page = self.panel("openai")
        page.fill("#byoai-inp-key", "sk-test-synthetic")
        page.select_option("#byoai-sel-model", "o3")
        page.click("#byoai-btn-save")
        page.fill("#byoai-input", "hello")
        page.click("#byoai-btn-send")
        page.wait_for_timeout(1500)
        self.assertTrue(bodies)
        self.assertIn("max_completion_tokens", bodies[0])
        self.assertNotIn("max_tokens", bodies[0])


# ROW intel
class IntelInsightCustody(Browser):
    PATH = "tools/intelinsight-workbench/"
    CASE = {
        "format": "intelinsight-case", "version": 1, "exportedAt": "2026-12-22T00:00:00.000Z",
        "case": {
            "title": "Fixture", "question": "Q", "observations": [], "purposes": [], "entities": [], "links": [], "places": [],
            "records": [{"id": "r1", "kind": "note", "label": "Ledger", "source": "County registry", "text": "t", "digest": "", "size": 1, "mediaType": ""}],
            "events": [
                {"id": "e2", "rawDate": "2026-05-02", "label": "Later", "uncertainty": "exact"},
                {"id": "e1", "rawDate": "2026-01-02", "label": "Earlier", "uncertainty": "exact"},
            ],
        },
        "custody": [{"seq": 1, "action": "add", "at": "2026-01-01T00:00:00.000Z", "digest": "", "prev": "0", "hash": "not-a-real-hash"}],
    }

    def restore(self):
        import json

        page = self.open(self.PATH)
        page.once("dialog", lambda d: d.accept())
        page.click("#tabCase")
        page.set_input_files("#restoreFile", files=[{"name": "c.json", "mimeType": "application/json", "buffer": json.dumps(self.CASE).encode()}])
        page.click("#restoreGo")
        page.get_by_text("Case restored").first.wait_for()
        return page

    def test_failed_custody_log_survives_restore_and_export(self):
        import json

        page = self.restore()
        with page.expect_download() as got:
            page.click("#saveCase")
        saved = json.loads(Path(got.value.path()).read_text(encoding="utf-8"))
        self.assertEqual(len(saved.get("custodyUnverified", [])), 1, list(saved))
        page.reload()
        with page.expect_download() as got:
            page.click("#tabCase")
            page.click("#saveCase")
        again = json.loads(Path(got.value.path()).read_text(encoding="utf-8"))
        self.assertEqual(len(again.get("custodyUnverified", [])), 1)

    def test_report_has_evidence_source_and_sorted_timeline(self):
        page = self.restore()
        page.click("#tabReports")
        page.locator("#repOut", has_text="Ledger").wait_for()
        report = page.inner_text("#repOut")
        self.assertIn("County registry", report)
        self.assertLess(report.index("Earlier"), report.index("Later"))


if __name__ == "__main__":
    unittest.main()
