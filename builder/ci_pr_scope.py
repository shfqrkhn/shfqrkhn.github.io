"""CI path scope for pull requests: full suite vs partial browser shards.

Writes GitHub Actions outputs when GITHUB_OUTPUT is set:
  full_suite   true when hub, builder core, registry, shared scripts, or workflows changed
  browser_shards   comma list 0..3 to run (always includes 0 when any browser tests run)
Exit 0. Run from repo root: python builder/ci_pr_scope.py --base origin/main
"""
import argparse
import json
import os
import re
import subprocess
import sys

HOME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OM = os.path.join(HOME, "builder")
sys.path.insert(0, OM)
from paths import APPS_DIR  # noqa: E402

FULL_PREFIXES = (
    "builder/build.py",
    "builder/paths.py",
    "builder/registry.json",
    "builder/sw.template.js",
    "builder/icons",
    "builder/topics.json",
    "builder/brand.json",
    "builder/today_data.json",
    "builder/freshness.json",
    "builder/vendor_inline.py",
    "sources/engine/",
    "sources/kit/",
    "sources/vendor/",
    "site/scripts/",
    "site/content/",
    "docs/PRIVACY.md",
    ".github/workflows/",
)

KINDS_BY_SHARD = (
    frozenset({"apps", "courses"}),
    frozenset({"games", "guides"}),
    frozenset({"recipes", "references"}),
    frozenset({"tools"}),
)


def git_diff_names(base: str):
    r = subprocess.run(
        ["git", "diff", "--name-only", base + "...HEAD"],
        capture_output=True,
        text=True,
        cwd=HOME,
    )
    if r.returncode != 0:
        r = subprocess.run(
            ["git", "diff", "--name-only", base, "HEAD"],
            capture_output=True,
            text=True,
            cwd=HOME,
        )
    return [ln.strip() for ln in r.stdout.splitlines() if ln.strip()]


def slug_from_app_path(path: str):
    base = os.path.basename(path)
    m = re.match(r"[A-Z]+-[A-Z]+-(.+?)-v[\d.]+\.html$", base, re.I)
    return m.group(1).lower() if m else None


def kind_for_slug(slug: str):
    reg = json.load(open(os.path.join(OM, "registry.json"), encoding="utf-8"))
    for p in reg["pages"]:
        if p.get("slug") == slug:
            return p.get("kind", "apps")
    return "apps"


def shards_for_kinds(kinds):
    out = set()
    for shard, ks in enumerate(KINDS_BY_SHARD):
        if kinds & ks:
            out.add(shard)
    return out or {0, 1, 2, 3}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="origin/main")
    args = ap.parse_args()
    names = git_diff_names(args.base)
    full = not names or any(
        n == p or n.startswith(p) for n in names for p in FULL_PREFIXES
    )
    kinds = set()
    for n in names:
        if n.startswith("sources/apps/") and n.endswith(".html"):
            slug = slug_from_app_path(n)
            if slug:
                kinds.add(kind_for_slug(slug))
        if n.startswith("sources/") and "/riffready/" in n:
            kinds.add("apps")
    shards = [0, 1, 2, 3] if full else sorted(shards_for_kinds(kinds) | {0})
    shards_json = json.dumps(shards)
    run_pw_extras = full or any(
        n.startswith("site/scripts/personalize") or "sw.template" in n or n.endswith("sw.js")
        for n in names
    )
    out = os.environ.get("GITHUB_OUTPUT", "")
    lines = {
        "full_suite": "true" if full else "false",
        "browser_shards": ",".join(str(s) for s in shards),
        "browser_shards_json": shards_json,
        "run_playwright_extras": "true" if run_pw_extras else "false",
    }
    if out:
        with open(out, "a", encoding="utf-8") as fh:
            for k, v in lines.items():
                fh.write("%s=%s\n" % (k, v))
    print("ci scope: full_suite=%s browser_shards=%s extras=%s" % (lines["full_suite"], lines["browser_shards"], lines["run_playwright_extras"]))
    print("changed files: %d" % len(names))


if __name__ == "__main__":
    main()