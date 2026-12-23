"""Playwright: app-frame-boot loads under script-src 'self' only (no inline frame code)."""
import http.server
import json
import os
import socket
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SCRIPT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _SCRIPT)

FIXTURE_HTML = (
    '<!doctype html><html lang="en" data-omnevum-app="fixture-app">'
    '<head><meta charset="utf-8">'
    '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; '
    "script-src 'self'; style-src 'self'\">"
    '<title>frame csp</title>'
    "</head><body><button id=\"factory-reset\" type=\"button\">Reset</button>"
    '<script src="/scripts/rebuild/app-frame-boot.js"></script>'
    "</body></html>"
)


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)

    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path == "/fixture-frame-csp.html":
            body = FIXTURE_HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        return super().do_GET()


def main():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("SKIP app_frame_csp browser test (Playwright not installed)")
        return

    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    httpd = http.server.HTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d" % port

    csp_errors = []

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.on(
            "console",
            lambda m: csp_errors.append(m.text)
            if "Content Security Policy" in m.text or "Refused to" in m.text
            else None,
        )
        page.goto(base + "/fixture-frame-csp.html", wait_until="networkidle", timeout=20000)
        page.wait_for_function(
            "() => typeof window.OmnevumReset !== 'undefined'",
            timeout=15000,
        )
        has_reset = page.evaluate("() => typeof window.OmnevumReset !== 'undefined'")
        browser.close()
    httpd.shutdown()

    if csp_errors:
        print("FAIL CSP console: " + " | ".join(csp_errors[:8]))
        sys.exit(1)
    if not has_reset:
        print("FAIL OmnevumReset not defined under script-src self")
        sys.exit(1)
    print("test_app_frame_csp_browser: OK")


if __name__ == "__main__":
    main()