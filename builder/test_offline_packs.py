"""C4 and C5: what is saved for offline, on the built site with its real worker. Chromium, local server, synthetic data."""
import faulthandler
import functools
import http.client
import http.server
import socket
import threading
import time
import unittest
from pathlib import Path

from playwright.sync_api import sync_playwright

SITE = Path(__file__).resolve().parents[1] / "site"
RECIPE = "library/cook"
HEAVY = "courses/diagramduel-systems-design"  # one page plus a sidecar loaded on demand
SIDECAR = "auctionacademy-classroom-game.html"


# How long a worker may take to install. It takes under a second on an idle machine and was measured at over 30 s
# with every core busy, so this is a hang limit, not a speed budget.
READY_MS = 60000


class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True
    # The default backlog of 5 overflows under load: a refused request fails the worker's install, so `ready` never resolves.
    request_queue_size = 128
    delay, broken, patched = 0, (), ()

    def __init__(self, *args, **kwargs):
        self.open = set()
        super().__init__(*args, **kwargs)

    def process_request(self, request, client_address):
        self.open.add(request)
        super().process_request(request, client_address)

    def shutdown_request(self, request):
        self.open.discard(request)
        super().shutdown_request(request)

    def server_close(self):
        for sock in list(self.open):  # kept-alive connections would go on answering after shutdown()
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
        super().server_close()


class Files(http.server.SimpleHTTPRequestHandler):
    # Keep connections open. HTTP/1.0 used one client port per file; under parallel runs Windows ran out (ERR_ADDRESS_IN_USE),
    # a fetch failed, and a page was not saved or the worker never became ready.
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        time.sleep(self.server.delay)
        if any(part in self.path for part in self.server.broken):
            return self.send_error(500)
        self.server.seen.append(self.path)
        if self.path in self.server.patched:  # as if a newer release had been deployed
            body = Path(self.translate_path(self.path))
            body = (body / "index.html" if body.is_dir() else body).read_bytes() + b"<!-- newer -->"
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            return self.wfile.write(body)
        super().do_GET()

    def log_message(self, *args):
        pass


