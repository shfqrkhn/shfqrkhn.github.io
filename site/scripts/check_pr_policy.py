"""Agent rules 2 and 4: PR base must be main; warn on oversized diffs; fail on rename plus content mix."""
import json
import os
import re
import subprocess
import sys

HOME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WARN_FILES = 40
WARN_LINES = 3000


def load_event():
    path = os.environ.get("GITHUB_EVENT_PATH")
    if not path or not os.path.isfile(path):
        return None
    try:
        return json.load(open(path, encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


def git_lines(base_ref, head):
    r = subprocess.run(
        ["git", "diff", "--numstat", "%s...%s" % (base_ref, head)],
        capture_output=True,
        text=True,
        cwd=HOME,
    )
    if r.returncode != 0:
        return None, None
    files, ins, dele = 0, 0, 0
    for line in r.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        files += 1
        if parts[0] != "-":
            ins += int(parts[0])
        if parts[1] != "-":
            dele += int(parts[1])
    return files, ins + dele


def git_names(base_ref, head):
    r = subprocess.run(
        ["git", "diff", "--name-only", "%s...%s" % (base_ref, head)],
        capture_output=True,
        text=True,
        cwd=HOME,
    )
    if r.returncode != 0:
        return []
    return [ln.strip().replace("\\", "/") for ln in r.stdout.splitlines() if ln.strip()]


def rename_content_mix(files, base_ref, head):
    has_registry = "builder/registry.json" in files
    has_rename_tool = "builder/rename.py" in files
    app_sources = [f for f in files if f.startswith("sources/apps/") and f.endswith(".html")]
    if not app_sources:
        return None
    if not (has_registry or has_rename_tool):
        return None
    r = subprocess.run(
        ["git", "diff", "%s...%s" % (base_ref, head), "--", "builder/registry.json"],
        capture_output=True,
        text=True,
        cwd=HOME,
    )
    if r.returncode != 0:
        return None
    # A rename removes the old slug/title/former_names/aliases value, or adds a non-empty former_names/aliases list to an existing row.
    # A brand-new registry row only adds lines, so it is not a rename and must not trip this rule.
    renamed = re.search(r'^-\s*"(slug|title|former_names|aliases)"', r.stdout, re.M) or re.search(
        r'^\+\s*"(former_names|aliases)"\s*:\s*\[\s*"', r.stdout, re.M)
    if not renamed:
        return None
    for src in app_sources:
        dr = subprocess.run(
            ["git", "diff", "%s...%s" % (base_ref, head), "--", src],
            capture_output=True,
            text=True,
            cwd=HOME,
        )
        if dr.returncode == 0 and dr.stdout.strip():
            return src
    return None


def append_summary(lines):
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not path:
        return
    with open(path, "a", encoding="utf-8") as out:
        out.write("\n## PR policy (agent rules 2, 4)\n\n")
        for line in lines:
            out.write("- %s\n" % line)


def main():
    event = load_event()
    if not event or event.get("pull_request") is None:
        print("pr policy gate: OK (not a pull_request event)")
        return 0
    pr = event["pull_request"]
    base_ref = pr.get("base", {}).get("ref", "")
    if base_ref != "main":
        print("FAIL rule 2: pull request base is %r; must be main" % base_ref)
        return 1
    head = pr.get("head", {}).get("ref", "HEAD")
    base_sha = "origin/" + base_ref
    files_n, line_n = git_lines(base_sha, "HEAD")
    notes = ["rule 2: base is main"]
    rc = 0
    if files_n is None:
        print("WARN pr policy: cannot diff against %s" % base_sha)
        return 0
    if files_n > WARN_FILES:
        notes.append("WARN rule 4: %d files changed (budget ~%d)" % (files_n, WARN_FILES))
    if line_n > WARN_LINES:
        notes.append("WARN rule 4: %d lines changed (budget ~%d)" % (line_n, WARN_LINES))
    names = git_names(base_sha, "HEAD")
    mix = rename_content_mix(names, base_sha, "HEAD")
    if mix:
        print("FAIL rule 4: registry rename fields changed with app content edit in %s" % mix)
        return 1
    for n in notes:
        print(n)
    if any("WARN" in n for n in notes):
        for n in notes:
            if n.startswith("WARN"):
                print(n)
        append_summary(notes)
    print("pr policy gate: OK (%d files, %d lines)" % (files_n, line_n))
    return rc


if __name__ == "__main__":
    sys.exit(main())