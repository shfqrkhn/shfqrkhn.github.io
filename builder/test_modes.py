"""P3.0: a mode is a page inside its host, built from a source page, with no registry entry and no home tile.
The built-site tests need a finished build."""
import contextlib
import functools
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

from builder import modes, moved

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
ADDRESS = "library/game-guides"
OLD_PAGE = "guides/levellore-game-guides"
APP = "levellore-game-guides"
# mode address, old page, app id, front selector, deep hash, deep selector, a saved key of its own
CASES = (
    (ADDRESS, OLD_PAGE, APP, 'a.gw-card[href="#guide/boonbuilder-hades"]', "#guide/boonbuilder-hades/faq", "#faq",
     "hades-eris-protocol.ticks"),
    ("library/cook", "recipes/spoonspool-recipes", "spoonspool-recipes", "#index-view", "#recipe/quick-toast/method",
     "#method", "spoon.favs"),
    ("library/watch-and-learn", "references/playlistprof-youtube-channels", "playlistprof-youtube-channels",
     'li[data-slug="pbs-eons"]', "#channel/pbs-eons", 'li[data-slug="pbs-eons"].route-hit', "playlistprof.notes.v1"),
    ("apps/flexxfiles-workout-log/stepsleuth", "tools/stepsleuth-step-counter", "stepsleuth-steps", "#rail",
     "#activity/badminton_game", "#view-estimate", "stepsleuth.day.v1"),
    ("apps/tickletodo-tasks/rootroutine", "guides/rootroutine-planting-calendar", "rootroutine-planting-calendar",
     "#garden-plan", "#frost-calendar", "#frost-calendar", "garden.city"),
    ("apps/tickletodo-tasks/agendaanchor", "apps/agendaanchor-sessions", "agendaanchor-sessions", "#create-workspace-form",
     "#main-content", "#create-workspace-form", "commonground.resume"),
    ("apps/tickletodo-tasks/mullmatrix", "apps/mullmatrix-briefs", "mullmatrix-briefs", "#case-select",
     "#journal", "#journal-form", "ledgersuite.look"),
    ("tools/trimtuck-tools/intelinsight", "tools/intelinsight-workbench", "intelinsight-workbench", "#hashIn",
     "#case/custody-log", "#verify", "omn.tools.intelinsight-workbench.v1"),
    ("tools/trimtuck-tools/chartchomp", "tools/chartchomp-charts", "chartchomp-charts", "#help-top", "#help",
     "#help-dlg", "tsdash.lastDataset"),
    ("apps/mellowmuffle-radio/castcrumbs", "references/castcrumbs-atlas", "castcrumbs-atlas", "#about-credits",
     "#/data", "#main", "cc-recent"),
    ("library/promptpantry", "tools/yapyard-ai-chat", "yapyard-ai-chat", "#pp-list", "#prompts/new", "#pp-e-title",
     "omn.apps.promptpantry-library.v1"),
    ("library/free-apps", "references/sourcesifter-github-catalogue", "sourcesifter-github-catalogue", "#tryQueuePanel, button[data-view=agent] >> visible=true",
     "#repo/0x192/universal-android-debloater", "#detailPanel", "sourcesifter.trials.v1"),
)
# modes that never had a page of their own, with a saved key of each
NEW = tuple(("%s/%s" % (host, name), "omn.%s.%s.v1" % (kind, name)) for host, name, kind in (
    ("apps/stashsensei-budget", "budgetbuffalo", "apps"), ("apps/stashsensei-budget", "refundrhino", "apps"),
    ("apps/tickletodo-tasks", "ditherdodo", "apps"), ("apps/tickletodo-tasks", "triptapir", "apps"),
    ("apps/riffready-music-practice", "tuneturtle", "apps"), ("tools/trimtuck-tools", "gaugegoblin", "tools"),
    ("apps/tickletodo-tasks", "nestnewt", "apps"), ("apps/tickletodo-tasks", "folderflamingo", "apps"),
    ("apps/musingmug-journal", "breathebear", "apps"), ("tools/trimtuck-tools", "chatterchips", "tools"),
    ("tools/trimtuck-tools", "grumblegoose", "tools"),
    ("games/dicedigest-board-game-guides", "buzzerbeaver", "games"), ("games/dicedigest-board-game-guides", "puzzleplatypus", "games"),
    ("games/dicedigest-board-game-guides", "doodledandy", "games"), ("apps/flexxfiles-workout-log", "squatsquirrel", "apps"),
    ("library", "drilldingo", "references"),
    ("apps/tickletodo-tasks", "pantrypanda", "references"), ("apps/musingmug-journal", "memoirmarmot", "apps"),
    ("games/dicedigest-board-game-guides", "cluecaboodle", "games"), ("games/dicedigest-board-game-guides", "yarnyeti", "games"),
    ("library", "pageparrot", "apps"),
    ("library", "ballotbadger", "apps"), ("library", "mindmoose", "apps"),
    ("library", "genregenie", "references"), ("library", "bonjourbureaucrat", "apps"), ("apps/mellowmuffle-radio", "retroreindeer", "apps")))
