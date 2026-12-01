"""Capture hub and app screenshots for anti-slop audit PRs. Requires Playwright + built site/.
Run: python3 builder/build.py && python3 converge/audit_screenshots.py --group archived"""
from __future__ import annotations

import argparse
import json
import os
import re
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
OUT = os.environ.get(
    "AUDIT_SHOTS_DIR",
    os.path.join(ROOT, "converge", "audit-shots"),
)

GROUPS = {
    "archived": None,
    "health-habits": ("health", "food"),
    "home-gear": ("home", "money", "games"),
    "ai-tools": ("ai",),
    "learning": ("learning",),
}

VIEWS = (
    ("mobile", {"width": 375, "height": 812}),
    ("desktop", {"width": 1280, "height": 800}),
)


def _registry_pages():
    return json.load(open(os.path.join(ROOT, "builder", "registry.json"), encoding="utf-8"))[
        "pages"
    ]


def hub_ids(topics):
    ids = []
    for p in _registry_pages():
        if p.get("archived") or p.get("private"):
            continue
        if p.get("topic") in topics:
            ids.append(p["id"])
    return sorted(ids)


def archived_ids():
    return sorted(p["id"] for p in _registry_pages() if p.get("archived"))


def paths_from_hub():
    html = open(os.path.join(SITE, "index.html"), encoding="utf-8").read()
    m = re.search(r'id="catalogData">(.*?)</script>', html, re.S)
    if not m:
        return {}
    raw = m.group(1).replace("<" + chr(92) + "/", "</")
    cat = json.loads(raw)
    out = {}
    for a in cat["apps"]:
        if a.get("form") == "remote":
            continue
        out[a["id"]] = a["address"].lstrip("./")
    return out


def archive_paths():
    out = {}
    for p in _registry_pages():
        if not p.get("archived"):
            continue
        slug = p.get("slug")
        kind = p.get("kind") or "apps"
        if not slug:
            continue
        rel = "%s/%s/index.html" % (kind, slug)
        if os.path.isfile(os.path.join(SITE, rel)):
            out[p["id"]] = rel
    return out


def serve():
    class H(SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=SITE, **k)

        def log_message(self, *a):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, "http://127.0.0.1:%d/" % srv.server_address[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", required=True, choices=GROUPS)
    ap.add_argument("--hub", action="store_true", help="Also capture hub (use once, health PR)")
    ap.add_argument("--ids", nargs="*", help="Only these hub ids (default: all in group)")
    args = ap.parse_args()
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("SKIP: install playwright", file=__import__("sys").stderr)
        raise SystemExit(0)

    topics = GROUPS[args.group]
    if topics is None:
        ids = args.ids if args.ids else archived_ids()
        by_id = archive_paths()
    else:
        ids = args.ids if args.ids else hub_ids(topics)
        by_id = paths_from_hub()

    targets = [("hub", "index.html")] if args.hub else []
    for pid in ids:
        if pid not in by_id:
            print("SKIP missing path:", pid, file=__import__("sys").stderr)
            continue
        targets.append((pid, by_id[pid]))

    os.makedirs(OUT, exist_ok=True)
    srv, base = serve()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            for pid, rel in targets:
                url = base + rel
                for label, vp in VIEWS:
                    page = browser.new_page(viewport=vp)
                    page.goto(url, wait_until="networkidle", timeout=120_000)
                    out = os.path.join(OUT, "%s-%s.png" % (pid, label))
                    page.screenshot(path=out, full_page=True)
                    page.close()
                    print("wrote", out)
            browser.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    main()