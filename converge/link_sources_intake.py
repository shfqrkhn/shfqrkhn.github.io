#!/usr/bin/env python3
"""Pareto intake from radar link sources: ledger + SourceSifter catalogue rows. Stdlib + GitHub API."""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONV = ROOT / "converge"
LEDGER = CONV / "reporadar-ledger.json"
QUERIES = CONV / "radar-queries.json"
CATALOGUE = ROOT / "sources" / "method" / "TECH-AINT-GH-SourceSifter-v4.5.1.html"
LOG = CONV / "link-sources-survey-2026-12-03.md"
API = "https://api.github.com"
TODAY = date.today().isoformat()
STATUS = "link_sources_survey_2026-12-03"
MAX_ADD = 24
MIN_STARS = 500
PUSH_DAYS = 180
ARTIFACT = "4.5.2"
RESTRICTIVE = re.compile(r"^(GPL|AGPL|LGPL)", re.I)
PERMISSIVE = frozenset(
    {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "MPL-2.0", "CC0-1.0", "Unlicense", "OFL-1.1", "Zlib"}
)

if str(CONV) not in sys.path:
    sys.path.insert(0, str(CONV))
import radar_feeds  # noqa: E402
import radar_reddit  # noqa: E402


def token() -> str:
    env = {k: v for k, v in os.environ.items() if k not in ("GITHUB_TOKEN", "GH_TOKEN")}
    r = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, timeout=15, env=env)
    return r.stdout.strip() if r.returncode == 0 else ""


TOKEN = token()


def api(path: str) -> dict | None:
    req = urllib.request.Request(
        API + path,
        headers={"Accept": "application/vnd.github+json", "User-Agent": "link-sources-intake"},
    )
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            time.sleep(0.11)
            return json.load(r)
    except Exception:
        return None


def days_since(iso: str | None) -> int:
    if not iso:
        return 99999
    try:
        t = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        return (datetime.now(timezone.utc) - t).days
    except Exception:
        return 99999


def collect_candidates(cfg: dict) -> list[tuple[str, str, bool]]:
    out: list[tuple[str, str, bool]] = []
    seen: set[str] = set()

    def add_batch(via: str, ids: list[str], harvest: bool = False) -> None:
        for rid in ids:
            key = rid.lower()
            if key in seen:
                continue
            seen.add(key)
            out.append((via, rid, harvest))

    for src in cfg.get("community_sources") or []:
        slug = radar_reddit.subreddit_slug(src)
        if not slug:
            continue
        ids, _ = radar_reddit.fetch_reddit_repo_ids(slug)
        add_batch("r/%s" % slug, ids, bool(src.get("harvest_ideas")))

    for src in cfg.get("feed_sources") or []:
        kind = (src.get("kind") or "rss").lower()
        if kind == "hn_show":
            ids, _ = radar_feeds.fetch_hn_show_repo_ids()
            add_batch("HN Show", ids)
        elif kind == "rss" and src.get("url"):
            ids, _ = radar_feeds.fetch_feed_repo_ids(src["url"])
            add_batch(src.get("name") or "feed", ids)

    for src in cfg.get("github_index_sources") or []:
        repo_id = str(src.get("id") or "").strip().lower()
        if "/" not in repo_id:
            continue
        ids, _ = radar_feeds.fetch_github_readme_repo_ids(repo_id, src.get("branch"))
        add_batch("readme:%s" % repo_id, ids[:400])

    return out


def passes_vet(repo: dict) -> tuple[bool, str]:
    if repo.get("private"):
        return False, "private"
    if repo.get("archived"):
        return False, "archived"
    if (repo.get("stargazers_count") or 0) < MIN_STARS:
        return False, "low stars"
    if days_since(repo.get("pushed_at")) > PUSH_DAYS:
        return False, "stale"
    spdx = (repo.get("license") or {}).get("spdx_id") or "NOASSERTION"
    if spdx in ("NOASSERTION", "NONE") or RESTRICTIVE.match(spdx or ""):
        return False, "licence"
    if spdx not in PERMISSIVE:
        return False, "licence"
    return True, spdx


def load_catalogue_data() -> tuple[str, dict]:
    html = CATALOGUE.read_text(encoding="utf-8")
    m = re.search(r'(<script id="omniData" type="application/json">)(\{.*\})(</script>)', html, re.S)
    if not m:
        raise SystemExit("omniData block missing")
    return html, json.loads(m.group(2))


