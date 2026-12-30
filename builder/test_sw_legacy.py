"""C3: the real worker template across an update whose page download fails. Nothing old is deleted or lost.

A tiny two-release site is served from memory. Chromium only; a secure context comes from 127.0.0.1.
"""
import base64
import hashlib
import http.server
import json
import threading
import unittest
from pathlib import Path

from playwright.sync_api import sync_playwright

TEMPLATE = (Path(__file__).resolve().parent / "sw.template.js").read_text(encoding="utf-8")
PAGE = "apps/demo-page"


http.server.ThreadingHTTPServer.request_queue_size = 128  # why: test_offline_packs.Server

class Site:
    def __init__(self):
        self.files, self.broken = {}, set()

    def release(self, version):
        cache = "app-demo-page-v%s-%s" % (version, "a" * 8 if version == "1.0.0" else "b" * 8)
        files = {"/": "<!doctype html><title>Home</title>home",
                 "/404.html": "<!doctype html><title>Lost</title>lost",
                 "/%s/" % PAGE: "<!doctype html><title>Demo</title>release " + version}
        digests = {"." + path: "sha256-" + base64.b64encode(hashlib.sha256(body.encode()).digest()).decode() for path, body in files.items()}
        pages = {PAGE: {"cache": cache, "start": "./%s/" % PAGE, "digests": digests}}
        worker = (TEMPLATE.replace("@@VERSION@@", version).replace("@@SHELL@@", json.dumps(["./", "./404.html"]))
                  .replace("@@SHELL_DIGESTS@@", json.dumps(digests)).replace("@@PAGES@@", json.dumps(pages)))
        self.files.update(files, **{"/sw.js": worker})
        return cache


class LegacyCaches(unittest.TestCase):
    def setUp(self):
        site = self.site = Site()

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                path = self.path.split("?")[0]
                body = None if path in site.broken else site.files.get(path)
                self.send_response(200 if body is not None else 500)
                kind = "text/javascript" if path.endswith(".js") else "text/html; charset=utf-8"
                self.send_header("Content-Type", kind)
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write((body or "broken").encode())

            def log_message(self, *args):
                pass

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.stop)
        self.base = "http://127.0.0.1:%d/" % self.server.server_address[1]
        pw = sync_playwright().start()
        self.addCleanup(pw.stop)
        browser = pw.chromium.launch()
        self.addCleanup(browser.close)
        self.page = browser.new_page()

    def stop(self):
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            self.server = None

    def ask(self, message, answer):
        """Post a message to the controlling worker and return its last finished reply of the given type.

        A run ends with two identical reports, so the first one seen may be left over from the run before:
        wait until no further reply has arrived for a second.
        """
        return self.page.evaluate("""([m,t])=>new Promise((done,fail)=>{let last,quiet;
            const late=setTimeout(()=>fail(new Error('no reply to '+t)),15000);
            navigator.serviceWorker.addEventListener('message',function on(e){
              if(e.data.type!==t||e.data.running)return;last=e.data;clearTimeout(quiet);
              quiet=setTimeout(()=>{clearTimeout(late);navigator.serviceWorker.removeEventListener('message',on);done(last);},1000);});
            navigator.serviceWorker.controller.postMessage(m);})""", [message, answer])

    def install_first_release(self):
        old = self.site.release("1.0.0")
        self.page.goto(self.base)
        self.page.evaluate("()=>Promise.race([navigator.serviceWorker.register('./sw.js').then(()=>navigator.serviceWorker.ready),"
                           "new Promise((_,fail)=>setTimeout(()=>fail(new Error('service worker not ready')),60000))])")
        self.page.reload()
        self.ask({"type": "save", "all": True}, "offline")
        return old

    def update_with_failed_page(self):
        new = self.site.release("2.0.0")
        self.site.broken.add("/%s/" % PAGE)
        self.page.evaluate("""()=>new Promise((done,fail)=>{const late=setTimeout(()=>fail(new Error('controllerchange never fired')),60000);
            navigator.serviceWorker.addEventListener('controllerchange',()=>{clearTimeout(late);done();},{once:true});
            navigator.serviceWorker.getRegistration().then(async r=>{await r.update();
              const go=w=>{if(w.state==='installed')w.postMessage({type:'activate-now'});else w.addEventListener('statechange',()=>go(w),{once:true});};
              go(r.waiting||r.installing);});})""")
        state = self.ask({"type": "precache"}, "offline")
        self.assertEqual((state["done"], state["failed"]), (0, 1))
        return new

    def test_old_launch_works_offline_after_a_failed_candidate(self):
        self.install_first_release()
        self.update_with_failed_page()
        self.stop()
        self.page.goto(self.base + PAGE + "/")
        self.assertIn("release 1.0.0", self.page.content())

    def test_inventory_lists_old_caches_and_deletes_nothing(self):
        old = self.install_first_release()
        new = self.update_with_failed_page()
        self.page.evaluate("()=>caches.open('app-gone-page-v0.1.0-cccccccc').then(c=>c.put('./gone/',new Response('x')))")
        before = self.page.evaluate("()=>caches.keys()")
        found = {row["name"]: row for row in self.ask({"type": "legacy-caches"}, "legacy-caches")["caches"]}
        self.assertEqual(found[old], {"name": old, "current": new, "entries": 1})
        self.assertEqual(found["app-gone-page-v0.1.0-cccccccc"]["current"], None)
        self.assertNotIn(new, found)
        self.assertEqual(self.page.evaluate("()=>caches.keys()"), before)

    def test_a_good_download_still_replaces_the_old_copy(self):
        old = self.install_first_release()
        self.update_with_failed_page()
        self.site.broken.clear()
        self.assertEqual(self.ask({"type": "precache"}, "offline")["done"], 1)
        self.assertNotIn(old, self.page.evaluate("()=>caches.keys()"))
        self.stop()
        self.page.goto(self.base + PAGE + "/")
        self.assertIn("release 2.0.0", self.page.content())


if __name__ == "__main__":
    unittest.main()
