"""RepoRadar refresh: find what is new or changed upstream and write a review report. Read-only; never edits the ledger or any page.

Usage (repository root): python converge/radar_refresh.py [--out converge/receipts/radar-report.md] [--max-queries N]
Uses only the standard library and the public GitHub API (set GITHUB_TOKEN for a higher rate limit; it is never printed).
Three checks:
  1. NEW: popular, recently pushed, openly licensed repositories for each query in converge/radar-queries.json that the ledger does not know.
  2. REDDIT: GitHub repo links from configured subreddits (public JSON or RSS; no titles or usernames in the report).
  3. DRIFT: ledger entries marked adopt, adapt or study that are now archived, renamed or stale (no push for 18 months).
  4. PINS: GitHub Actions pinned in .github/workflows whose latest release tag differs from the pinned comment.
Every candidate still goes through the normal path: read the README, add a ledger entry with a disposition and a reason, then a change request.
Exit 0 always unless the API is unreachable for every request (exit 2), so an on-demand run reports instead of failing on noise.
"""
import datetime
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_CONV = os.path.join(ROOT, "converge")
if _CONV not in sys.path:
    sys.path.insert(0, _CONV)
import radar_reddit
import radar_report as rr
API = "https://api.github.com"
TOKEN = os.environ.get("GITHUB_TOKEN", "")
STALE_DAYS = 548
PUSH_WINDOW_DAYS = 180
RUNTIME_COPYLEFT = re.compile(r"^(GPL|AGPL|LGPL)", re.I)
PERMISSIVE = {
    "MIT",
    "Apache-2.0",
    "BSD-2-Clause",
    "BSD-3-Clause",
    "ISC",
    "MPL-2.0",
    "Unlicense",
    "CC0-1.0",
    "OFL-1.1",
    "Zlib",
}
calls = {"ok": 0, "fail": 0}


def get(path):
    req = urllib.request.Request(API + path, headers={"Accept": "application/vnd.github+json", "User-Agent": "radar-refresh"})
    if TOKEN:
        req.add_header("Authorization", "Bearer " + TOKEN)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.load(r)
            calls["ok"] += 1
            return data
    except Exception:  # any network or decoding failure counts as one failed call
        calls["fail"] += 1
        return None


def days_since(iso):
    try:
        t = datetime.datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return 99999
    return (datetime.datetime.now(datetime.timezone.utc) - t).days


def budget_left(cfg):
    return cfg["max_calls"] - calls["ok"] - calls["fail"]


def repo_passes_filters(repo, cfg, known, seen):
    if not repo or not isinstance(repo, dict):
        return False
    fid = (repo.get("full_name") or "").lower()
    if not fid or fid in known or fid in seen:
        return False
    if repo.get("archived"):
        return False
    if (repo.get("stargazers_count") or 0) < cfg.get("min_stars", 0):
        return False
    if days_since(repo.get("pushed_at")) > PUSH_WINDOW_DAYS:
        return False
    lic = (repo.get("license") or {}).get("spdx_id") or "NONE"
    if lic in ("NONE", "NOASSERTION") or RUNTIME_COPYLEFT.match(lic or ""):
        return False
    return lic in PERMISSIVE


def vet_repo_id(repo_id, cfg, known, seen):
    if budget_left(cfg) <= 0:
        return None
    r = get("/repos/" + repo_id)
    if repo_passes_filters(r, cfg, known, seen):
        return r
    return None


