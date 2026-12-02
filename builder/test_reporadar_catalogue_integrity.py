#!/usr/bin/env python3
"""RepoRadar catalogue source integrity (embedded data, versions, CSP pin)."""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REG = json.load(open(os.path.join(ROOT, "builder", "registry.json"), encoding="utf-8"))


def fail(msg: str) -> int:
    print("FAIL catalogue integrity: %s" % msg)
    return 1


def catalogue_paths() -> list[str]:
    row = next((p for p in REG["pages"] if p.get("id") == "repo-radar"), None)
    if not row:
        return []
    import glob as globmod

    pat = row["source"].replace("/", os.sep)
    return sorted(globmod.glob(os.path.join(ROOT, "sources", pat)))


def extract_omni(html: str) -> dict:
    m = re.search(r'<script id="omniData" type="application/json">(.*?)</script>', html, re.S)
    if not m:
        raise ValueError("missing omniData")
    return json.loads(m.group(1))


def inline_script_bytes(html: str) -> bytes:
    m = re.search(r"<script>\(\(\)=>", html)
    if not m:
        raise ValueError("missing inline script")
    start = m.start() + len("<script>")
    end = html.find("</script>", start)
    body = html[start:end]
    return body.replace("\r\n", "\n").encode("utf-8")


def csp_script_hashes(html: str) -> list[str]:
    m = re.search(r'Content-Security-Policy"\s+content="([^"]*)"', html, re.I)
    if not m:
        return []
    for part in m.group(1).split(";"):
        part = part.strip()
        if part.lower().startswith("script-src "):
            return [t for t in part.split()[1:] if t.startswith("'sha256-")]
    return []


def edge_bookmark_hrefs(html: str) -> list[str]:
    start = html.find('id="edgeBookmarks"')
    if start < 0:
        return []
    end = html.find("</div>", html.find("</DL>", start))
    if end < 0:
        end = html.find('<script id="omniData"', start)
    chunk = html[start:end]
    return re.findall(r"<a[^>]+href=\"([^\"]+)\"", chunk, re.I)


def check_data(data: dict, html: str) -> list[str]:
    errs = []
    ver = data.get("artifact_version")
    if not ver:
        errs.append("artifact_version missing")
    repos = data.get("repositories") or []
    ids = [str(r.get("id", r.get("slug", ""))).lower() for r in repos if isinstance(r, dict)]
    if len(ids) != len(set(ids)):
        dup = sorted({i for i in ids if ids.count(i) > 1})[:3]
        errs.append("duplicate repository ids: %s" % ", ".join(dup))
    urls = edge_bookmark_hrefs(html)
    counts = data.get("counts") or {}
    if len(repos) != 592:
        errs.append("repositories length %d != 592" % len(repos))
    if counts.get("final_import_urls") != 612:
        errs.append("counts.final_import_urls %s != 612" % counts.get("final_import_urls"))
    if len(urls) != 612:
        errs.append("edgeBookmarks anchor count %d != 612" % len(urls))
    if len(set(urls)) != 611:
        errs.append("distinct bookmark destinations %d != 611" % len(set(urls)))
    return errs


def check_chrome(html: str, ver: str) -> list[str]:
    errs = []
    if ver and ver not in html:
        errs.append("artifact_version %s not echoed in page chrome" % ver)
    m = re.search(r'name="catalogue-version"\s+content="([^"]+)"', html)
    if m and ver and m.group(1) != ver:
        errs.append("catalogue-version meta mismatch")
    if ver and ("v%s" % ver) not in html and ("v" + ver) not in html:
        errs.append("title/footer version marker missing")
    pins = csp_script_hashes(html)
    if not pins:
        errs.append("script-src sha256 pin missing")
    else:
        digest = base64.b64encode(hashlib.sha256(inline_script_bytes(html)).digest()).decode()
        want = "'sha256-%s'" % digest
        if want not in pins:
            errs.append("CSP script hash mismatch")
    return errs


def check_version_coherence(html: str, data: dict) -> list[str]:
    ver = data.get("artifact_version")
    m = re.search(r'name="catalogue-version"\s+content="([^"]+)"', html)
    if m and ver and m.group(1) != ver:
        return ["embedded data version != catalogue-version meta"]
    return []


def validate_file(path: str) -> list[str]:
    html = open(path, encoding="utf-8").read()
    try:
        data = extract_omni(html)
    except (ValueError, json.JSONDecodeError) as e:
        return [str(e)]
    ver = data.get("artifact_version", "")
    return check_data(data, html) + check_version_coherence(html, data) + check_chrome(html, ver)


def plant_should_fail(data: dict, html: str) -> bool:
    return bool(check_data(data, html))


def main() -> int:
    paths = catalogue_paths()
    if not paths:
        print("test_reporadar_catalogue_integrity: SKIP (no catalogue source)")
        return 0
    if len(paths) != 1:
        return fail("expected exactly one catalogue file, got %d: %s" % (len(paths), paths))
    path = paths[-1]
    errs = validate_file(path)
    if errs:
        return fail("; ".join(errs))

    html = open(path, encoding="utf-8").read()
    base = extract_omni(html)
    plants = []

    dup = json.loads(json.dumps(base))
    dup["repositories"] = list(dup["repositories"]) + [dup["repositories"][0]]
    if not plant_should_fail(dup, html):
        plants.append("duplicate id")

    stale = json.loads(json.dumps(base))
    stale["repositories"] = stale["repositories"][:-1]
    if not plant_should_fail(stale, html):
        plants.append("stale counter")

    if not check_version_coherence(html, {**base, "artifact_version": "0.0.1"}):
        plants.append("wrong version coherence")

    if plants:
        return fail("red fixtures did not fail: %s" % ", ".join(plants))

    print("test_reporadar_catalogue_integrity: OK (%s)" % os.path.basename(path))
    return 0


if __name__ == "__main__":
    sys.exit(main())