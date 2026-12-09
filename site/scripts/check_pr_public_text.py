"""Warn on cloud agent ids in PR title, authored PR body, and added doc lines (V-08)."""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
AGENT_BC = re.compile(r"\bbc-[0-9a-f]{8}\b", re.I)
PLAN_CODE = re.compile(r"\b(?:[A-Z]{1,6}\s*)?[A-Z]\d{2}\b")
PRIVATE_SRC = re.compile(r"private-omnevum|/workspace/private", re.I)
BODY_END = "<!-- CURSOR_AGENT_PR_BODY_END -->"


def _scan_text(label, text, warns):
    if not text:
        return
    if AGENT_BC.search(text):
        warns.append("%s: cloud agent id" % label)
    if PLAN_CODE.search(text):
        warns.append("%s: internal plan code pattern" % label)
    if PRIVATE_SRC.search(text):
        warns.append("%s: private source citation" % label)


def _event_pr():
    path = os.environ.get("GITHUB_EVENT_PATH", "").strip()
    if not path or not os.path.isfile(path):
        return None, None
    try:
        data = json.loads(open(path, encoding="utf-8").read())
    except (OSError, json.JSONDecodeError):
        return None, None
    pr = data.get("pull_request") or {}
    return (pr.get("title") or "").strip(), (pr.get("body") or "").strip()


def _authored_body(body):
    if not body:
        return ""
    if BODY_END in body:
        return body.split(BODY_END, 1)[0]
    return body


def _added_lines(base, head):
    r = subprocess.run(
        ["git", "diff", "--unified=0", "%s...%s" % (base, head), "--", "*.md"],
        capture_output=True,
        text=True,
        cwd=ROOT,
    )
    if r.returncode != 0:
        print("WARN pr public text: diff unavailable")
        return []
    lines = []
    for ln in r.stdout.splitlines():
        if ln.startswith("+++ b/"):
            continue
        if ln.startswith("+") and not ln.startswith("+++"):
            lines.append(ln[1:])
    return lines


def main():
    warns = []
    title, body = _event_pr()
    _scan_text("PR title", title, warns)
    authored = _authored_body(body)
    _scan_text("PR body (above agent footer)", authored, warns)
    base = os.environ.get("BASE_REF", "origin/main")
    if not base.startswith("origin/"):
        base = "origin/" + base
    for ln in _added_lines(base, "HEAD"):
        if AGENT_BC.search(ln):
            warns.append("added Markdown line: cloud agent id")
        elif PLAN_CODE.search(ln):
            warns.append("added Markdown line: plan code")
        elif PRIVATE_SRC.search(ln):
            warns.append("added Markdown line: private source")
    warns = list(dict.fromkeys(warns))
    if warns:
        for w in warns:
            print("WARN pr public text:", w)
        summary = os.environ.get("GITHUB_STEP_SUMMARY")
        if summary:
            with open(summary, "a", encoding="utf-8") as out:
                out.write("\n## PR public text (warn)\n\n")
                for w in warns:
                    out.write("- %s\n" % w)
    else:
        print("pr public text: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
