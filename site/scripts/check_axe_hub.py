"""Quick axe smoke on the built hub (main deploy-fast and PR site job). Uses @axe-core/cli (npx, not shipped).

Run from repo root after build: python site/scripts/check_axe_hub.py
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


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)

    def log_message(self, *a):
        pass


def main():
    idx = os.path.join(ROOT, "index.html")
    if not os.path.isfile(idx):
        print("FAIL no built hub index.html")
        sys.exit(1)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = "http://127.0.0.1:%d/" % srv.server_address[1]
    time.sleep(0.2)
    cmd = [
        "npx",
        "--yes",
        "@axe-core/cli@4.10.2",
        url,
        "--exit",
        "--timeout",
        "60000",
        "--chrome-options=--headless=new --no-sandbox --force-prefers-color-scheme=light",
    ]
    cdp = os.environ.get("CHROMEDRIVER_TEST_PATH", "").strip()
    if cdp and os.path.isfile(cdp):
        cmd.extend(["--chromedriver-path", cdp])
    try:
        r = subprocess.run(
            cmd,
            cwd=HOME,
            capture_output=True,
            text=True,
            timeout=120,
        )
    except (subprocess.TimeoutExpired, FileNotFoundError) as e:
        print("FAIL axe hub smoke: %s" % e)
        sys.exit(1)
    out = (r.stdout + r.stderr)[-2500:]
    if r.returncode != 0:
        print("FAIL axe hub smoke:\n" + out)
        sys.exit(1)
    print("axe hub smoke: OK")
    sys.exit(0)


if __name__ == "__main__":
    main()