# a mode that is one part of its old page, built from a source of its own, so it has nothing to be equal to
EXTRACTED = {"library/promptpantry"}
STATELESS = {"transcripttidy", "filefalcon", "gizmogecko", "fizzferret", "anatomyarmadillo-body-atlas"}  # saves nothing, so the storage map has no rule for it


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def policy(path):
    text = path.read_text(encoding="utf-8")
    found = re.search(r'http-equiv="Content-Security-Policy" content="([^"]*)"', text)
    return {part.split()[0]: sorted(part.split()[1:]) for part in found.group(1).split(";") if part.strip()}


def body(text):
    """The page without its home link and download link: what the mode and the old page must share."""
    text = re.sub(r'(\.\./)+', "../", text)  # a mode can sit one level deeper than its old page
    text = re.sub(r'<a\b[^>]*id="back-to-hub"[^>]*>', "", text)
    text = re.sub(r' data-omnevum-title="[^"]*"', "", text)  # the name differs: the mode drops "Game Guides"
    text = re.sub(r'\s*<a\b[^>]*\bdownload\b[^>]*>.*?</a>', "", text, flags=re.S)
    return re.sub(r'<footer class="omn-frame-kit"[^>]*></footer>\s*', "", text)  # held only the download link


def unframed(text):
    """An archived page is published without the frame, so parity with it leaves the frame tags out."""
    text = re.sub(r'<(?:script[^>]*src|link[^>]*href)="(?:\.\./)+scripts/[^"]*"[^>]*>(?:</script>)?\s*', "", text)
    text = re.sub(r'<button[^>]*(?:id="factory-reset"|data-omnevum-about).*?</button>', "", text, flags=re.S)
    return re.sub(r"<meta[^>]+Content-Security-Policy[^>]*>", "", text)


def archived_ids():
    pages = json.loads((ROOT / "builder" / "registry.json").read_text(encoding="utf-8"))["pages"]
    return {p["id"] for p in pages if p.get("archived")}


def registry_ids():
    pages = json.loads((ROOT / "builder" / "registry.json").read_text(encoding="utf-8"))["pages"]
    return {p["id"] for p in pages}


def entry(**more):
    return dict({"host": "library", "source": "apps/APPS-GUID-LevelLore-v*.html", "title": "LevelLore", "keys": APP,
                 "kind": "guides", "topic": "games", "blurb": "Guides."}, **more)


