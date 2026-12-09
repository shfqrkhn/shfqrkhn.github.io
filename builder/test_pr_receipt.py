"""check_pr_receipt.py warns on a missing Receipt heading; exits 0 always."""
import json
import os
import subprocess
import sys
import tempfile

OM = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(OM)
CHK = os.path.join(ROOT, "site", "scripts", "check_pr_receipt.py")


def run(body=None, event_path=None):
    env = {k: v for k, v in os.environ.items() if k not in ("GITHUB_EVENT_PATH", "PROTECTED_PATH_PR_BODY")}
    if event_path:
        env["GITHUB_EVENT_PATH"] = event_path
    elif body is not None:
        env["PROTECTED_PATH_PR_BODY"] = body
    return subprocess.run([sys.executable, CHK], env=env, capture_output=True, text=True)


def main():
    bad = []
    if run().returncode != 0:
        bad.append("non-PR must exit 0")
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump({"pull_request": {"body": "## What changed\n\nx\n"}}, f)
        path = f.name
    try:
        r = run(event_path=path)
        if r.returncode != 0 or "WARN" not in (r.stdout + r.stderr):
            bad.append("missing Receipt must warn and exit 0")
        good = "## Receipt\n\n**Delivered:** x\n<!-- CURSOR_AGENT_PR_BODY_END -->"
        json.dump({"pull_request": {"body": good}}, open(path, "w", encoding="utf-8"))
        r2 = run(event_path=path)
        if r2.returncode != 0 or "OK" not in r2.stdout:
            bad.append("Receipt present must OK")
    finally:
        os.unlink(path)
    if bad:
        print("FAIL " + "; ".join(bad))
        return 1
    print("OK pr receipt warn gate")
    return 0


if __name__ == "__main__":
    sys.exit(main())