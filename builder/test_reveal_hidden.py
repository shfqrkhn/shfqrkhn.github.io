"""Reveal UI: listed controls must ship with the hidden attribute and stay offscreen on first paint."""
import argparse
import contextlib
import glob
import json
import os
import re
import socket
import subprocess
import sys
import time


@contextlib.contextmanager
def _serve_page(html_path, port):
    root = os.path.dirname(os.path.abspath(html_path))
    name = os.path.basename(html_path)
    proc = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"],
        cwd=root,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    for _ in range(60):
        with contextlib.suppress(OSError):
            socket.create_connection(("127.0.0.1", port), 0.2).close()
            break
        time.sleep(0.1)
    try:
        yield "http://127.0.0.1:%d/%s" % (port, name)
    finally:
        proc.terminate()
        proc.wait()


sys.dont_write_bytecode = True
OM = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, OM)
from paths import OUT, APPS_DIR

REVEAL = (
    {
        "registry_id": "slysolve",
        "source_glob": "APPS-GAME-SlySolve*.html",
        "hidden_ids": ("demo-banner", "exit-demo", "clues", "pencil"),
    },
    {
        "registry_id": "playlistprof-youtube-channels",
        "source_glob": "APPS-GUID-PlaylistProf*.html",
        "hidden_ids": ("demo-banner", "exit-demo", "study-player-wrap", "network-terms"),
        "demo_hide_id": "try-demo",
    },
    {
        "registry_id": "riffready-music-practice",
        "source_glob": "APPS-*-RiffReady*.html",
        "hidden_ids": ("rr-demo-strip", "audio-hint", "panel-tools"),
    },
    {
        "registry_id": "intelinsight",
        "source_glob": "APPS-TOOL-IntelInsight*.html",
        "hidden_ids": ("demo-banner", "exit-demo", "panel-case", "panel-academy", "tool-out"),
    },
)

_ID_TAG = re.compile(
    r"<([a-zA-Z][\w:-]*)"
    r"(?P<attrs>[^>]*?)"
    r"\bid\s*=\s*(?P<q>['\"]?)(?P<id>[\w-]+)(?P=q)"
    r"[^>]*>",
    re.DOTALL,
)
_HIDDEN_RULE = re.compile(r"(?<![.\w-])\[hidden\]\s*\{[^}]*display\s*:\s*none", re.I)


def _reg_ids():
    reg = json.load(open(os.path.join(OM, "registry.json"), encoding="utf-8"))["pages"]
    return {p["id"]: p for p in reg}


def _find_source(pattern):
    hits = sorted(glob.glob(os.path.join(APPS_DIR, pattern)))
    return hits[-1] if hits else None


def _slug_for(reg_id, pages):
    for p in pages.values():
        if p["id"] == reg_id:
            return p.get("slug")
    return None


def _built_page(reg_id, pages):
    p = pages.get(reg_id)
    if not p:
        return None
    kind = p.get("kind") or "apps"
    slug = p.get("slug")
    if not slug:
        return None
    return os.path.join(OUT, kind, slug, "index.html")


def _tag_has_hidden(tag):
    return re.search(r"(?<![\w:-])hidden(?=[\s=>/])", tag) is not None


def check_markup(html, hidden_ids, label):
    fails = []
    if not _HIDDEN_RULE.search(html):
        fails.append("%s: missing [hidden]{display:none} rule" % label)
    if label == "playlistprof-youtube-channels" and "button[hidden]" not in html and "!important" not in html.split("[hidden]", 1)[-1][:60]:
        fails.append("%s: buttons need [hidden]{display:none!important}" % label)
    tags = {}
    for m in _ID_TAG.finditer(html):
        tags[m.group("id")] = m.group(0)
    for eid in hidden_ids:
        tag = tags.get(eid)
        if not tag:
            fails.append("%s: #%s not found in markup" % (label, eid))
            continue
        if not _tag_has_hidden(tag):
            fails.append("%s: #%s must start with the hidden attribute" % (label, eid))
    return fails


