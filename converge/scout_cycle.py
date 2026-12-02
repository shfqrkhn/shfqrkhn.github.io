"""On-demand scouting cycle: mechanical checks only. Read-only on sources; writes a report file.

Usage (repository root): python converge/scout_cycle.py [--out PATH] [--max-repo-lookups N]
Uses the public GitHub API with GITHUB_TOKEN when set (never printed). Never clones or runs candidates.
Sections: vendored pins, SourceSifter ledger drift, size and budget hints, sprawl gate, SourceSifter search leads (sample)."""
import datetime
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OM = os.path.join(ROOT, "builder")
OUT = os.path.join(ROOT, "site")
API = "https://api.github.com"
TOKEN = os.environ.get("GITHUB_TOKEN", "")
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
    req = urllib.request.Request(API + path, headers={"Accept": "application/vnd.github+json", "User-Agent": "scout-cycle"})
    if TOKEN:
        req.add_header("Authorization", "Bearer " + TOKEN)
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            calls["ok"] += 1
            return json.load(r)
    except Exception:
        calls["fail"] += 1
        return None


def hub_bytes():
    p = os.path.join(OUT, "index.html")
    return os.path.getsize(p) if os.path.isfile(p) else None


def largest_apps(limit=5):
    rows = []
    for kind in ("apps", "tools", "games", "guides", "recipes", "courses", "references"):
        d = os.path.join(OUT, kind)
        if not os.path.isdir(d):
            continue
        for slug in os.listdir(d):
            f = os.path.join(d, slug, "index.html")
            if os.path.isfile(f):
                rows.append((os.path.getsize(f), "%s/%s" % (kind, slug)))
    rows.sort(reverse=True)
    return rows[:limit]


def vendored_tabler():
    mpath = os.path.join(OM, "icons", "tabler", "manifest.json")
    if not os.path.isfile(mpath):
        return ["Tabler manifest missing (run builder/fetch_tabler.py)"]
    m = json.load(open(mpath, encoding="utf-8"))
    rows = ["Tabler Icons release %s, commit %s, %d files" % (m.get("release"), (m.get("commit") or "")[:12], len(m.get("files") or {}))]
    r = get("/repos/tabler/tabler-icons")
    if r and r.get("archived"):
        rows.append("WARN: tabler/tabler-icons is archived on GitHub")
    return rows


def ledger_recheck(max_n):
    led = json.load(open(os.path.join(ROOT, "converge", "sourcesifter-ledger.json"), encoding="utf-8"))
    adopt, reject, watch = [], [], []
    n = 0
    for e in led.get("entries", []):
        if calls["ok"] + calls["fail"] >= max_n:
            watch.append("- stopped at lookup budget (%d)" % max_n)
            break
        disp = e.get("disposition")
        eid = str(e.get("id", ""))
        if disp not in ("adopt", "adapt", "study") or "/" not in eid:
            continue
        n += 1
        r = get("/repos/" + eid)
        if r is None:
            watch.append("- %s: unchecked (API error)" % eid)
            continue
        lic = (r.get("license") or {}).get("spdx_id") or "NONE"
        if RUNTIME_COPYLEFT.match(lic or "") and disp in ("adopt", "adapt"):
            reject.append("- %s: %s licence blocks runtime vendoring (%s)" % (eid, lic, disp))
        elif r.get("archived"):
            watch.append("- %s: archived upstream (%s)" % (eid, disp))
        elif lic in ("NONE", "NOASSERTION"):
            watch.append("- %s: licence unclear (%s)" % (eid, disp))
    return adopt, reject, watch, n


def sprawl_gate():
    if not os.path.isdir(OUT):
        return ["site/ not built: run python builder/build.py first"], 1
    r = subprocess.run(
        [sys.executable, "-B", os.path.join(OUT, "scripts", "check_sprawl.py")],
        capture_output=True,
        text=True,
        cwd=ROOT,
    )
    return (r.stdout + r.stderr).strip().splitlines() or ["(no output)"], r.returncode


