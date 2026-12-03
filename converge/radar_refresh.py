"""RepoRadar refresh: find what is new or changed upstream and write a review report. Read-only; never edits the ledger or any page.

Usage (repository root): python converge/radar_refresh.py [--out converge/receipts/radar-report.md] [--max-queries N]
Uses only the standard library and the public GitHub API (set GITHUB_TOKEN for a higher rate limit; it is never printed).
Three checks:
  1. NEW: popular, recently pushed, openly licensed repositories for each query in converge/radar-queries.json that the ledger does not know.
  2. REDDIT and other public feeds: GitHub repo links only (no titles or usernames in the report).
  3. GITHUB INDEXES: README link harvest from configured awesome-lists (raw README, capped vetting per source).
  4. DRIFT: ledger entries marked adopt, adapt or study that are now archived, renamed or stale (no push for 18 months).
  5. PINS: GitHub Actions pinned in .github/workflows whose latest release tag differs from the pinned comment.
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
import radar_feeds
import radar_reddit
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


def vet_repo_link_batch(repo_ids, via_label, cfg, known, seen, link_seen):
    cap = int(cfg.get("max_vet_per_link_source") or 12)
    rows = []
    n = 0
    for repo_id in repo_ids:
        if budget_left(cfg) <= 0:
            rows.append("- stopped at the GitHub call budget")
            break
        if repo_id in known or repo_id in seen or repo_id in link_seen:
            continue
        if n >= cap:
            rows.append("- stopped at per-source vet cap (%d)" % cap)
            break
        r = vet_repo_id(repo_id, cfg, known, seen)
        if r:
            link_seen.add(repo_id)
            seen.add(repo_id)
            n += 1
            rows.append("- %s (via %s)" % (r["full_name"], via_label))
    return rows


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
        if not q.get("q") or not q.get("name"):
            continue
        if calls["ok"] + calls["fail"] >= cfg["max_calls"]:
            break
        qs = "%s pushed:>%s stars:>=%d archived:false" % (q["q"], (datetime.date.today() - datetime.timedelta(days=180)).isoformat(), cfg["min_stars"])
        res = get("/search/repositories?" + urllib.parse.urlencode({"q": qs, "sort": "stars", "order": "desc", "per_page": cfg["per_query"]}))
        rows = []
        for r in ((res if isinstance(res, dict) else {}).get("items") or []):
            if not r.get("full_name"):
                continue
            fid = r["full_name"].lower()
            lic = (r.get("license") or {}).get("spdx_id") or "NONE"
            if fid in known or fid in seen or lic in ("NONE", "NOASSERTION"):
                continue
            seen.add(fid)
            rows.append("- %s (%s stars, %s, pushed %s): `%s`" % (r["full_name"], r.get("stargazers_count", "?"), lic, (r.get("pushed_at") or "unknown")[:10], re.sub(r"[`\s]+", " ", str(r.get("description") or ""))[:100]))
        lines += ["### %s (serves: %s)" % (q["name"], q.get("serves", "")), ""] + (rows or ["- none new" if res is not None else "- UNCHECKED: the search call failed (rate limit or network); rerun later"]) + [""]

    lines += ["## 2. Reddit community sources", ""]
    community = cfg.get("community_sources") or []
    link_seen = set()
    for src in community:
        slug = radar_reddit.subreddit_slug(src)
        label = slug or src.get("name") or "unknown"
        if not slug:
            lines.append("- r/%s: WARNING invalid source config" % label)
            lines.append("")
            continue
        ids, warn = radar_reddit.fetch_reddit_repo_ids(slug)
        if warn:
            lines.append("- r/%s: WARNING %s (skipped or empty)" % (label, warn))
            lines.append("")
            continue
        rows = vet_repo_link_batch(ids, "r/%s" % label, cfg, known, seen, link_seen)
        lines += ["### r/%s (serves: %s)" % (label, src.get("serves", "")), ""] + (rows or ["- none new after vetting"]) + [""]

    lines += ["## 3. Public feeds", ""]
    for src in cfg.get("feed_sources") or []:
        name = src.get("name") or "feed"
        kind = (src.get("kind") or "rss").lower()
        if kind == "hn_show":
            ids, warn = radar_feeds.fetch_hn_show_repo_ids()
        elif kind == "rss" and src.get("url"):
            ids, warn = radar_feeds.fetch_feed_repo_ids(src["url"])
        else:
            lines.append("- %s: WARNING invalid feed config" % name)
            lines.append("")
            continue
        if warn:
            lines.append("- %s: WARNING %s (skipped or empty)" % (name, warn))
            lines.append("")
            continue
        via = name if kind != "rss" else (src.get("url") or name)
        rows = vet_repo_link_batch(ids, via, cfg, known, seen, link_seen)
        lines += ["### %s (serves: %s)" % (name, src.get("serves", "")), ""] + (rows or ["- none new after vetting"]) + [""]

    lines += ["## 4. GitHub README indexes", ""]
    for src in cfg.get("github_index_sources") or []:
        repo_id = str(src.get("id") or "").strip().lower()
        if "/" not in repo_id:
            lines.append("- %s: WARNING invalid index id" % (src.get("name") or repo_id))
            lines.append("")
            continue
        ids, warn = radar_feeds.fetch_github_readme_repo_ids(repo_id, src.get("branch"))
        if warn:
            lines.append("- %s: WARNING %s" % (repo_id, warn))
            lines.append("")
            continue
        rows = vet_repo_link_batch(ids, "readme:%s" % repo_id, cfg, known, seen, link_seen)
        lines += ["### %s (serves: %s)" % (repo_id, src.get("serves", "")), ""] + (rows or ["- none new after vetting"]) + [""]

    lines += ["## 5. Drift in adopted, adapted or studied entries", ""]
    drift = []
    f2 = calls["fail"]
    for e in led["entries"]:
        if calls["ok"] + calls["fail"] >= cfg["max_calls"]:
            drift.append("- stopped at the call budget; rerun later")
            break
        if e.get("disposition") not in ("adopt", "adapt", "study") or "/" not in str(e.get("id", "")):
            continue
        r = get("/repos/" + e["id"])
        if r is None:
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

    lines += ["## 6. Pinned actions", ""]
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
