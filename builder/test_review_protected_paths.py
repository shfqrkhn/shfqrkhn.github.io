"""Protected-path review: budget raises need PR justification, not an automatic fail (bug hunt MED 15)."""
import os
import subprocess
import sys
import tempfile

OM = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(OM)
REV = os.path.join(ROOT, "site", "scripts", "review_protected_paths.py")


def _noreply_email():
    return "+".join(("41898282", "shfqrkhn")) + "@" + "users.noreply.github.com"


def run_review(root, rev, base, head, body=""):
    env = {k: v for k, v in os.environ.items() if k != "GITHUB_EVENT_PATH"}
    env["PROTECTED_PATH_PR_BODY"] = body
    return subprocess.run(
        [sys.executable, rev, "--base", base, "--head", head, "--root", root],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
    )


def main():
    bad = []
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["git", "init", "-q"], cwd=t, check=True)
        subprocess.run(["git", "config", "user.email", _noreply_email()], cwd=t, check=True)
        subprocess.run(["git", "config", "user.name", "shfqrkhn"], cwd=t, check=True)
        os.makedirs(os.path.join(t, "site", "scripts"), exist_ok=True)
        os.makedirs(os.path.join(t, "builder"), exist_ok=True)
        rev_copy = os.path.join(t, "site", "scripts", "review_protected_paths.py")
        with open(REV, encoding="utf-8") as f:
            open(rev_copy, "w", encoding="utf-8").write(f.read())
        docs = os.path.join(t, "site", "scripts", "check_docs.py")
        rules = os.path.join(t, "builder", "protected_diff_rules.json")
        baseline = os.path.join(t, "builder", "guardrails_baseline.json")
        open(baseline, "w", encoding="utf-8").write('{"x":1}')
        open(rules, "w", encoding="utf-8").write('{"version":1,"threshold_files":["site/scripts/check_docs.py"],"forbidden_addition_patterns":[]}')
        open(docs, "w", encoding="utf-8").write(
            'DOCS = {\n    "README.md": (6000, 10, 18),\n}\n'
        )
        subprocess.run(["git", "add", "-A"], cwd=t, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "base"], cwd=t, check=True)
        subprocess.run(["git", "branch", "-M", "main"], cwd=t, check=True)
        text = open(docs, encoding="utf-8").read().replace("6000", "9000")
        open(docs, "w", encoding="utf-8").write(text)
        subprocess.run(["git", "add", docs], cwd=t, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "raise"], cwd=t, check=True)
        base_sha = subprocess.check_output(["git", "rev-parse", "HEAD~1"], cwd=t, text=True).strip()
        r0 = run_review(t, rev_copy, base_sha, "HEAD", "")
        if r0.returncode == 0:
            bad.append("budget raise without PR body must fail")
        elif "justification" not in (r0.stdout + r0.stderr):
            bad.append("missing justification message on budget raise")
        justify = "## Budget and rollback\n\nMeasured size 9100 bytes; README router text expanded for P-11."
        r1 = run_review(t, rev_copy, base_sha, "HEAD", justify)
        if r1.returncode != 0:
            bad.append("budget raise with justification must pass: " + (r1.stdout + r1.stderr)[-400:])
        if "OWNER_NOTICE" not in (r1.stdout + r1.stderr):
            bad.append("budget raise should OWNER_NOTICE")

    if bad:
        print("\n".join("FAIL " + b for b in bad))
        return 1
    print("OK review_protected_paths budget justification")
    return 0


if __name__ == "__main__":
    os.chdir(ROOT)
    sys.exit(main())