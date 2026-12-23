"""Browser helpers shared by the built-page tests: an offline page, or one served from a fake origin. Synthetic data."""
import json
import os
import time
import unittest
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

SITE = Path(__file__).resolve().parents[1] / "site"
ORIGIN = "http://127.0.0.1:8127"


def serve(route):
    """The bare platform scripts at ORIGIN, nothing else."""
    url = urlsplit(route.request.url)
    if url.scheme + "://" + url.netloc != ORIGIN:
        return route.abort()
    if url.path == "/":
        return route.fulfill(content_type="text/html", body='<script src="scripts/rebuild/reset.js"></script>')
    if url.path not in ("/scripts/rebuild/" + name for name in
                         ("vault.js", "reset.js", "storage-map.json", "app-manifests.json")):
        return route.abort()
    route.fulfill(path=SITE / "scripts/rebuild" / Path(url.path).name)


class OfflineFiles(unittest.TestCase):
    def wait(self, page, condition):
        timeout = time.monotonic() + 6
        while not page.evaluate(condition):
            if time.monotonic() > timeout:
                self.fail(condition + " / " + page.locator("body").inner_text()[:180])
            page.wait_for_timeout(50)

    def setUp(self):
        pw = sync_playwright().start()
        self.addCleanup(pw.stop)
        self.browser = pw.chromium.launch()
        self.addCleanup(self.browser.close)

    def keep(self, page):
        """With PHASE0_KEEP=<folder>, save every file the page under test downloads."""
        folder = os.environ.get("PHASE0_KEEP")
        if folder:
            test = self.id().rsplit(".", 1)[-1].removeprefix("test_")
            page.on("download", lambda d: d.save_as(Path(folder) / (test + "--" + d.suggested_filename)))

    def open(self, name):
        return self.open_route("apps/" + name)

    def open_route(self, name):
        ctx = self.browser.new_context(offline=True, accept_downloads=True)
        ctx.route("http**", lambda route: route.abort())
        page = ctx.new_page()
        self.keep(page)
        page.set_default_timeout(6500)
        page.goto((SITE / name / "index.html").as_uri())
        return page

    def download(self, page, selector):
        with page.expect_download() as download:
            page.eval_on_selector(selector, "el=>el.click()")
        return json.loads(download.value.path().read_text("utf-8-sig"))

    def fixture(self, name):
        path = Path(__file__).parent / "fixtures" / (name + ".json")
        return json.loads(path.read_text("utf8"))

    def upload(self, data):
        return {"name": "synthetic.json", "mimeType": "application/json",
                "buffer": json.dumps(data).encode("utf8")}

    def tab(self, hub=False, beside=None):
        """A page in a new profile, or with beside another tab of that page's profile."""
        def handle(route):
            parsed = urlsplit(route.request.url)
            if parsed.path == "/" and not hub:
                return serve(route)
            path = (SITE / parsed.path.lstrip("/")).resolve()
            if path.is_dir():
                path /= "index.html"
            if (parsed.scheme + "://" + parsed.netloc != ORIGIN or
                    not path.is_relative_to(SITE) or not path.is_file()):
                return route.abort()
            route.fulfill(path=path)

        context = beside.context if beside else self.browser.new_context(service_workers="block")
        p = context.new_page()
        self.keep(p)
        p.route("**/*", handle)
        p.set_default_timeout(6000)
        p.goto(ORIGIN + "/")
        return p