class Table(unittest.TestCase):
    def test_problems(self):
        hosts = ["library", "apps/tickletodo-tasks"]
        self.assertEqual(modes.problems({"library/game-guides": entry()}, hosts, ROOT / "sources"), [])
        for table, word in (({"library/game-guides": entry(source="apps/NONE-v*.html")}, "source"),
                            ({"attic/game-guides": entry(host="attic")}, "host"),
                            ({"library/guides": entry()}, "collides"),
                            ({"other/game-guides": entry()}, "address")):
            found = modes.problems(table, hosts, ROOT / "sources")
            self.assertEqual(len(found), 1, found)
            self.assertIn(word, found[0])

    def test_a_missing_field_is_reported(self):
        short = entry()
        del short["keys"]
        self.assertIn("keys", modes.problems({ADDRESS: short}, ["library"], ROOT / "sources")[0])

    def test_a_name_no_other_page_or_mode_uses(self):
        for table, taken in (({ADDRESS: entry()}, ["guides/game-guides"]),
                             ({ADDRESS: entry(), "apps/x/game-guides": entry(host="apps/x")}, [])):
            found = modes.problems(table, ["library", "apps/x"], ROOT / "sources", taken)
            self.assertTrue(found and all("name" in f for f in found), found)

    def test_a_source_a_mode_builds_from_is_in_use(self):
        table = {ADDRESS: entry()}
        source = next((ROOT / "sources" / "apps").glob("APPS-GUID-LevelLore-v*.html"))
        other = next((ROOT / "sources" / "apps").glob("APPS-GUID-SpoonSpool-v*.html"))
        self.assertTrue(modes.uses(table, source, ROOT / "sources"))
        self.assertFalse(modes.uses(table, other, ROOT / "sources"))


class Removal(unittest.TestCase):
    def test_each_old_page_already_has_its_forward(self):
        """The entry waits while the page is live; removal then needs no further work on addresses."""
        table = moved.load()
        registry = json.loads((ROOT / "builder" / "registry.json").read_text(encoding="utf-8"))["pages"]
        aliases = {p["id"]: p.get("aliases", []) for p in registry}
        for address, old, app, *_rest in CASES:
            with self.subTest(address):
                entry = table.get(old, {})
                host = modes.load()[address]["host"].split("/")[-1]
                pin = "course-library" if host == "library" else next(x["id"] for x in registry if x["slug"] == host)
                self.assertEqual((entry.get("id"), entry.get("to"), entry.get("pin")), (app, address, pin))
                if app in aliases:  # a retired page has left the registry; the entry keeps its aliases
                    self.assertEqual(entry.get("aliases"), aliases[app])

    def test_old_yapyard_transcript_links_go_to_transcripttidy(self):
        hashes = moved.load()["tools/yapyard-ai-chat"]["hash"]
        for part in ("transcripts", "transcripts/help", "transcripts/licences"):
            self.assertEqual(hashes.get(part), "tools/trimtuck-tools/transcripttidy", part)

    def test_removing_a_page_keeps_the_source_its_mode_builds_from(self):
        from builder import archive
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "apps").mkdir()
            source = tmp / "apps" / "APPS-GUID-LevelLore-v1.0.0.html"
            source.write_text("kept", encoding="utf-8")
            reg = {"pages": [{"id": APP, "slug": APP, "title": "Old", "kind": "guides", "source": "apps/APPS-GUID-LevelLore-v*.html"}]}
            pages = [dict(src="registry", data=reg["pages"][0], id=APP, slug=APP, title="Old", kind="guides")]
            with mock.patch.multiple(archive, REG=str(tmp / "registry.json"), SOURCES=str(tmp), SUP=str(tmp / "history")), \
                    mock.patch.object(archive.moved, "load", return_value={OLD_PAGE: {}}), \
                    mock.patch.object(sys, "argv", ["archive.py", "remove", APP, "--yes"]), \
                    contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(archive.remove(reg, pages, [APP], False), 0)
            self.assertEqual(source.read_text(encoding="utf-8"), "kept")
            self.assertTrue((tmp / "history" / source.name).is_file())


    def test_a_record_still_resolves_after_the_page_it_uses_is_retired(self):
        from builder import catalogue
        found = [(r, f) for r, f in catalogue.records() if any(x["id"] == "spoonspool-recipes" for x in r["relations"])]
        self.assertTrue(found)
        left = catalogue.registry_ids() - {"spoonspool-recipes"}
        with mock.patch.object(catalogue, "registry_ids", lambda: left):
            self.assertEqual(catalogue.problems(found), [])