def check_demo_hides_try_demo(url, demo_id, label):
    from playwright.sync_api import sync_playwright

    fails = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto(url, wait_until="domcontentloaded", timeout=120000)
        page.evaluate("localStorage.removeItem('omn.demo.active.v1')")
        page.reload(wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        before = page.evaluate(
            """(id) => {
                const el = document.getElementById(id);
                if (!el) return { ok: false, why: 'missing' };
                const r = el.getBoundingClientRect();
                return { hidden: !!el.hidden, painted: r.width > 0.5 && r.height > 0.5 };
            }""",
            demo_id,
        )
        if before.get("hidden"):
            fails.append("%s: #%s must be visible before demo" % (label, demo_id))
        try_btn = page.locator("#try-demo")
        if try_btn.count():
            try_btn.click()
            page.wait_for_timeout(500)
        row = page.evaluate(
            """(id) => {
                const el = document.getElementById(id);
                if (!el) return { ok: false, why: 'missing' };
                const r = el.getBoundingClientRect();
                const hidden = !!el.hidden;
                const painted = r.width > 0.5 && r.height > 0.5;
                return { ok: hidden && !painted, hidden, painted, w: r.width, h: r.height };
            }""",
            demo_id,
        )
        browser.close()
    sw_noise = ("ServiceWorker", "Content Security Policy")
    errs = [e for e in errs if not any(n in e for n in sw_noise)]
    if errs:
        fails.append("%s: page errors: %s" % (label, "; ".join(errs[:3])))
    if not row.get("ok"):
        fails.append(
            "%s: #%s during demo hidden=%s painted=%sx%s"
            % (label, demo_id, row.get("hidden"), row.get("w"), row.get("h"))
        )
    return fails


def check_paint(url, hidden_ids, label):
    from playwright.sync_api import sync_playwright

    fails = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto(url, wait_until="domcontentloaded", timeout=120000)
        page.wait_for_timeout(400)
        rows = page.evaluate(
            """(ids) => ids.map((id) => {
                const el = document.getElementById(id);
                if (!el) return { id, ok: false, why: 'missing' };
                const r = el.getBoundingClientRect();
                const hidden = !!el.hidden;
                const painted = r.width > 0.5 && r.height > 0.5;
                return { id, ok: hidden && !painted, hidden, painted, w: r.width, h: r.height };
            })""",
            list(hidden_ids),
        )
        browser.close()
    sw_noise = ("ServiceWorker", "Content Security Policy")
    errs = [e for e in errs if not any(n in e for n in sw_noise)]
    if errs:
        fails.append("%s: page errors: %s" % (label, "; ".join(errs[:3])))
    for row in rows:
        if not row.get("ok"):
            fails.append(
                "%s: #%s hidden=%s painted=%sx%s"
                % (label, row["id"], row.get("hidden"), row.get("w"), row.get("h"))
            )
    return fails


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--paint", action="store_true", help="Playwright first-paint check (built page)")
    ap.add_argument("--demo", action="store_true", help="Playwright demo session hide check (requires --paint)")
    args = ap.parse_args()
    pages = _reg_ids()
    all_fails = []
    skipped = []
    tested = []
    for spec in REVEAL:
        rid = spec["registry_id"]
        if rid not in pages or pages[rid].get("archived"):
            skipped.append(rid)
            continue
        src = _find_source(spec["source_glob"])
        if not src:
            all_fails.append("%s: no source page %s" % (rid, spec["source_glob"]))
            continue
        html = open(src, encoding="utf-8", newline="").read()
        tag_ids = {m.group("id") for m in _ID_TAG.finditer(html)}
        if not all(eid in tag_ids for eid in spec["hidden_ids"]):
            skipped.append(rid + " (reveal UI not on this branch)")
            continue
        if not _HIDDEN_RULE.search(html):
            skipped.append(rid + " (no reveal hidden rule)")
            continue
        tested.append(rid)
        label = rid
        all_fails.extend(check_markup(html, spec["hidden_ids"], label))
        if args.paint:
            built = _built_page(rid, pages)
            if not built or not os.path.isfile(built):
                all_fails.append("%s: built page missing at %s" % (label, built))
            else:
                port = 8840 + len(tested)
                with _serve_page(built, port) as url:
                    all_fails.extend(check_paint(url, spec["hidden_ids"], label))
                    if args.demo and spec.get("demo_hide_id"):
                        all_fails.extend(check_demo_hides_try_demo(url, spec["demo_hide_id"], label))
    if skipped:
        print("skip (not in registry): " + ", ".join(skipped))
    if all_fails:
        print("reveal-hidden FAILED:")
        for line in all_fails:
            print(" ", line)
        return 1
    extra = []
    if args.paint:
        extra.append("paint")
    if args.demo:
        extra.append("demo")
    print("reveal-hidden ok (%s)%s" % (", ".join(tested), (" + " + ",".join(extra)) if extra else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
