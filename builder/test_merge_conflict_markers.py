"""Merge conflict marker gate must fail on planted markers; fixtures stay exempt."""
import os
import subprocess
import sys
import tempfile

OM = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(OM)
CHK = os.path.join(ROOT, "site", "scripts", "check_merge_conflict_markers.py")


def _noreply_email():
    return "+".join(("41898282", "shfqrkhn")) + "@" + "users.noreply.github.com"


def run_chk(root):
    return subprocess.run(
        [sys.executable, CHK, "--root", root],
        capture_output=True,
        text=True,
    )


def main():
    bad = []
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["git", "init", "-q"], cwd=t, check=True)
        subprocess.run(["git", "config", "user.email", _noreply_email()], cwd=t, check=True)
        subprocess.run(["git", "config", "user.name", "shfqrkhn"], cwd=t, check=True)
        clean = os.path.join(t, "builder", "ok.py")
        os.makedirs(os.path.dirname(clean), exist_ok=True)
        open(clean, "w", encoding="utf-8").write("# clean\n")
        subprocess.run(["git", "add", "-A"], cwd=t, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "base"], cwd=t, check=True)
        if run_chk(t).returncode != 0:
            bad.append("clean tree must pass")
        planted = os.path.join(t, "builder", "broken.py")
        open(planted, "w", encoding="utf-8").write("<<<<<<< HEAD\nx\n=======\ny\n>>>>>>> other\n")
        subprocess.run(["git", "add", planted], cwd=t, check=True)
        r = run_chk(t)
        if r.returncode == 0:
            bad.append("planted marker must fail")
        elif "<<<<<<<" not in (r.stdout + r.stderr):
            bad.append("missing marker detail in output")
        fix = os.path.join(t, "builder", "fixtures", "merge_conflict_markers", "sample.txt")
        os.makedirs(os.path.dirname(fix), exist_ok=True)
        open(fix, "w", encoding="utf-8").write("<<<<<<< fixture\n")
        subprocess.run(["git", "add", fix], cwd=t, check=True)
        if run_chk(t).returncode == 0:
            bad.append("fixture path with marker must stay exempt")
    r0 = run_chk(ROOT)
    if r0.returncode != 0:
        bad.append("repository checkout must pass: " + r0.stdout[-200:])
    if bad:
        print("FAIL " + "; ".join(bad))
        return 1
    print("OK merge conflict marker gate")
    return 0


if __name__ == "__main__":
    sys.exit(main())