"""RepoRadar refresh: find what is new or changed upstream and write a review report. Read-only; never edits the ledger or any page.

Usage (repository root): python converge/radar_refresh.py [--out converge/receipts/radar-report.md] [--max-queries N]
Uses only the standard library and the public GitHub API (set GITHUB_TOKEN for a higher rate limit; it is never printed).
Four checks:
  1. NEW: recently pushed public repository leads with explicit metadata roles for each query in converge/radar-queries.json that the ledger does not know.
  2. COMMUNITY: GitHub repo links from configured subreddits and Show HN (public feeds; no titles or usernames in the report).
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
from radar_policy import days_since, license_label, query_policy, repo_passes_filters, search_query
API = "https://api.github.com"
TOKEN = os.environ.get("GITHUB_TOKEN", "")
STALE_DAYS = 548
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


def budget_left(cfg):
    return cfg["max_calls"] - calls["ok"] - calls["fail"]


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
    lines = ["# RepoRadar refresh report", "", "Generated %s. Candidates only: nothing here is adopted until it has a ledger entry, a reason and a change request." % datetime.date.today().isoformat(), ""]

    lines += ["## 1. New candidates", ""]
    seen = set()
    q_fail = calls["fail"]
    for q in cfg["queries"][:maxq]:
        if not (q.get("q") or q.get("created_days")) or not q.get("name"):
            continue
        if calls["ok"] + calls["fail"] >= cfg["max_calls"]:
            break
        policy = query_policy(cfg, q)
        qs = search_query(q, policy)
        res = get("/search/repositories?" + urllib.parse.urlencode({"q": qs, "sort": "stars", "order": "desc", "per_page": cfg["per_query"]}))
        rows = []
        for r in ((res if isinstance(res, dict) else {}).get("items") or []):
            if not repo_passes_filters(r, policy, known, seen):
                continue
            fid = r["full_name"].lower()
            seen.add(fid)
            lic = license_label(r)
            rows.append("- %s (%s stars, %s, pushed %s; %s)" % (
                r["full_name"], r["stargazers_count"], lic, r["pushed_at"][:10], policy["lead_role"]))
        lines += ["### %s (serves: %s)" % (q["name"], q.get("serves", "")), ""] + (rows or ["- none new" if res is not None else "- UNCHECKED: the search call failed (rate limit or network); rerun later"]) + [""]

    lines += ["## 2. Community sources", ""]
    community = cfg.get("community_sources") or []
    comm_seen = set()
    for src in community:
        hn = src.get("kind") == "show-hn"
        slug = "" if hn else radar_reddit.subreddit_slug(src)
        label = slug or src.get("name") or "unknown"
        title = label if hn else "r/" + label
        if not slug and not hn:
            lines.append("- r/%s: WARNING invalid source config" % label)
            lines.append("")
            continue
        ids, warn = radar_reddit.fetch_show_hn_repo_ids() if hn else radar_reddit.fetch_reddit_repo_ids(slug)
        if warn:
            lines.append("- %s: WARNING %s (skipped or empty)" % (title, warn))
            lines.append("")
            continue
        rows = []
        for repo_id in ids:
            if budget_left(cfg) <= 0:
                rows.append("- stopped at the GitHub call budget")
                break
            if repo_id in known or repo_id in seen or repo_id in comm_seen:
                continue
            r = vet_repo_id(repo_id, cfg, known, seen)
            if r:
                comm_seen.add(repo_id)
                seen.add(r["full_name"].lower())
                rows.append("- %s (runtime-candidate via %s)" % (r["full_name"], title))
        lines += ["### %s (serves: %s)" % (title, src.get("serves", "")), ""] + (rows or ["- none new after vetting"]) + [""]

    lines += ["## 3. Drift in adopted, adapted or studied entries", ""]
    drift = []
    f2 = calls["fail"]
    for e in led["entries"]:
        if calls["ok"] + calls["fail"] >= cfg["max_calls"]:
            drift.append("- stopped at the call budget; rerun later")
            break
        if e.get("disposition") not in ("adopt", "adapt", "study") or "/" not in str(e.get("id", "")):
            continue
        r = get("/repos/" + e["id"])
        if not isinstance(r, dict) or r.get("private") is not False:
            continue
        if r.get("archived"):
            drift.append("- %s: archived upstream" % e["id"])
        elif (r.get("full_name") or "").lower() != e["id"].lower():
            drift.append("- %s: renamed to %s" % (e["id"], r.get("full_name")))
        elif days_since(r.get("pushed_at")) > STALE_DAYS:
            drift.append("- %s: no push since %s" % (e["id"], (r.get("pushed_at") or "unknown")[:10]))
        if calls["ok"] + calls["fail"] >= cfg["max_calls"]:
            drift.append("- stopped at the call budget; rerun later")
            break
    lines += (drift or ["- none"]) + (["- UNCHECKED: %d lookups failed; the list above may be incomplete" % (calls["fail"] - f2)] if calls["fail"] > f2 else []) + [""]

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
    lines += (pins or ["- all checked pins match the latest release"]) + (["- UNCHECKED: %d release lookups failed" % (calls["fail"] - f3)] if calls["fail"] > f3 else []) + [""]

    lines += ["API calls: %d ok, %d failed." % (calls["ok"], calls["fail"])]
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print("wrote %s: %d new candidates, %d drift, %d pin updates, %d calls failed" % (out, len(seen), len(drift), len(pins), calls["fail"]))
    return 2 if calls["ok"] == 0 and calls["fail"] else 0


if __name__ == "__main__":
    sys.exit(main())
