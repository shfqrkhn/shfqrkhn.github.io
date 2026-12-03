"""Quick axe smoke on the built hub (main deploy-fast and PR site job). Uses @axe-core/cli (npx, not shipped).

Run from repo root after build: python site/scripts/check_axe_hub.py
Waits for hub vault prefetch (load-delay) then audits paper (light) and charcoal (dark) first paint.
Exit 0 on pass, 1 on violations or tooling failure.
"""
import http.server
import os
import subprocess
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.path.dirname(ROOT)
LOAD_DELAY_MS = "500"
AXE_PKG = "@axe-core/cli@4.10.2"
CHROME_LIGHT = (
    "--headless=new --no-sandbox --force-prefers-color-scheme=light "
    "--blink-settings=preferredColorScheme=0"
)
CHROME_DARK = (
    "--headless=new --no-sandbox --force-prefers-color-scheme=dark "
    "--blink-settings=preferredColorScheme=1"
)


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)

    def log_message(self, *a):
        pass

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path in ("/axe-charcoal", "/axe-charcoal/"):
            idx = os.path.join(ROOT, "index.html")
            try:
                body = open(idx, encoding="utf-8").read()
            except OSError:
                self.send_error(404)
                return
            body = body.replace('data-look="paper"', 'data-look="charcoal"', 1)
            body = body.replace('<meta name="color-scheme" content="light">', '<meta name="color-scheme" content="dark">', 1)
            data = body.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        super().do_GET()


def run_axe(url, chrome_options, label):
    cmd = [
        "npx",
        "--yes",
        AXE_PKG,
        url,
        "--exit",
        "--timeout",
        "60000",
        "--load-delay",
        LOAD_DELAY_MS,
        "--chrome-options=" + chrome_options,
    ]
    cdp = os.environ.get("CHROMEDRIVER_TEST_PATH", "").strip()
    if cdp and os.path.isfile(cdp):
        cmd.extend(["--chromedriver-path", cdp])
    try:
        r = subprocess.run(cmd, cwd=HOME, capture_output=True, text=True, timeout=120)
    except (subprocess.TimeoutExpired, FileNotFoundError) as e:
        print("FAIL axe hub smoke (%s): %s" % (label, e))
        return False
    if r.returncode != 0:
        out = (r.stdout + r.stderr)[-2500:]
        print("FAIL axe hub smoke (%s):\n" % label + out)
        return False
    print("axe hub smoke (%s): OK" % label)
    return True


def main():
    idx = os.path.join(ROOT, "index.html")
    if not os.path.isfile(idx):
        print("FAIL no built hub index.html")
        sys.exit(1)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d" % srv.server_address[1]
    time.sleep(0.2)
    ok = run_axe(base + "/", CHROME_LIGHT, "paper-light")
    ok = run_axe(base + "/axe-charcoal/", CHROME_DARK, "charcoal-dark") and ok
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()