def hash_lines(lines: list[str]) -> str:
    return hashlib.sha256("\n".join(sorted(lines)).encode()).hexdigest()


def recompute_manifest(data: dict) -> None:
    repos = data["repositories"]
    rel = data["release_manifest"]
    rel["all_repo_sha256"] = hash_lines([r["id"] for r in repos])
    rel["assessments_sha256"] = hash_lines(
        [r["id"] + "\t" + r["assessment"]["stance"] + "\t" + r["assessment"]["comparison_family"] + "\t" + r["assessment"]["why"] for r in repos]
    )
    rel["organization_and_stage_sha256"] = hash_lines(
        [r["id"] + "\t" + r["organization"]["name"] + "\t" + r["organization"]["domain"] + "\t" + r["organization"]["topic"] for r in repos]
    )
    rel["change_log"].insert(
        0,
        {
            "version": ARTIFACT,
            "date": TODAY,
            "summary": "Link-source refresh: public GitHub repos from Reddit, feeds, and awesome README indexes.",
        },
    )


def make_catalogue_row(repo: dict, via: str, spdx: str) -> dict:
    rid = repo["full_name"]
    desc = (repo.get("description") or "No description at intake.").strip()
    name = desc.split(".")[0][:80] if desc else rid.split("/")[-1]
    title = "%s [%s]" % (name, rid.split("/")[0])
    return {
        "id": rid,
        "slug": rid,
        "status": "researched_addition",
        "category_code": "EXT",
        "category_name": "09 Tools & Platforms",
        "title": title[:120],
        "url": "https://github.com/" + rid,
        "source_record_index": None,
        "original_bookmark_ids": [],
        "organization": {
            "domain": "09 Tools & Platforms",
            "topic": "10 Developer Tooling",
            "name": title[:120],
            "summary": desc[:500],
            "bookmark_title": title[:120],
            "classification_basis": "link-source-survey-%s" % TODAY,
            "summary_basis": "github-api",
            "summary_verified_live": True,
            "classification_reference": "radar link sources %s via %s" % (TODAY, via),
        },
        "assessment": {
            "stance": "conditional_option",
            "screening_state": "screened_from_metadata_or_historical_evidence",
            "why": "Pareto lead from link-community refresh; metadata screened only.",
            "tradeoff": "Not hands-on tested; adopt only after full vetting.",
            "comparison_family": "link-community-%s" % re.sub(r"[^a-z0-9]+", "-", via.lower())[:40],
            "stages": ["05"],
            "evidence_basis": "GitHub API %s" % TODAY,
            "observed_on": TODAY,
            "github_description": desc[:500],
            "github_license_spdx": spdx,
            "github_stars_snapshot": repo.get("stargazers_count") or 0,
            "github_last_push": (repo.get("pushed_at") or "")[:10],
            "github_archived_snapshot": bool(repo.get("archived")),
            "installation_verified": False,
            "hands_on_tests_run": False,
            "performance_benchmarked": False,
            "limitations": "README not fully audited at intake; link source %s." % via,
            "comparators": [],
        },
        "discovery": {
            "primary_stream": "explore",
            "also_relevant_to": [],
            "classification_basis": "link-source-survey-%s" % TODAY,
            "interpretation": "Lead only until ledger disposition and owner review.",
            "curiosity_pick": False,
            "try_scope": "Read README and licence; no install from catalogue alone.",
            "sources": [{"kind": "link_community", "via": via, "harvested_on": TODAY}],
        },
    }


def patch_html(html: str, data: dict, repo_count: int) -> str:
    payload = json.dumps(data, ensure_ascii=True, separators=(",", ":"))
    m = re.search(r'(<script id="omniData" type="application/json">)(\{.*\})(</script>)', html, re.S)
    if not m:
        raise SystemExit("omniData block missing during patch")
    html = html[: m.start(2)] + payload + html[m.end(2) :]
    old_n = 592
    html = html.replace("repos.length!==%d" % old_n, "repos.length!==%d" % repo_count)
    html = html.replace("map.size!==%d" % old_n, "map.size!==%d" % repo_count)
    html = html.replace("artifact_version!=='4.5.1'", "artifact_version!=='%s'" % ARTIFACT)
    html = html.replace("GH OMNI / RESOURCE CATALOGUE v4.5.1", "GH OMNI / RESOURCE CATALOGUE v" + ARTIFACT)
    html = html.replace('<strong id="statAll">592</strong>', '<strong id="statAll">%d</strong>' % repo_count)
    html = re.sub(
        r"complete \d+-repository library",
        "complete %d-repository library" % repo_count,
        html,
        count=1,
    )
    researched = data["counts"]["researched_additions"]
    html = re.sub(
        r"485 original \+ \d+ researched additions",
        "485 original + %d researched additions" % researched,
        html,
        count=1,
    )
    return html


