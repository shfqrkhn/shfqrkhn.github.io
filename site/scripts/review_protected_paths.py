"""Protected-path diff review vs merge base. CI runs a copy from the base branch when possible."""
import argparse
import fnmatch
import json
import os
import re
import subprocess
import sys

PROTECTED = (
    ".github/**",
    "site/scripts/check_*.py",
    "builder/gates*",
    "builder/guardrails_baseline.json",
    "builder/protected_diff_rules.json",
    "builder/actions_allowlist.json",
    ".gitleaks.toml",
    "AGENTS.md",
)
FORBIDDEN_IN_DIFF = (
    re.compile(r"^\+\s*pull_request_target\b", re.M),
    re.compile(r"^\+\s*workflow_run\b", re.M),
    re.compile(r"^\+\s*permissions:\s*write-all\b", re.M),
    re.compile(r"^\+\s*contents:\s*write-all\b", re.M),
)
GATE_DROP = re.compile(r'^-\s*"check_guardrails\.py"')


def repo_root():
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def is_protected(rel):
    rel = rel.replace("\\", "/")
    for pat in PROTECTED:
        if fnmatch.fnmatch(rel, pat):
            return True
    return False


def load_rules(home):
    path = os.path.join(home, "builder", "protected_diff_rules.json")
    data = json.loads(open(path, encoding="utf-8").read())
    return data.get("threshold_files", []), data.get("forbidden_addition_patterns", [])


def git_lines(args):
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode:
        print(r.stderr or r.stdout)
        return None
    return r.stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True, help="merge base ref, e.g. origin/main")
    ap.add_argument("--head", default="HEAD")
    ap.add_argument("--root", default=repo_root())
    args = ap.parse_args()
    os.chdir(args.root)
    threshold_files, extra_patterns = load_rules(args.root)
    rules = list(FORBIDDEN_IN_DIFF) + [re.compile(p, re.M) for p in extra_patterns]
    names = git_lines(["git", "diff", "--name-only", f"{args.base}...{args.head}"])
    if names is None:
        return 1
    protected = [ln.strip() for ln in names.splitlines() if ln.strip() and is_protected(ln.strip())]
    problems = []
    owner_notice = []
    for path in protected:
        diff = git_lines(["git", "diff", f"{args.base}...{args.head}", "--", path])
        if diff is None:
            problems.append("cannot diff %s" % path)
            continue
        rel = path.replace("\\", "/")
        if rel in threshold_files:
            owner_notice.append(rel)
        for rx in rules:
            if rx.search(diff):
                problems.append("%s: forbidden addition in diff (%s)" % (path, rx.pattern))
        if path == "builder/build.py" and GATE_DROP.search(diff):
            problems.append("builder/build.py: cannot drop check_guardrails.py from gate list")
        if rel == "site/scripts/check_docs.py":
            old = {m.group(1): int(m.group(2)) for m in re.finditer(r'^-\s*"([^"]+)":\s*\(\s*(\d+)', diff, re.M)}
            for m in re.finditer(r'^\+\s*"([^"]+)":\s*\(\s*(\d+)', diff, re.M):
                k, new = m.group(1), int(m.group(2))
                if k in old and new > old[k]:
                    problems.append("%s: budget raised for %s (%d -> %d); trim or link instead" % (path, k, old[k], new))
        if rel == "builder/actions_allowlist.json" and re.search(r'^\+\s*"[^"]+":\s*\[', diff, re.M):
            owner_notice.append("actions_allowlist addition")
    if problems:
        print("\n".join("FAIL " + p for p in problems))
        print("protected-path diff review: %d problem(s)" % len(problems))
        return 1
    if owner_notice:
        print("OWNER_NOTICE protected-path merge: threshold or allowlist touch (%s); independent check passed." % ", ".join(sorted(set(owner_notice))))
    if protected:
        print("protected-path diff review: OK (%s)" % ", ".join(protected))
    else:
        print("protected-path diff review: no protected paths changed")
    return 0


if __name__ == "__main__":
    sys.exit(main())