def sample_leads():
    cfg = json.load(open(os.path.join(ROOT, "converge", "sourcesifter-queries.json"), encoding="utf-8"))
    led = {str(e.get("id", "")).lower() for e in json.load(open(os.path.join(ROOT, "converge", "sourcesifter-ledger.json"), encoding="utf-8"))["entries"]}
    rows = []
    for q in cfg.get("queries", [])[:3]:
        if calls["ok"] + calls["fail"] >= cfg.get("max_calls", 80):
            break
        qs = "%s pushed:>%s stars:>=%d archived:false" % (
            q["q"],
            (datetime.date.today() - datetime.timedelta(days=180)).isoformat(),
            cfg.get("min_stars", 50),
        )
        res = get("/search/repositories?" + urllib.parse.urlencode({"q": qs, "sort": "stars", "per_page": 3}))
        for r in (res or {}).get("items") or []:
            fid = (r.get("full_name") or "").lower()
            lic = (r.get("license") or {}).get("spdx_id") or "NONE"
            if fid in led or lic in ("NONE", "NOASSERTION") or RUNTIME_COPYLEFT.match(lic or ""):
                continue
            if lic in PERMISSIVE:
                rows.append("- WATCH %s (%s, %s stars): sample lead for %s" % (r["full_name"], lic, r.get("stargazers_count"), q.get("name")))
    return rows or ["- none (or API budget exhausted)"]


def main():
    out = os.path.join(ROOT, "converge", "receipts", "scout-report.md")
    max_n = 120
    args = sys.argv[1:]
    if "--out" in args:
        out = args[args.index("--out") + 1]
    if "--max-repo-lookups" in args and args[args.index("--max-repo-lookups") + 1].isdigit():
        max_n = int(args[args.index("--max-repo-lookups") + 1])

    lines = [
        "# Scouting cycle report",
        "",
        "Generated %s. Mechanical pass only; an agent decides adopt, reject or watch using converge/SOURCESIFTER.md."
        % datetime.date.today().isoformat(),
        "",
        "## 1. Vendored dependencies",
        "",
    ]
    lines += ["- " + x for x in vendored_tabler()] + [""]

    lines += ["## 2. Size and budgets", ""]
    hb = hub_bytes()
    if hb is not None:
        flag = "OVER" if hb > 307_200 else "ok"
        lines.append("- Hub index.html: %d bytes (%s, budget 300 KB)" % (hb, flag))
    for sz, path in largest_apps():
        flag = "OVER" if sz > 3_145_728 else "ok"
        lines.append("- %s: %d bytes (%s, app budget 3 MB)" % (path, sz, flag))
    lines.append("")

    lines += ["## 3. Sprawl gate", ""]
    sg, code = sprawl_gate()
    lines += ["- " + x for x in sg] + [""]
    if code:
        lines.append("Sprawl gate failed; fix before adding pages.")
    lines.append("")

    lines += ["## 4. SourceSifter ledger recheck (adopt, adapt, study)", ""]
    adopt, reject, watch, n = ledger_recheck(max_n)
    lines += (["### Reject (licence or policy)"] + (reject or ["- none"]) + [""] if reject else ["- none rejected this pass", ""])
    lines += (["### Watch (archived, unclear licence, or budget stop)"] + (watch[:40] or ["- none"]) + [""])
    lines.append("Looked up %d ledger repos (%d API ok, %d failed)." % (n, calls["ok"], calls["fail"]))
    lines.append("")

    lines += ["## 5. Sample search leads (permissive licence)", ""]
    lines += sample_leads() + [""]

    lines += [
        "## Agent next steps",
        "",
        "1. Search order: this repo, SourceSifter, then primary sources (MDN, Baseline, vendor docs).",
        "2. Vet candidates without cloning untrusted code; record in converge/sourcesifter-ledger.json.",
        "3. Prefer fold-ins over new apps; new apps need registry new_app_justification and sprawl-baseline page_ids update.",
        "4. Skip work already in flight: FileFoundry, PuzzleParlour, RiffReady, and assigned fold-ins.",
        "",
    ]

    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    open(out, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print("wrote %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main())