def main() -> None:
    if not TOKEN:
        raise SystemExit("gh auth token required")
    cfg = json.load(open(QUERIES, encoding="utf-8"))
    led = json.load(open(LEDGER, encoding="utf-8"))
    entries = led["entries"]
    known = {e["id"].lower() for e in entries}
    html, data = load_catalogue_data()
    cat_known = {r["id"].lower() for r in data["repositories"]}

    candidates = collect_candidates(cfg)
    added_led: list[dict] = []
    added_cat: list[dict] = []
    rejected: list[str] = []
    ideas: list[str] = []

    for via, rid, harvest in candidates:
        if len(added_led) >= MAX_ADD:
            break
        key = rid.lower()
        if key in known or key in cat_known:
            continue
        repo = api("/repos/" + rid)
        if not repo:
            rejected.append("%s: unavailable" % rid)
            continue
        if repo.get("full_name", "").lower() != key:
            rejected.append("%s: renamed" % rid)
            continue
        ok, why = passes_vet(repo)
        if not ok:
            rejected.append("%s: %s" % (rid, why))
            continue
        spdx = why
        applies = (
            ["gear-guardian"]
            if harvest or "cardputer" in via.lower() or "m5stack" in via.lower()
            else ["framework"]
        )
        if "local" in via.lower() or "llama" in via.lower():
            applies = ["modeltab"]
        if "selfhosted" in via.lower() or "awesome-selfhosted" in via.lower():
            applies = ["hub"]
        entry = {
            "id": repo["full_name"],
            "status": STATUS,
            "category": "Link community survey",
            "disposition": "study",
            "evidence": "metadata-only",
            "readme_bytes": 0,
            "date": TODAY,
            "applies_to": applies,
            "adopt_ideas": [
                ("Idea harvest (%s): %s" % (via, (repo.get("description") or "")[:240]))[:500],
            ],
            "reason": (
                "Link-source survey %s via %s. Stars %s; licence %s; public repo verified."
                % (TODAY, via, repo.get("stargazers_count"), spdx)
            )[:1200],
            "limits": "GitHub API metadata only at intake; not cloned or run.",
        }
        entries.append(entry)
        known.add(key)
        added_led.append(entry)
        row = make_catalogue_row(repo, via, spdx)
        data["repositories"].append(row)
        cat_known.add(key)
        added_cat.append(row)
        if harvest:
            ideas.append("- **%s** (%s): feature ideas for GearGuardian" % (rid, via))

    if not added_led:
        print("no new repos after vetting")
        LOG.write_text("# Link sources survey\n\nNo new public repos passed filters.\n", encoding="utf-8")
        return

    data["artifact_version"] = ARTIFACT
    data["generated_on"] = TODAY
    n = len(data["repositories"])
    data["counts"]["unique_repositories"] = n
    data["counts"]["researched_additions"] = data["counts"].get("researched_additions", 107) + len(added_cat)
    recompute_manifest(data)
    CATALOGUE.write_text(patch_html(html, data, n), encoding="utf-8", newline="\n")

    c = Counter(e["disposition"] for e in entries)
    led["counts"] = dict(c)
    led["generated"] = TODAY
    led["scope"] = (led.get("scope") or "").rstrip(".") + "; link sources %s (+%d rows)." % (TODAY, len(added_led))
    json.dump(led, open(LEDGER, "w"), indent=1)

    lines = [
        "# Link sources survey (%s)" % TODAY,
        "",
        "New ledger rows: **%d** (cap %d). Catalogue artefact **%s**." % (len(added_led), MAX_ADD, ARTIFACT),
        "",
        "## Added",
        "",
    ]
    lines += ["- `%s` via %s" % (e["id"], e["reason"].split(" via ")[-1][:60]) for e in added_led]
    lines += ["", "## Harvest ideas (Cardputer / gear)", ""] + (ideas or ["- none this pass"])
    lines += ["", "## Rejected sample", ""] + [f"- {x}" for x in rejected[:30]]
    LOG.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("added", len(added_led), "catalogue", n)


if __name__ == "__main__":
    main()