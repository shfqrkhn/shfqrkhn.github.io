#!/usr/bin/env python3
"""Accuracy + sanitization scan for hub and every live page (sources + built site)."""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from urllib.parse import urlparse
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REG = ROOT / "builder" / "registry.json"
SITE = ROOT / "site"
TODAY = date.today().isoformat()
OUT_MD = ROOT / "converge" / "receipts" / f"content-audit-{TODAY}.md"
AGENT_LEAK = re.compile(r"\bbc-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I)
PLAN_CODE = re.compile(r"\b(?:plan|stream)[-_ ]?(?:code|id)\s*[:=]\s*\S+", re.I)
HREF = re.compile(r'''href=["'](https?://[^"'#]+)''', re.I)
LINK_DEAD_CACHE: dict[str, int | str] = {}


def _skip_link_host(url: str) -> bool:
    try:
        host = (urlparse(url).hostname or "").lower()
    except ValueError:
        return False
    return any(host == domain or host.endswith("." + domain) for domain in ("github.com", "w3.org", "mozilla.org"))


def resolve_source(pattern: str) -> Path | None:
    found = glob.glob(str(ROOT / "sources" / pattern.replace("/", os.sep)))
    if not found:
        return None
    found.sort()
    return Path(found[-1])


def link_status(url: str) -> int | str:
    u = url.split("#")[0].rstrip()
    if u in LINK_DEAD_CACHE:
        return LINK_DEAD_CACHE[u]
    req = urllib.request.Request(u, method="HEAD", headers={"User-Agent": "omnevum-content-audit"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            code = r.status
    except urllib.error.HTTPError as e:
        code = e.code
    except Exception as e:
        code = str(type(e).__name__)
    LINK_DEAD_CACHE[u] = code
    return code


def privacy_subtree(rel_root: Path) -> list[str]:
    script = ROOT / "site" / "scripts" / "check_privacy.py"
    if not rel_root.is_dir():
        return []
    r = subprocess.run(
        [sys.executable, "-B", str(script), "--root", str(rel_root)],
        capture_output=True,
        text=True,
        errors="replace",
        env={**os.environ, "CI": "1"},
    )
    return [ln[5:].partition(": ")[0] for ln in r.stdout.splitlines() if ln.startswith("FAIL ")]


def scan_text(path: Path, app_id: str, check_links: bool) -> list[dict]:
    rows: list[dict] = []
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return rows
    for m in AGENT_LEAK.finditer(text):
        rows.append(
            {
                "app": app_id,
                "item": rel_path(path),
                "issue": "sanitization: agent bc-id in content",
                "source": f"match at offset {m.start()}",
                "fix": "Remove bc-id; never publish agent run identifiers.",
            }
        )
    for m in PLAN_CODE.finditer(text):
        rows.append(
            {
                "app": app_id,
                "item": rel_path(path),
                "issue": "sanitization: possible plan/stream code",
                "source": f"match at offset {m.start()}",
                "fix": "Cut or move to private notes only.",
            }
        )
    if not check_links:
        return rows
    for url in sorted(set(HREF.findall(text)))[:15]:
        if _skip_link_host(url):
            continue
        st = link_status(url)
        if isinstance(st, int) and st >= 400:
            rows.append(
                {
                    "app": app_id,
                    "item": urlparse(url).hostname or "external link",
                    "issue": f"accuracy: dead or blocked link (HTTP {st})",
                    "source": rel_path(path),
                    "fix": "Update URL or soften claim with archive link.",
                }
            )
    return rows


def rel_path(p: Path) -> str:
    try:
        return p.relative_to(ROOT).as_posix()
    except ValueError:
        return str(p)


def collect_app_paths(page: dict) -> list[Path]:
    paths: list[Path] = []
    src = page.get("source")
    if src:
        p = resolve_source(src)
        if p:
            paths.append(p)
    slug = page.get("slug")
    kind = page.get("kind")
    if slug and kind:
        built = SITE / kind / slug / "index.html"
        if built.is_file():
            paths.append(built)
    return paths


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-links", action="store_true", help="Send HEAD requests to links in trusted site files.")
    args = parser.parse_args()
    pages = [p for p in json.load(open(REG, encoding="utf-8"))["pages"] if not p.get("archived")]
    all_findings: list[dict] = []

    hub_paths = [SITE / "index.html", SITE / "404.html", ROOT / "builder" / "registry.json"]
    hub_paths = [p for p in hub_paths if p.is_file()]
    for p in hub_paths:
        all_findings.extend(scan_text(p, "hub", args.check_links))

    # Build already runs privacy on sources; one tree pass avoids 30+ subprocesses.
    src_apps = ROOT / "sources" / "apps"
    if src_apps.is_dir():
        for fail in privacy_subtree(src_apps):
            all_findings.append(
                {
                    "app": "hub",
                    "item": "sources/apps",
                    "issue": "sanitization: privacy gate",
                    "source": fail[:160],
                    "fix": "Apply check_privacy.py fix in named file.",
                }
            )

    for page in pages:
        app_id = page["id"]
        for p in collect_app_paths(page):
            all_findings.extend(scan_text(p, app_id, args.check_links))

    by_app: dict[str, list[dict]] = defaultdict(list)
    for row in all_findings:
        by_app[row["app"]].append(row)

    acc = sum(1 for r in all_findings if r["issue"].startswith("accuracy"))
    san = sum(1 for r in all_findings if r["issue"].startswith("sanitization"))

    lines = [
        f"# Content accuracy and sanitization findings ({TODAY})",
        "",
        f"Scanned **{len(pages)}** live pages plus hub. **Accuracy findings:** {acc}. **Sanitization findings:** {san}.",
        "External links sampled, up to 15 per file." if args.check_links else "External links were not checked.",
        "No secret values are recorded below (V-06).",
        "",
    ]
    for app_id in sorted(by_app.keys()):
        rows = by_app[app_id]
        lines.append(f"## `{app_id}`")
        lines.append("")
        lines.append("| item | issue | source | fix |")
        lines.append("| --- | --- | --- | --- |")
        for r in rows[:40]:
            lines.append(
                f"| {r['item'][:80]} | {r['issue']} | {r['source'][:80]} | {r['fix'][:80]} |"
            )
        if not rows:
            lines.append("| (none) | — | scan clean | — |")
        lines.append("")

    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")
    print("wrote", OUT_MD, "accuracy", acc, "sanitization", san)


if __name__ == "__main__":
    main()
