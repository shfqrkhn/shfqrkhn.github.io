#!/usr/bin/env python3
"""Shard B: HEAD-check external hrefs in live app source HTML (parallel)."""
from __future__ import annotations

import glob
import json
import re
import sys
import urllib.error
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from threading import Lock

ROOT = Path(__file__).resolve().parent.parent.parent
REG = ROOT / "builder" / "registry.json"
OUT_DIR = Path(__file__).resolve().parent
DEAD_LINKS = OUT_DIR / "shard-b-dead-links.json"
COUNTS = OUT_DIR / "shard-b-counts.json"

HREF = re.compile(r"""href=["'](https?://[^"'#>\s]+)""", re.I)
SKIP_SUBSTR = ("github.com/shfqrkhn", "w3.org")
TIMEOUT = 15
WORKERS = 12
UA = "omnevum-shard-b-dead-links/1"

_cache: dict[str, tuple[int | str, str]] = {}
_cache_lock = Lock()


def resolve_source(pattern: str) -> Path | None:
    found = glob.glob(str(ROOT / "sources" / pattern))
    if not found:
        return None
    found.sort()
    return Path(found[-1])


def skip_url(url: str) -> bool:
    low = url.lower()
    return any(s in low for s in SKIP_SUBSTR)


def head_check(url: str) -> tuple[int | str, str]:
    """Return (status_or_error_name, detail for issue field)."""
    u = url.split("#")[0].rstrip()
    with _cache_lock:
        if u in _cache:
            return _cache[u]
    req = urllib.request.Request(u, method="HEAD", headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            code = resp.status
            detail = f"HTTP {code}"
    except urllib.error.HTTPError as e:
        code = e.code
        detail = f"HTTP {code}"
    except urllib.error.URLError as e:
        code = type(e).__name__
        reason = getattr(e, "reason", e)
        detail = f"{code}: {reason}"[:200]
    except Exception as e:
        code = type(e).__name__
        detail = f"{code}: {e}"[:200]
    with _cache_lock:
        _cache[u] = (code, detail)
    return code, detail


def extract_urls(text: str) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for raw in HREF.findall(text):
        url = raw.strip()
        if skip_url(url):
            continue
        if url in seen:
            continue
        seen.add(url)
        out.append(url)
    return out


def is_finding(code: int | str) -> bool:
    if isinstance(code, int):
        return code >= 400
    return True


def fix_hint(code: int | str) -> str:
    if isinstance(code, int) and code in (404, 410):
        return "Update URL, remove link, or point to a stable archive"
    if isinstance(code, int) and code == 403:
        return "Verify URL still public; replace if moved behind auth"
    if isinstance(code, int) and code >= 400:
        return "Update URL or remove link"
    return "Check network, TLS, or server availability; update or remove link"


def main() -> int:
    pages = [
        p
        for p in json.loads(REG.read_text(encoding="utf-8"))["pages"]
        if not p.get("archived")
    ]
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    per_app_urls: dict[str, list[tuple[str, str]]] = {}
    counts: dict[str, int] = {}

    for page in pages:
        app_id = page["id"]
        src_pat = page.get("source")
        if not src_pat:
            counts[app_id] = 0
            per_app_urls[app_id] = []
            continue
        path = resolve_source(src_pat)
        if not path or not path.is_file():
            print(f"WARN missing source for {app_id}: {src_pat}", file=sys.stderr)
            counts[app_id] = 0
            per_app_urls[app_id] = []
            continue
        rel = path.relative_to(ROOT).as_posix()
        text = path.read_text(encoding="utf-8", errors="replace")
        urls = extract_urls(text)
        counts[app_id] = len(urls)
        per_app_urls[app_id] = [(u, rel) for u in urls]

    all_jobs: list[tuple[str, str, str]] = []
    for app_id, pairs in per_app_urls.items():
        for url, rel in pairs:
            all_jobs.append((app_id, url, rel))

    findings: dict[str, list[dict]] = defaultdict(list)

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        fut_map = {
            pool.submit(head_check, url): (app_id, url, rel)
            for app_id, url, rel in all_jobs
        }
        for fut in as_completed(fut_map):
            app_id, url, rel = fut_map[fut]
            try:
                code, detail = fut.result()
            except Exception as e:
                code = type(e).__name__
                detail = str(e)[:200]
            if not is_finding(code):
                continue
            issue = detail if isinstance(code, int) else detail
            findings[app_id].append(
                {
                    "item": url,
                    "issue": issue,
                    "source": rel,
                    "fix": fix_hint(code),
                }
            )

    for app_id in sorted(findings):
        findings[app_id].sort(key=lambda r: r["item"])

    out_findings = {aid: findings[aid] for aid in sorted(findings)}
    DEAD_LINKS.write_text(
        json.dumps(out_findings, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    counts_out = {pid: counts.get(pid, 0) for pid in sorted(counts)}
    COUNTS.write_text(
        json.dumps(counts_out, indent=2) + "\n",
        encoding="utf-8",
    )

    n_bad = sum(len(v) for v in out_findings.values())
    n_checked = sum(counts_out.values())
    print(f"apps={len(pages)} links_checked={n_checked} findings={n_bad}")
    print(f"wrote {DEAD_LINKS}")
    print(f"wrote {COUNTS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())