class Offline(unittest.TestCase):
    def setUp(self):
        # Some waits here have no timeout of their own. A hang then prints where it stopped, ahead of the 600 s kill.
        faulthandler.dump_traceback_later(240, exit=True)
        self.addCleanup(faulthandler.cancel_dump_traceback_later)
        self.server = Server(("127.0.0.1", 0), functools.partial(Files, directory=str(SITE)))
        self.server.seen = []
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.stop)
        self.base = "http://127.0.0.1:%d/" % self.server.server_address[1]
        play = sync_playwright().start()
        self.addCleanup(play.stop)
        browser = self.browser = play.chromium.launch()
        self.addCleanup(browser.close)
        self.page = browser.new_page(viewport={"width": 390, "height": 720})
        self.page.set_default_timeout(10000)
        self.errors = []
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.goto(self.base)
        self.page.evaluate("()=>Promise.race([navigator.serviceWorker.ready.then(()=>1),"
                           "new Promise((_,fail)=>setTimeout(()=>fail(new Error('service worker not ready')),%d))])" % READY_MS)
        self.page.reload()
        self.settled()

    def settled(self):
        """The hub asks for the state as it opens; let those answers arrive before asking for more."""
        self.page.wait_for_selector('#off[data-s="idle"]', timeout=10000)
        time.sleep(0.5)

    def stop(self):
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            self.server = None

    def ask(self, message, until=None):
        """Post a message and wait for a status with no run left, or (until) one that is running with that many saved.
        A run ends with more than one such status, so take the last once they go quiet, or the next request reads a leftover."""
        return self.page.evaluate("""([m,u])=>new Promise((done,fail)=>{const test=s=>u?s.running&&s.done>=u:!s.running;
            setTimeout(()=>fail(new Error('no settled status')),90000);let quiet;
            navigator.serviceWorker.addEventListener('message',function on(e){
              if(e.data.type!=='offline'||!test(e.data))return;clearTimeout(quiet);
              const end=()=>{navigator.serviceWorker.removeEventListener('message',on);done(e.data);};
              if(u)end();else quiet=setTimeout(end,400);});
            navigator.serviceWorker.controller.postMessage(m);})""", [message, until])

    def state(self):
        return self.ask({"type": "status"})

    def saved_caches(self):
        return self.page.evaluate("""async()=>{const out=[];for(const k of await caches.keys()){
            if(k.startsWith('app-')&&(await (await caches.open(k)).keys()).length)out.push(k)}return out.sort()}""")

    def pack(self, state, kind):
        return next(p for p in state["packs"] if p["kind"] == kind)

    def test_the_test_server_reuses_connections_and_stop_cuts_them(self):
        conn = http.client.HTTPConnection(*self.server.server_address, timeout=10)
        self.addCleanup(conn.close)
        conn.request("GET", "/")
        conn.getresponse().read()
        first = conn.sock
        conn.request("GET", "/")
        conn.getresponse().read()
        self.assertIsNotNone(first)
        self.assertIs(conn.sock, first)  # a new connection per file uses up Windows client ports under load
        self.stop()
        with self.assertRaises((OSError, http.client.HTTPException)):  # "offline" must mean offline
            conn.request("GET", "/")
            conn.getresponse()

    def test_a_new_visitor_downloads_nothing_by_itself(self):
        time.sleep(2)
        self.assertEqual(self.saved_caches(), [])
        state = self.state()
        self.assertEqual(state["done"], 0)
        self.assertGreater(self.pack(state, "library")["bytes"], 10_000)
        self.assertEqual(self.errors, [])

    def test_a_visited_page_opens_offline(self):
        self.page.goto(self.base + RECIPE + "/")
        self.page.wait_for_load_state("load")
        self.page.goto(self.base)
        self.settled()
        self.assertEqual(self.pack(self.state(), "library")["saved"], 1)
        self.stop()
        self.page.goto(self.base + RECIPE + "/")
        self.assertIn("SpoonSpool", self.page.title())

    def test_settings_saves_a_collection_and_removes_only_it(self):
        self.page.goto(self.base + "tools/trimtuck-tools/")
        self.page.goto(self.base)
        self.settled()
        self.page.evaluate("localStorage.setItem('egg-salad-user-notes','synthetic')")
        self.page.locator('[data-omn-panel-target="settings"]:visible').first.click()
        row = self.page.locator('#omnOffline li[data-kind="library"]')
        self.assertRegex(row.inner_text(), r"\d+(\.\d+)? (KB|MB)")
        row.get_by_role("button", name="Save Library for offline").click()
        row.get_by_role("button", name="Remove saved Library").wait_for()
        saved = self.pack(self.state(), "library")
        self.assertEqual(saved["saved"], saved["total"])  # every Library page, and only those
        row.get_by_role("button", name="Remove saved Library").click()
        row.get_by_role("button", name="Save Library for offline").wait_for()
        state = self.state()
        self.assertEqual(self.pack(state, "library")["saved"], 0)
        self.assertEqual(self.pack(state, "tools")["saved"], 1)  # another collection stays
        self.assertEqual(self.page.evaluate("localStorage.getItem('egg-salad-user-notes')"), "synthetic")
        self.assertTrue(self.page.evaluate("caches.keys().then(k=>k.some(n=>n.startsWith('hub-shell-')))"))
        self.assertEqual(self.errors, [])

    def test_cancel_keeps_only_complete_pages_and_a_retry_finishes(self):
        self.server.delay = 0.15
        self.ask({"type": "save", "all": True}, 2)
        state = self.ask({"type": "cancel"})
        self.assertLess(state["done"], state["total"])
        self.assertEqual(len(self.saved_caches()), state["done"])  # nothing half saved
        self.server.delay = 0
        again = self.ask({"type": "save", "all": True})
        self.assertEqual(again["done"], again["total"])

    def test_a_failed_page_is_reported_and_retried(self):
        self.server.broken = ("/library/cook/",)
        state = self.ask({"type": "save", "keys": [RECIPE, "tools/trimtuck-tools"]})
        self.assertEqual((state["done"], state["failed"]), (1, 1))
        self.server.broken = ()
        state = self.ask({"type": "save", "keys": [RECIPE]})
        self.assertEqual((state["done"], state["failed"]), (2, 0))

    def test_no_space_stops_the_run_and_keeps_what_was_saved(self):
        first = self.ask({"type": "save", "keys": ["tools/trimtuck-tools"]})
        used = self.page.evaluate("navigator.storage.estimate().then(e=>e.usage)")
        session = self.page.context.new_cdp_session(self.page)
        session.send("Storage.overrideQuotaForOrigin", {"origin": self.base.rstrip("/"), "quotaSize": int(used) + 300_000})
        state = self.ask({"type": "save", "all": True})
        self.assertTrue(state["quota"], state)
        self.assertGreaterEqual(state["done"], first["done"])
        self.assertLess(state["done"], state["total"])
        self.assertEqual(self.pack(state, "tools")["saved"] >= 1, True)

    def test_an_existing_installation_keeps_its_saved_pages_up_to_date(self):
        self.page.evaluate("""k=>caches.open(k).then(c=>c.put('./library/cook/',new Response('old release')))""",
                           "app-library_cook-v0.0.1-00000000")
        state = self.ask({"type": "precache"})
        self.assertEqual((state["done"], self.pack(state, "library")["saved"]), (1, 1))
        self.assertNotIn("app-library_cook-v0.0.1-00000000", self.saved_caches())

    def visit(self, route):
        self.page.goto(self.base + route + "/")
        self.page.wait_for_load_state("load")
        time.sleep(1)
        self.page.goto(self.base)
        self.settled()

    def cached(self, path, prefix="app-"):
        """The text of the saved copy of one address, or None."""
        return self.page.evaluate("""async([u,p])=>{for(const k of await caches.keys()){if(!k.startsWith(p))continue;
            const r=await (await caches.open(k)).match(u);if(r)return r.text()}return null}""", [self.base + path, prefix])

    def test_saved_needs_every_file(self):
        self.visit(HEAVY)
        self.assertEqual(self.pack(self.state(), "courses")["saved"], 0)
        state = self.ask({"type": "save", "keys": [HEAVY]})
        self.assertEqual(self.pack(state, "courses")["saved"], 1)
        self.assertIsNotNone(self.cached(HEAVY + "/" + SIDECAR))

    def test_refresh_leaves_heavy_files(self):
        self.visit(HEAVY)
        # What the next release finds: the same page under an older cache name, without the sidecar.
        self.page.evaluate("""async()=>{for(const k of await caches.keys()){if(!k.startsWith('app-diagramduel'))continue;
            const from=await caches.open(k),to=await caches.open(k.replace(/-v[^-]+-[^-]+$/,'-v0.0.1-00000000'));
            for(const q of await from.keys())await to.put(q,await from.match(q));await caches.delete(k)}}""")
        self.server.seen.clear()
        self.ask({"type": "precache"})
        self.assertTrue([p for p in self.server.seen if p == "/" + HEAVY + "/"], self.server.seen)
        self.assertEqual([p for p in self.server.seen if SIDECAR in p], [])
        self.assertIsNotNone(self.cached(HEAVY + "/"))

    def test_first_direct_visit_opens_offline(self):
        for route in (HEAVY, RECIPE):
            page = self.browser.new_context().new_page()
            page.goto(self.base + route + "/")
            self.assertTrue(page.evaluate("Promise.race([navigator.serviceWorker.ready.then(()=>true),"
                                          "new Promise(r=>setTimeout(()=>r(false),%d))])" % READY_MS), route + " registers no worker")
            until = time.monotonic() + READY_MS / 1000
            while not page.evaluate("u=>caches.match(u).then(r=>!!r)", self.base + route + "/"):
                self.assertLess(time.monotonic(), until, route + " was not saved by its first visit")
                time.sleep(0.1)
            title = page.title()
            self.server.broken = ("/",)
            page.reload()
            self.assertEqual(page.title(), title)
            self.server.broken = ()

    def test_failed_save_keeps_the_saved_copy(self):
        self.visit(HEAVY)
        before = self.cached(HEAVY + "/")
        self.page.context.service_workers[0].evaluate(
            "()=>{Cache.prototype.put=()=>Promise.reject(new Error('synthetic'))}")
        self.assertEqual(self.ask({"type": "save", "keys": [HEAVY]})["failed"], 1)
        self.assertIsNotNone(before)
        self.assertEqual(self.cached(HEAVY + "/"), before)

    def test_old_worker_refuses_new_bytes(self):
        self.visit(HEAVY)
        page, shell = self.cached(HEAVY + "/"), self.cached("", "hub-shell-")
        self.server.patched = ("/", "/" + HEAVY + "/", "/" + HEAVY + "/" + SIDECAR)
        state = self.ask({"type": "save", "keys": [HEAVY]})  # by save
        self.assertEqual(state["failed"], 1)
        self.visit(HEAVY)  # by navigation, page and shell
        self.assertEqual(self.cached(HEAVY + "/"), page)
        self.assertEqual(self.cached("", "hub-shell-"), shell)
        self.assertIsNone(self.cached(HEAVY + "/" + SIDECAR))

    def test_remove_during_save_stores_nothing(self):
        self.server.delay = 0.6
        self.page.evaluate("k=>navigator.serviceWorker.controller.postMessage({type:'save',keys:[k]})", HEAVY)
        time.sleep(0.2)
        self.ask({"type": "remove", "keys": [HEAVY]})
        time.sleep(2)
        self.assertIsNone(self.cached(HEAVY + "/"))
        self.assertIsNone(self.cached(HEAVY + "/" + SIDECAR))


if __name__ == "__main__":
    unittest.main()
