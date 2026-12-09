#!/usr/bin/env python3
"""RepoRadar catalogue source integrity (embedded data, versions, CSP pin)."""
from __future__ import annotations

import base64
from collections import Counter
import glob
import hashlib
from html import unescape
import json
import os
import re
import sys

from paths import OM, V


def fail(msg: str) -> int:
    print("FAIL catalogue integrity: %s" % msg)
    return 1


def catalogue_paths() -> list[str] | None:
    with open(os.path.join(OM, "registry.json"), encoding="utf-8") as registry:
        pages = json.load(registry)["pages"]
    row = next((p for p in pages if p.get("id") in ("sourcesifter-github-catalogue", "repo-radar")), None)
    if row is None:
        return None
    return sorted(glob.glob(os.path.join(V, row["source"])))


def extract_omni(html: str) -> dict:
    m = re.search(r'<script id="omniData" type="application/json">(.*?)</script>', html, re.S)
    if not m:
        raise ValueError("missing omniData")
    return json.loads(m.group(1))


def inline_script_bytes(html: str) -> bytes:
    m = re.search(r"<script>(\(\(\)=>.*?)</script>", html, re.S)
    if not m:
        raise ValueError("missing inline script")
    return m.group(1).replace("\r\n", "\n").encode("utf-8")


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
    match = re.search(r'<div id="edgeBookmarks"[^>]*>(.*?)</div>', html, re.S)
    if not match:
        return []
    return [unescape(url) for url in re.findall(r'<a[^>]+href="([^"]+)"', match.group(1), re.I)]


def check_data(data: dict, html: str) -> list[str]:
    errs = []
    ver = data.get("artifact_version")
    if not ver:
        errs.append("artifact_version missing")
    repos = data.get("repositories") or []
    ids = [r.get("id") for r in repos if isinstance(r, dict)]
    if len(ids) != len(repos) or any(not isinstance(repo_id, str) or not repo_id for repo_id in ids):
        return ["repository identity missing"]
    dup = sorted(repo_id for repo_id, count in Counter(repo_id.lower() for repo_id in ids).items() if count > 1)
    if dup:
        errs.append("duplicate repository ids: %s" % ", ".join(dup[:3]))
    urls = edge_bookmark_hrefs(html)
    counts = data.get("counts") or {}
    if len(repos) != counts.get("unique_repositories"):
        errs.append("repository count does not match embedded metadata")
    if not urls or len(urls) != counts.get("final_import_urls"):
        errs.append("bookmark count does not match embedded metadata")
    if ver == "4.5.1" and (len(repos), len(urls), len(set(urls))) != (592, 612, 611):
        errs.append("v4.5.1 counts do not match the known catalogue")
    return errs


def check_chrome(html: str, ver: str) -> list[str]:
    errs = []
    title = re.search(r"<title>(.*?)</title>", html, re.S)
    footer = re.search(r"<footer\b[^>]*>(.*?)</footer>", html, re.S)
    if not title or not footer or any(f"v{ver}" not in item.group(1) for item in (title, footer)):
        errs.append("title or footer version does not match embedded metadata")
    pins = csp_script_hashes(html)
    if not pins:
        errs.append("script-src sha256 pin missing")
    else:
        try:
            script = inline_script_bytes(html)
        except ValueError as exc:
            return errs + [str(exc)]
        digest = base64.b64encode(hashlib.sha256(script).digest()).decode()
        want = "'sha256-%s'" % digest
        if want not in pins:
            errs.append("CSP script hash mismatch")
    return errs


def check_version_coherence(html: str, data: dict) -> list[str]:
    ver = data.get("artifact_version")
    m = re.search(r'name="catalogue-version"\s+content="([^"]+)"', html)
    if not m or m.group(1) != ver or (data.get("release_manifest") or {}).get("version") != ver:
        return ["embedded, meta and release versions differ"]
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
    if paths is None:
        print("test_reporadar_catalogue_integrity: SKIP (catalogue absent from the registry)")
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
