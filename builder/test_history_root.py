"""Tests for check_history_root: only one root commit may exist in what is checked or pushed."""
import os
import subprocess
import sys
import tempfile

OM = os.path.dirname(os.path.abspath(__file__))
GATE = os.path.join(os.path.dirname(OM), "site", "scripts", "check_history_root.py")


def git(d, *args):
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t"}
    return subprocess.run(["git", *args], cwd=d, env=env, capture_output=True, text=True, check=True).stdout.strip()


def gate(d, root, *args, stdin=""):
    return subprocess.run([sys.executable, GATE, "--root", root, *args], cwd=d, input=stdin, capture_output=True, text=True)


def main():
    with tempfile.TemporaryDirectory() as d:
        git(d, "init", "-b", "main")
        git(d, "commit", "--allow-empty", "-m", "start")
        root = git(d, "rev-parse", "HEAD")
        git(d, "commit", "--allow-empty", "-m", "next")
        good = git(d, "rev-parse", "HEAD")
        git(d, "checkout", "--orphan", "old")
        git(d, "commit", "--allow-empty", "-m", "old start")
        old = git(d, "rev-parse", "HEAD")
        git(d, "checkout", "main")

        r = gate(d, root)
        assert r.returncode == 0, r.stdout + r.stderr
        zero = "0" * 40
        r = gate(d, root, "--pre-push", stdin="a %s b %s\n(delete) %s c %s\n" % (good, zero, zero, good))
        assert r.returncode == 0, r.stdout + r.stderr
        r = gate(d, root, "--pre-push", stdin="a %s b %s\n" % (old, zero))
        assert r.returncode == 1, "old history push must fail: " + r.stdout + r.stderr
        git(d, "merge", "--allow-unrelated-histories", "-m", "join", "old")
        r = gate(d, root)
        assert r.returncode == 1, "joined histories must fail: " + r.stdout + r.stderr
        with tempfile.TemporaryDirectory() as s:
            git(s, "clone", "--depth", "1", "file://" + d.replace(os.sep, "/"), "c")
            r = gate(os.path.join(s, "c"), root)
            assert r.returncode == 1 and "shallow" in r.stdout, r.stdout + r.stderr
    print("test_history_root: OK")


if __name__ == "__main__":
    main()
