"""Warn when a PR body omits the Receipt section (R-03; lesson 16). Warn only; no hard fail yet."""
import json
import os
import re
import sys

BODY_END = "<!-- CURSOR_AGENT_PR_BODY_END -->"
RECEIPT = re.compile(r"(?m)^##\s+Receipt\s*$")


def load_event():
    path = os.environ.get("GITHUB_EVENT_PATH")
    if path and os.path.isfile(path):
        try:
            return json.load(open(path, encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return None
    body = os.environ.get("PROTECTED_PATH_PR_BODY")
    if body is not None:
        return {"pull_request": {"body": body}}
    return None


def authored_body(raw):
    if not raw:
        return ""
    if BODY_END in raw:
        return raw.split(BODY_END, 1)[0]
    return raw


def append_summary(msg):
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not path:
        return
    with open(path, "a", encoding="utf-8") as out:
        out.write("\n## PR Receipt (warn only)\n\n")
        out.write("- %s\n" % msg)
        out.write("- Add a `## Receipt` section per `.github/pull_request_template.md` (lesson 16).\n")


def main():
    event = load_event()
    if not event or event.get("pull_request") is None:
        print("pr receipt check: OK (not a pull_request event)")
        return 0
    body = authored_body((event.get("pull_request") or {}).get("body") or "")
    if RECEIPT.search(body):
        print("pr receipt check: OK (Receipt section present)")
        return 0
    msg = "WARN pr receipt (R-03): PR body above the agent footer is missing a ## Receipt section"
    print(msg)
    append_summary(msg)
    return 0


if __name__ == "__main__":
    sys.exit(main())