http.server.ThreadingHTTPServer.request_queue_size = 128  # why: test_offline_packs.Server


class Built(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from playwright.sync_api import sync_playwright
        play = sync_playwright().start()
        cls.addClassCleanup(play.stop)
        cls.browser = play.chromium.launch()
        cls.addClassCleanup(cls.browser.close)

    def serve(self):
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(SITE)))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return server, "http://127.0.0.1:%d/" % server.server_address[1]

    def page(self, **options):
        context = self.browser.new_context(viewport={"width": 390, "height": 640}, **options)
        self.addCleanup(context.close)
        page = context.new_page()
        self.errors = []
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.set_default_timeout(20000)
        return page

    def test_mode_built(self):
        front = (SITE / "library" / "index.html").read_text(encoding="utf-8")
        _, url = self.serve()
        for address, old, app, shown, deep, target, _key in CASES:
            with self.subTest(address):
                built = SITE / address / "index.html"
                text = built.read_text(encoding="utf-8")
                self.assertIn('data-omnevum-app="%s"' % app, text)
                back = re.search(r'<a\b[^>]*id="back-to-hub"[^>]*>', text).group(0)
                self.assertIn('href="../"', back)
                host = address.rsplit("/", 1)[0]
                label = modes.load()[address].get("back", "Library")
                self.assertIn('aria-label="Back to %s"' % label, back)
                if app in registry_ids() and address not in EXTRACTED:  # parity with the old page, for as long as there is one
                    before = (SITE / old / "index.html").read_text(encoding="utf-8")
                    if app in archived_ids():
                        self.assertEqual(body(unframed(text)), body(unframed(before)))
                    else:
                        self.assertEqual(policy(built), policy(SITE / old / "index.html"))
                        self.assertEqual(body(text), body(before))
                if host == "library":
                    self.assertTrue('href="../%s/"' % address in front, "not listed on the Library front: " + address)
                page = self.page(service_workers="block")
                page.goto(url + address + "/")
                page.wait_for_selector(shown)
                page.goto(url + address + "/" + deep)
                page.wait_for_selector(target, state="visible")
                page.keyboard.press("Escape")  # a deep link may open a dialog over the page
                page.locator("#back-to-hub").click()
                page.wait_for_url(url + host + "/")
                if host != "library":
                    page.goto(url + host + "/#more")  # the host's own page leads to it, however the link is written
                    page.click('a[href$="/%s/"]' % address.rsplit("/", 1)[1])
                    page.wait_for_url(url + address + "/")
                self.assertEqual(self.errors, [])

    def test_mode_offline(self):
        for address, _old, _app, shown, *_rest in CASES:
            with self.subTest(address):
                server, url = self.serve()
                page = self.page()
                page.goto(url)
                page.evaluate("()=>navigator.serviceWorker.ready.then(()=>1)")
                page.wait_for_function("()=>!!navigator.serviceWorker.controller")
                page.goto(url + address + "/")
                deadline = time.monotonic() + 30  # wait_for_function does not await a promise
                while not page.evaluate("u=>caches.match(u).then(r=>!!r)", url + address + "/"):
                    assert time.monotonic() < deadline, 'the mode page was never cached'
                    page.wait_for_timeout(50)
                server.shutdown()
                server.server_close()
                page.reload()
                page.wait_for_selector(shown)

    def test_playlistprof_restores_a_backup_and_deletes_everything(self):
        names = ("prefs", "library", "notes", "progress", "review", "instances", "activity")
        keys = {"playlistprof.%s.v1" % n: {"schemaVersion": 1} for n in names}
        old = {"format": "playlistprof-backup", "schemaVersion": 1, "keys": keys}
        _, url = self.serve()
        page = self.page(service_workers="block")
        page.goto(url + "library/watch-and-learn/#library")
        page.set_input_files("#backup-restore-input", files=[
            {"name": "old.json", "mimeType": "application/json", "buffer": json.dumps(old).encode("utf-8")}])
        page.wait_for_selector("#backup-status:has-text('Restored 7')")
        page.evaluate("()=>{localStorage.setItem('ytsubs.look','dark');localStorage.setItem('other.app','stays')}")
        mine = "()=>Object.keys(localStorage).filter(k=>k.startsWith('playlistprof.')||k==='ytsubs.look').length"
        page.once("dialog", lambda d: d.dismiss())
        page.click("#backup-delete-btn")
        self.assertEqual(page.evaluate(mine), 8)
        page.once("dialog", lambda d: d.accept())
        with page.expect_navigation():
            page.click("#backup-delete-btn")
        page.wait_for_selector('li[data-slug="pbs-eons"]', state="attached")
        self.assertEqual(page.evaluate(mine), 0)
        self.assertEqual(page.evaluate("()=>localStorage.getItem('other.app')"), "stays")

    def test_agendaanchor_saves_every_matter_and_a_reset_leaves_no_copy(self):
        _, url = self.serve()
        page = self.page(service_workers="block", accept_downloads=True)
        address = url + "apps/tickletodo-tasks/agendaanchor/"
        folder = ("async()=>{const r=await navigator.storage.getDirectory();const n=[];"
                  "for await(const k of r.keys())n.push(k);return n}")
        page.goto(address)
        page.fill("#ws-name", "Team")
        page.fill("#ws-owner", "Sam")
        page.click("#create-workspace-form button[type=submit]")
        page.wait_for_selector("#create-workspace-form", state="detached")
        page.goto(address + "#settings")
        page.click(".debug-summary")
        page.click('[data-action="populate-demo-data"]')
        page.wait_for_selector("text=Demo:")
        page.goto(address + "#settings")
        with page.expect_download() as got:
            page.click('[data-action="export-every-matter"]')
        saved = Path(got.value.path()).read_bytes()
        count = len(json.loads(saved)["bundles"])
        self.assertGreaterEqual(count, 2)
        page.evaluate("async()=>{await(await navigator.storage.getDirectory()).getDirectoryHandle('commonground',{create:true})}")
        page.click('[data-action="factory-reset"]')
        page.fill("#modal-factory-reset-phrase", "DELETE")
        with page.expect_navigation():
            page.click(".btn-danger[data-action^=modal]")
        page.wait_for_selector("#create-workspace-form")
        self.assertNotIn("commonground", page.evaluate(folder))
        page.fill("#ws-name", "Again")
        page.fill("#ws-owner", "Sam")
        with page.expect_file_chooser() as chooser:
            page.click("#ws-import-btn")
        chooser.value.set_files(files=[{"name": "every.json", "mimeType": "application/json", "buffer": saved}])
        page.wait_for_selector("#global-notice:has-text('%d matters')" % count)
        self.assertEqual(self.errors, [])

    def test_mullmatrix_reset_leaves_no_look_and_says_what_a_backup_omits(self):
        _, url = self.serve()
        page = self.page(service_workers="block", accept_downloads=True)
        page.goto(url + "apps/tickletodo-tasks/mullmatrix/")
        page.wait_for_selector("#case-select option", state="attached")
        self.assertIn("Not in the file: the recovery log, kept copies and the look.", page.text_content("#help"))
        page.evaluate("localStorage.setItem('ledgersuite.look','ink')")
        page.goto(url + "apps/tickletodo-tasks/mullmatrix/#repair")
        with page.expect_download():
            page.click("#reset-local-btn")
            page.click("#reset-local-btn")
        page.wait_for_selector("text=Erased. Backup downloaded.")
        self.assertIsNone(page.evaluate("localStorage.getItem('ledgersuite.look')"))
        self.assertEqual(self.errors, [])

    def test_a_case_from_the_old_intelinsight_page_opens_verifies_and_exports(self):
        _, url = self.serve()
        page = self.page(service_workers="block", accept_downloads=True)
        old = "tools/intelinsight-workbench"  # once that page is removed, its stored case is what is left
        page.goto(url + (old if "intelinsight-workbench" in registry_ids() else "tools/trimtuck-tools/intelinsight")
                  + "/#case")
        page.fill("#evLabel", "Seen on the old page")
        page.click("#evAdd")
        page.wait_for_function("()=>(localStorage.getItem('omn.tools.intelinsight-workbench.v1')||'').includes('Seen on the old page')")
        page.goto(url + "tools/trimtuck-tools/intelinsight/#case/custody-log")
        self.assertIn("Seen on the old page", page.text_content("#case"))
        page.click("#verify")
        page.wait_for_selector("#status:has-text('Custody log checks out')")
        page.goto(url + "tools/trimtuck-tools/intelinsight/#reports")
        with page.expect_download() as got:
            page.click("#repStix")
        bundle = json.loads(Path(got.value.path()).read_bytes())
        self.assertEqual(bundle["type"], "bundle")
        self.assertEqual([o["type"] for o in bundle["objects"]], ["observed-data"])
        self.assertEqual(self.errors, [])

    def test_chartchomp_keeps_its_datasets_and_its_all_datasets_file_imports(self):
        _, url = self.serve()
        page = self.page(service_workers="block", accept_downloads=True)
        old = "tools/chartchomp-charts"
        new = "tools/trimtuck-tools/chartchomp"
        page.goto(url + (old if "chartchomp-charts" in registry_ids() else new) + "/")
        for name in ("first", "second"):
            page.locator("button", has_text="Import CSV").first.click()
            page.click("text=Paste CSV text instead")
            page.fill("#csv-paste", "date,%s_kg\n2026-01-01,80.5\n2026-01-02,80.1\n" % name)
            page.click("#csv-paste-go")
            page.wait_for_selector("#import-unit")
            if not page.input_value("#import-unit"):
                page.fill("#import-unit", "kg")
            page.evaluate("window.__tsImp=null")
            page.locator("button", has_text="Import").last.click()
            page.wait_for_selector("[aria-label='Close import dialog']", state="detached")
        count = ("()=>new Promise(r=>{const o=indexedDB.open('TSDashDB');o.onsuccess=()=>{const t=o.result"
                 ".transaction(['datasets','points']);const a=t.objectStore('datasets').count(),"
                 "b=t.objectStore('points').count();t.oncomplete=()=>{o.result.close();r([a.result,b.result])}}})")
        self.assertEqual(page.evaluate(count), [2, 4])
        page.goto(url + new + "/")  # the same database, at the new address
        page.wait_for_selector("#help-top")
        self.assertEqual(page.evaluate(count), [2, 4])
        with page.expect_download() as got:
            page.locator("button", has_text="Export All Datasets JSON").dispatch_event("click")
        saved = Path(got.value.path()).read_bytes()
        self.assertEqual(len(json.loads(saved)["packages"]), 2)
        fresh = self.page(service_workers="block")
        fresh.goto(url + new + "/")
        fresh.locator('input[accept=".json,application/json"]').set_input_files(files=[
            {"name": "all.json", "mimeType": "application/json", "buffer": saved}])
        fresh.wait_for_selector("text=Imported 2 datasets.")
        self.assertEqual(fresh.evaluate(count), [2, 4])
        self.assertEqual(self.errors, [])

    def test_prompts_saved_on_the_old_yapyard_page_are_in_promptpantry_and_no_key_is_exported(self):
        _, url = self.serve()
        page = self.page(service_workers="block", accept_downloads=True)
        old, new = "tools/yapyard-ai-chat", "library/promptpantry"
        page.goto(url + (old if "yapyard-ai-chat" in registry_ids() else new) + "/#prompts/new")
        page.fill("#pp-e-title", "Saved on the old page")
        page.fill("#pp-e-slottxt", "") if page.is_visible("#pp-e-slottxt") else None
        page.locator("#pp-e-fields textarea, #pp-e-fields input").first.fill("Say hello.")
        page.click("#pp-e-save")
        page.wait_for_function("()=>(localStorage.getItem('omn.apps.promptpantry-library.v1')||'').includes('Saved on the old page')")
        page.evaluate("localStorage.setItem('byok-chat-key-vault-v1','sk-not-for-export')")
        page.goto(url + new + "/")
        page.wait_for_selector("#pp-list :text('Saved on the old page')")
        with page.expect_download() as got:
            page.click("#pp-export")
        saved = Path(got.value.path()).read_text(encoding="utf-8")
        self.assertIn("Saved on the old page", saved)
        self.assertNotIn("sk-not-for-export", saved)
        self.assertNotIn("sk-not-for-export", page.evaluate("()=>OmnevumReset.exportAppData('yapyard-ai-chat')"))
        page.evaluate("localStorage.setItem('omn.apps.promptpantry-library.v1_backup_1','old copy')")
        page.evaluate("()=>OmnevumReset.resetApp('yapyard-ai-chat')")
        self.assertIsNone(page.evaluate("localStorage.getItem('omn.apps.promptpantry-library.v1_backup_1')"))
        self.assertEqual(self.errors, [])

    def test_transcripttidy_is_reached_from_trimtuck_and_tidies_a_file(self):
        _, url = self.serve()
        page = self.page(service_workers="block")
        page.goto(url + "tools/trimtuck-tools/#more")
        page.click('a[href$="/transcripttidy/"]')
        page.wait_for_url(url + "tools/trimtuck-tools/transcripttidy/")
        chat = {"chunkedPrompt": {"chunks": [{"role": "user", "text": "Name a bird."}, {"role": "model", "text": "A heron."}]}}
        page.set_input_files("#tt-pick", files=[{"name": "birds.json", "mimeType": "application/json",
                                                  "buffer": json.dumps(chat).encode("utf-8")}])
        page.click("#tt-addAll")
        page.wait_for_function("()=>document.querySelector('#tt-pv').value.includes('A heron.')")
        page.goto(url + "tools/trimtuck-tools/transcripttidy/#transcripts/help")
        page.wait_for_selector("#tt-helpDlg", state="visible")
        self.assertEqual(self.errors, [])

    def test_the_radio_page_does_not_fetch_castcrumbs_until_it_is_opened(self):
        _, url = self.serve()
        page = self.page(service_workers="block")
        asked = []
        page.on("request", lambda r: asked.append(r.url))
        page.goto(url + "apps/mellowmuffle-radio/", wait_until="networkidle")
        self.assertEqual([u for u in asked if "castcrumbs" in u], [])
        self.assertTrue(page.locator('a[href$="/castcrumbs/"]').is_visible())

    def test_the_cook_mode_is_where_recipes_open(self):
        rows = json.loads((SITE / "library" / "index" / "titles.json").read_text(encoding="utf-8"))
        self.assertIn("library/cook/#recipe/quick-toast", [row[1] for row in rows])
        manifest = json.loads((SITE / "manifest.webmanifest").read_text(encoding="utf-8"))
        self.assertIn("./library/cook/", [s["url"] for s in manifest["shortcuts"] if s["name"] == "Recipes"])

    def test_mode_in_search(self):
        rows = json.loads((SITE / "library" / "index" / "titles.json").read_text(encoding="utf-8"))
        self.assertIn(ADDRESS + "/", [row[1] for row in rows])
        _, url = self.serve()
        page = self.page(service_workers="block")
        page.goto(url + "library/")
        page.fill("#q", "hades")
        page.wait_for_selector('body[data-done="hades"]')
        self.assertIn("../%s/" % ADDRESS, page.eval_on_selector_all("#results a", "a=>a.map(x=>x.getAttribute('href'))"))

    def test_the_try_queue_is_still_there_after_a_reload(self):
        _, url = self.serve()
        page = self.page(service_workers="block")
        page.goto(url + "library/free-apps/#repo/0x192/universal-android-debloater")
        page.click("#detailPanel .trial-toggle")
        page.goto(url + "library/free-apps/#view/explore")
        page.reload()
        page.select_option("#tryQueueRows select", "Testing")
        page.fill("#tryQueueRows textarea", "runs on the phone")
        page.reload()
        page.wait_for_selector("#tryQueueRows textarea")
        self.assertEqual(page.input_value("#tryQueueRows select"), "Testing")
        self.assertEqual(page.input_value("#tryQueueRows textarea"), "runs on the phone")
        page.click("#tryQueueRows .try-controls button")  # it holds work, so the page asks first
        page.reload()

    def test_a_saved_project_the_catalogue_no_longer_lists_is_not_thrown_away(self):
        _, url = self.serve()
        page = self.page(service_workers="block")
        page.goto(url + "library/free-apps/#repo/0x192/universal-android-debloater")
        gone = '{"slug":"someone/gone","status":"Saved","note":"keep me"}'
        page.evaluate("t=>localStorage.setItem('sourcesifter.trials.v1',t)",
                      '{"format":"gh-omni-trials/v1","trials":[%s]}' % gone)
        page.reload()
        page.click("#detailPanel .trial-toggle")
        stored = page.evaluate("()=>localStorage.getItem('sourcesifter.trials.v1')")
        self.assertIn("keep me", stored)
        self.assertIn("universal-android-debloater", stored)

    def test_a_category_link_lands_on_its_category(self):
        _, url = self.serve()
        page = self.page(service_workers="block")
        page.goto(url + "library/free-apps/#category/android-and-devices")
        page.wait_for_function("()=>document.getElementById('domain').value.includes('Android')")

    def test_new_modes_are_linked_and_reset_with_their_data(self):
        """A mode with no old page: its host leads to it, it leads back, and reset from the hub covers its key."""
        _, url = self.serve()
        for address, key in NEW:
            with self.subTest(address):
                host, name = address.rsplit("/", 1)
                page = self.page(service_workers="block")
                page.goto(url + host + "/")
                page.locator('a[href$="/%s/"]' % name).first.dispatch_event("click")  # it may sit in a closed panel
                page.wait_for_url(url + address + "/")
                page.wait_for_function("()=>!!window.OmnevumReset")
                page.evaluate("k=>localStorage.setItem(k,'[\"kept\"]')", key)
                app = modes.load()[address]["keys"]
                self.assertIn("kept", page.evaluate("app=>OmnevumReset.exportAppData(app)", app))
                page.evaluate("app=>OmnevumReset.resetApp(app)", app)
                self.assertIsNone(page.evaluate("k=>localStorage.getItem(k)", key))
                page.locator("#back-to-hub").click()
                page.wait_for_url(url + host + "/")
                self.assertEqual(self.errors, [])

    def test_keys_listed(self):
        table = modes.load()
        rules = json.loads((SITE / "scripts" / "rebuild" / "storage-map.json").read_text(encoding="utf-8"))
        known = set(rules["exactKeys"].values()) | {r["namespace"] for r in rules["prefixRules"] + rules["patternKeys"]}
        self.assertEqual([a for a, e in table.items() if e["keys"] not in known | STATELESS], [])
        _, url = self.serve()
        for address, _old, app, shown, _deep, _target, key in CASES:
            with self.subTest(address):
                page = self.page(service_workers="block")
                page.goto(url + address + "/")
                page.wait_for_function("()=>!!window.OmnevumReset")
                page.wait_for_selector(shown, state="attached")  # a page tidies its own keys while it starts
                page.evaluate("k=>localStorage.setItem(k,'[\"kept\"]')", key)
                self.assertIn("kept", page.evaluate("app=>OmnevumReset.exportAppData(app)", app))
                page.evaluate("app=>OmnevumReset.resetApp(app)", app)
                self.assertIsNone(page.evaluate("k=>localStorage.getItem(k)", key))

if __name__ == "__main__":
    unittest.main()