def main():
    out = "converge/receipts/radar-report.md"
    maxq = 99
    args = sys.argv[1:]
    if "--out" in args and args.index("--out") + 1 < len(args):
        out = args[args.index("--out") + 1]
    if "--max-queries" in args and args.index("--max-queries") + 1 < len(args) and args[args.index("--max-queries") + 1].isdigit():
        maxq = int(args[args.index("--max-queries") + 1])
    full = os.path.realpath(os.path.join(ROOT, out))
    try:
        inside = os.path.commonpath([full, os.path.realpath(ROOT)]) == os.path.realpath(ROOT) and full != os.path.realpath(ROOT) and full.lower().endswith((".md", ".txt"))
    except ValueError:  # another drive
        inside = False
    if not inside or os.path.relpath(full, os.path.realpath(ROOT)).split(os.sep)[0].lower() in (".git", ".github"):
        sys.exit("the report path must stay inside the repository and outside .git and .github, and end in .md or .txt")
    led = json.load(open(os.path.join(ROOT, "converge", "reporadar-ledger.json"), encoding="utf-8"))
    known = {str(e.get("id", "")).lower(): e for e in led["entries"]}
    cfg = json.load(open(os.path.join(ROOT, "converge", "radar-queries.json"), encoding="utf-8"))
    today = rr.today_iso()
    lines = ["# RepoRadar refresh report", "", "Generated %s. Candidates only: nothing here is adopted until it has a ledger entry, a reason and a change request." % today, ""]
    lead_registry = rr.lead_registry()
    dup_lines = []

    lines += ["## 1. New candidates", ""]
    seen = set()
    q_fail = calls["fail"]
    for q in cfg["queries"][:maxq]:
        if not q.get("q") or not q.get("name"):
            continue
        if calls["ok"] + calls["fail"] >= cfg["max_calls"]:
            break
        qs = "%s pushed:>%s stars:>=%d archived:false" % (q["q"], (datetime.date.today() - datetime.timedelta(days=180)).isoformat(), cfg["min_stars"])
        prov = "github-search:%s" % q["name"]
        res = get("/search/repositories?" + urllib.parse.urlencode({"q": qs, "sort": "stars", "order": "desc", "per_page": cfg["per_query"]}))
        rows = []
        if res is None:
            lines.append(rr.format_provider_error(prov, "repository search request failed", today))
            lines.append("")
            continue
        for r in ((res if isinstance(res, dict) else {}).get("items") or []):
            if not r.get("full_name"):
                continue
            fid = r["full_name"].lower()
            lic = (r.get("license") or {}).get("spdx_id") or "NONE"
            if fid in known or fid in seen or lic in ("NONE", "NOASSERTION"):
                continue
            seen.add(fid)
            note = "%s stars, %s, pushed %s; %s" % (
                r.get("stargazers_count", "?"),
                lic,
                (r.get("pushed_at") or "unknown")[:10],
                rr.sanitize_text(str(r.get("description") or ""), 120),
            )
            lead = rr.RadarLead(
                source_id=fid,
                provider=prov,
                retrieved=today,
                limitation="Search metadata and SPDX licence field only; README not read; repo not vetted on disk.",
                note=note,
            )
            reg = rr.register_lead(lead_registry, lead)
            if reg.status == "duplicate":
                dup_lines.append(rr.format_lead_line(reg))
                rows.append(rr.format_lead_line(lead_registry[fid]))
            else:
                rows.append(rr.format_lead_line(reg))
        lines += ["### %s (serves: %s)" % (q["name"], q.get("serves", "")), ""] + (rows or ["- none new after filters"]) + [""]

    lines += ["## 2. Reddit community sources", ""]
    community = cfg.get("community_sources") or []
    comm_seen = set()
    for src in community:
        slug = radar_reddit.subreddit_slug(src)
        label = slug or src.get("name") or "unknown"
        prov = "reddit:r/%s" % label
        if not slug:
            lines.append(rr.format_provider_error(prov, "invalid subreddit config", today))
            lines.append("")
            continue
        ids, warn = radar_reddit.fetch_reddit_repo_ids(slug)
        if warn:
            lines.append(rr.format_provider_error(prov, warn, today))
            lines.append("")
            continue
        rows = []
        for repo_id in ids:
            if budget_left(cfg) <= 0:
                rows.append(rr.format_provider_error(prov, "stopped at GitHub call budget", today))
                break
            if repo_id in known or repo_id in seen or repo_id in comm_seen:
                continue
            r = vet_repo_id(repo_id, cfg, known, seen)
            if r:
                comm_seen.add(repo_id)
                seen.add(repo_id)
                lead = rr.RadarLead(
                    source_id=r["full_name"],
                    provider=prov,
                    retrieved=today,
                    limitation="Link extracted from public subreddit feed text; post bodies not stored; GitHub metadata only after vet call.",
                    note="vetted after Reddit mention",
                )
                reg = rr.register_lead(lead_registry, lead)
                if reg and reg.status == "duplicate":
                    dup_lines.append(rr.format_lead_line(reg))
                    rows.append(rr.format_lead_line(lead_registry[rr.normalize_source_id(r["full_name"])]))
                elif reg:
                    rows.append(rr.format_lead_line(reg))
            else:
                rows.append(
                    rr.format_unavailable(
                        repo_id,
                        prov,
                        "GitHub vet call rejected licence, stars, push window, or API returned no repo.",
                        today,
                    )
                )
        lines += ["### r/%s (serves: %s)" % (label, src.get("serves", "")), ""] + (rows or ["- none new after vetting"]) + [""]

    lines += ["## 3. Drift in adopted, adapted or studied entries", ""]
    drift = []
    f2 = calls["fail"]
    for e in led["entries"]:
        if calls["ok"] + calls["fail"] >= cfg["max_calls"]:
            drift.append("- stopped at the call budget; rerun later")
            break
        if e.get("disposition") not in ("adopt", "adapt", "study") or "/" not in str(e.get("id", "")):
            continue
        prov = "drift:ledger"
        r = get("/repos/" + e["id"])
        if r is None:
            drift.append(
                rr.format_provider_error(prov + "/" + e["id"], "GitHub repo lookup failed; drift may be incomplete", today)
            )
            continue
        if r.get("archived"):
            drift.append(
                rr.format_lead_line(
                    rr.RadarLead(
                        source_id=e["id"],
                        provider=prov,
                        retrieved=today,
                        limitation="Ledger disposition unchanged; upstream archive flag set.",
                        note="archived upstream",
                        status="ok",
                    )
                )
            )
        elif (r.get("full_name") or "").lower() != e["id"].lower():
            drift.append(
                rr.format_lead_line(
                    rr.RadarLead(
                        source_id=e["id"],
                        provider=prov,
                        retrieved=today,
                        limitation="Ledger id may need a manual rename review.",
                        note="renamed to %s" % r.get("full_name"),
                    )
                )
            )
        elif days_since(r.get("pushed_at")) > STALE_DAYS:
            drift.append(
                rr.format_lead_line(
                    rr.RadarLead(
                        source_id=e["id"],
                        provider=prov,
                        retrieved=today,
                        limitation="No push within %d days; pin and limits may be stale." % STALE_DAYS,
                        note="last push %s" % (r.get("pushed_at") or "unknown")[:10],
                    )
                )
            )
        if calls["ok"] + calls["fail"] >= cfg["max_calls"]:
            drift.append("- stopped at the call budget; rerun later")
            break
    lines += (drift or ["- none"]) + (
        [rr.format_provider_error("drift:ledger", "%d lookups failed; drift list may be incomplete" % (calls["fail"] - f2), today)]
        if calls["fail"] > f2
        else []
    ) + [""]

    lines += ["## 4. Pinned actions", ""]
    pins = []
    f3 = calls["fail"]
    wf = os.path.join(ROOT, ".github", "workflows")
    for name in sorted(os.listdir(wf)) if os.path.isdir(wf) else []:
        for m in re.finditer(r"uses:\s*([\w.-]+/[\w.-]+)@([0-9a-f]{40})\s*#\s*(\S+)", open(os.path.join(wf, name), encoding="utf-8").read()):
            repo, _, tag = m.groups()
            if calls["ok"] + calls["fail"] >= cfg["max_calls"]:
                break
            r = get("/repos/%s/releases/latest" % repo)
            if r and r.get("tag_name") and r["tag_name"] != tag:
                pins.append("- %s (%s): pinned `%s`, latest `%s`" % (repo, name, tag, re.sub(r"[`\s]+", " ", str(r["tag_name"]))[:60]))
    lines += (pins or ["- all checked pins match the latest release"]) + (
        [rr.format_provider_error("pinned-actions", "%d release lookups failed" % (calls["fail"] - f3), today)]
        if calls["fail"] > f3
        else []
    ) + [""]

    if dup_lines:
        lines += ["## Deduplicated across providers", ""] + dup_lines + [""]
    catalog = rr.section_lead_lines(lead_registry, only_new=True)
    if catalog:
        lines += ["## Lead index (deduped)", ""] + catalog + [""]

    lines += ["API calls: %d ok, %d failed." % (calls["ok"], calls["fail"])]
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print("wrote %s: %d new candidates, %d drift, %d pin updates, %d calls failed" % (out, len(seen), len(drift), len(pins), calls["fail"]))
    return 2 if calls["ok"] == 0 and calls["fail"] else 0


if __name__ == "__main__":
    sys.exit(main())
