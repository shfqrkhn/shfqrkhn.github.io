"""Quick axe smoke on the built hub using Playwright Chromium and pinned axe-core.

Run from repo root after build: python site/scripts/check_axe_hub.py
The paper and charcoal checks run with isolated browser storage.
"""
import base64
import hashlib
import http.server
import io
import os
import sys
import tarfile
import threading
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AXE_URL = "https://registry.npmjs.org/axe-core/-/axe-core-4.14.1.tgz"
AXE_SHA512 = "FHfa+lmNjQZfJz1q8wKqIDwC6DExcHt/pkjNQb09a3NPjCKg2rhu5qb2S4r76ASyFNNtuFooJpZe37OgudVGtQ=="


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)

    def log_message(self, *a):
        pass


def load_axe():
    with urlopen(AXE_URL, timeout=30) as response:
        data = response.read(4 * 1024 * 1024)
    digest = base64.b64encode(hashlib.sha512(data).digest()).decode("ascii")
    if digest != AXE_SHA512:
        raise ValueError("axe-core package integrity check failed")
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        with archive.extractfile("package/axe.min.js") as script:
            return script.read().decode("utf-8")


PANELS = ("today", "apps", "vault", "settings")


def run_axe(browser, url, source, look, color_scheme):
    ok_all = True
    with browser.new_context(color_scheme=color_scheme, viewport={"width": 800, "height": 600}) as context:
        context.add_init_script(
            "localStorage.setItem('hub.prefs.v1', JSON.stringify({schemaVersion: 1, look: %r}));" % look
        )
        page = context.new_page()
        page.goto(url, wait_until="networkidle")
        page.wait_for_function("(look) => document.documentElement.dataset.look === look", arg=look)
        page.evaluate(source)
        for panel in PANELS:
            page.evaluate("(p) => window.omnevumShowPanel(p)", panel)
            violations = page.evaluate("""async () => {
                const { violations } = await axe.run();
                return violations.map(({ id, nodes }) => ({ id, count: nodes.length }));
            }""")
            if violations:
                ok_all = False
                for violation in violations:
                    print(
                        "FAIL axe hub smoke (%s/%s): %s on %d elements"
                        % (look, panel, violation["id"], violation["count"])
                    )
            else:
                print("axe hub smoke (%s/%s): OK" % (look, panel))
    return ok_all


def main():
    idx = os.path.join(ROOT, "index.html")
    if not os.path.isfile(idx):
        print("FAIL no built hub index.html")
        sys.exit(1)
    source = load_axe()
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            url = "http://127.0.0.1:%d/" % server.server_address[1]
            with sync_playwright() as playwright:
                with playwright.chromium.launch() as browser:
                    paper_ok = run_axe(browser, url, source, "paper", "light")
                    charcoal_ok = run_axe(browser, url, source, "charcoal", "dark")
        finally:
            server.shutdown()
    sys.exit(0 if paper_ok and charcoal_ok else 1)


if __name__ == "__main__":
    main()
