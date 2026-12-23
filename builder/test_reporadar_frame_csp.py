#!/usr/bin/env python3
"""RepoRadar: frame injection must not be CSP-blocked (#49 big-app boot chain)."""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import sys

OM = os.environ.get("OMNEVUM_BUILDER") or os.path.dirname(os.path.abspath(__file__))
if OM not in sys.path:
    sys.path.insert(0, OM)
from paths import OUT, V  # noqa: E402

BOOT_CHAIN = (
    "vault.js",
    "reset.js",
    "reset-ui.js",
    "demo-mode.js",
    "app-frame.js",
)


def fail(msg: str) -> int:
    print("FAIL reporadar frame csp: %s" % msg)
    return 1


def csp_value(html: str, directive: str) -> str | None:
    m = re.search(
        r'http-equiv="Content-Security-Policy"\s+content="([^"]*)"',
        html,
        re.I,
    )
    if not m:
        return None
    for part in m.group(1).split(";"):
        part = part.strip()
        if part.lower().startswith(directive.lower() + " "):
            return part[len(directive) + 1 :].strip()
    return None


def sha256_csp(data: bytes) -> str:
    dig = base64.b64encode(hashlib.sha256(data).digest()).decode()
    return "'sha256-%s'" % dig


def allows_src(directive: str, url: str, file_bytes: bytes | None) -> bool:
    tokens = directive.split()
    if "'none'" in tokens and len(tokens) == 1:
        return False
    if "'self'" in tokens:
        return True
    if file_bytes is not None:
        pin = sha256_csp(file_bytes)
        if pin in tokens:
            return True
    return False


def resolve_site_path(page_path: str, src: str) -> str | None:
    if src.startswith("http:") or src.startswith("https:") or src.startswith("//"):
        return None
    base = os.path.dirname(page_path)
    return os.path.normpath(os.path.join(base, src))


def registry_row():
    reg_path = os.path.join(OM, "registry.json")
    if not os.path.isfile(reg_path):
        return None
    reg = json.load(open(reg_path, encoding="utf-8"))
    return next(
        (p for p in reg.get("pages", []) if p.get("id") in ("repo-radar", "sourcesifter-github-catalogue")),
        None,
    )


def check_source_catalogue() -> int:
    row = registry_row()
    if not row:
        print("test_reporadar_frame_csp: SKIP (catalogue app not in registry)")
        return 0
    import glob as globmod

    hits = sorted(globmod.glob(os.path.join(V, row["source"].replace("/", os.sep))))
    if not hits:
        print("test_reporadar_frame_csp: SKIP (no catalogue source)")
        return 0
    html = open(hits[-1], encoding="utf-8").read()
    script = csp_value(html, "script-src")
    style = csp_value(html, "style-src")
    worker = csp_value(html, "worker-src")
    if not script or "'self'" not in script.split():
        return fail("catalogue script-src must include 'self' for #49 frame scripts (or build-time sha256 pins)")
    if not style or "'self'" not in style.split():
        return fail("catalogue style-src must include 'self' for app-frame.css")
    if not worker or "'self'" not in worker.split():
        return fail("catalogue worker-src must include 'self' for hub worker registration")
    print("test_reporadar_frame_csp: OK (source CSP ready for #49 injection)")
    return 0


def check_built_page() -> int:
    row = registry_row()
    if not row:
        print("test_reporadar_frame_csp: SKIP (catalogue app not in registry)")
        return 0
    page_path = os.path.join(OUT, row["kind"], row["slug"], "index.html")
    if not os.path.isfile(page_path):
        print("test_reporadar_frame_csp: SKIP (no built page)")
        return 0
    html = open(page_path, encoding="utf-8").read()
    if "app-frame-boot.js" not in html and "app-frame.js" not in html:
        print("test_reporadar_frame_csp: SKIP (frame scripts not injected; #49 not on build)")
        return 0
    script = csp_value(html, "script-src")
    style = csp_value(html, "style-src")
    if not script:
        return fail("built page missing script-src CSP")
    scripts = re.findall(r'<script[^>]+src="([^"]+)"', html, re.I)
    blocked = []
    for src in scripts:
        path = resolve_site_path(page_path, src)
        if not path or not os.path.isfile(path):
            continue
        data = open(path, "rb").read()
        if not allows_src(script, src, data):
            blocked.append(src)
    if "app-frame-boot.js" in html:
        boot = next((s for s in scripts if s.endswith("app-frame-boot.js")), None)
        if boot:
            boot_path = resolve_site_path(page_path, boot)
            if boot_path:
                base = boot_path.rsplit("/", 1)[0] + "/"
                for name in BOOT_CHAIN:
                    chain_path = os.path.join(base, name)
                    if os.path.isfile(chain_path):
                        data = open(chain_path, "rb").read()
                        if not allows_src(script, base + name, data):
                            blocked.append("boot-chain:" + name)
    if style:
        if "'self'" not in style.split() and "app-frame-boot.js" in html:
            return fail("style-src blocks app-frame.css (need 'self' or hash)")
    if blocked:
        return fail("CSP blocks injected scripts: %s" % ", ".join(blocked))
    print("test_reporadar_frame_csp: OK (built page, %d script tags)" % len(scripts))
    return 0


def main() -> int:
    row = registry_row()
    if row and os.path.isdir(OUT) and os.path.isfile(
        os.path.join(OUT, row["kind"], row["slug"], "index.html")
    ):
        return check_built_page()
    return check_source_catalogue()


if __name__ == "__main__":
    sys.exit(main())