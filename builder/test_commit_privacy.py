"""Regression tests for check_commit_privacy (fixture names only)."""
import json
import os
import subprocess
import sys
import tempfile

OM = os.path.dirname(os.path.abspath(__file__))
GATE = os.path.join(os.path.dirname(OM), "site", "scripts", "check_commit_privacy.py")
FAKE = "Zephyr Quokka"


def fake_origin_main(d, base="main"):
    sha = subprocess.check_output(["git", "rev-parse", base], cwd=d, text=True).strip()
    subprocess.run(["git", "update-ref", "refs/remotes/origin/%s" % base, sha], cwd=d, check=True)


def run_repo(env_extra, setup):
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["git", "init", "-b", "main"], cwd=d, capture_output=True, check=True)
        subprocess.run(["git", "config", "user.email", "41898282+shfqrkhn@users.noreply.github.com"], cwd=d, check=True)
        subprocess.run(["git", "config", "user.name", "shfqrkhn"], cwd=d, check=True)
        open(os.path.join(d, "README.md"), "w").write("test\n")
        subprocess.run(["git", "add", "README.md"], cwd=d, check=True)
        subprocess.run(["git", "commit", "-m", "init"], cwd=d, check=True)
        subprocess.run(["git", "checkout", "-b", "feature"], cwd=d, check=True)
        setup(d)
        fake_origin_main(d)
        env = {
            **os.environ,
            "CI": "true",
            "PRIVACY_NAMES": FAKE,
            "GITHUB_EVENT_NAME": "pull_request",
            "GITHUB_BASE_REF": "main",
            "GITHUB_SHA": "HEAD",
        }
        env.update(env_extra)
        ev = {
            "pull_request": {
                "title": "Neutral title",
                "body": "No private names here.",
            }
        }
        ev_path = os.path.join(d, "event.json")
        json.dump(ev, open(ev_path, "w"))
        env["GITHUB_EVENT_PATH"] = ev_path
        return subprocess.run(
            [sys.executable, "-B", GATE],
            capture_output=True,
            text=True,
            cwd=d,
            env=env,
        )


def test_clean_commit():
    def setup(d):
        open(os.path.join(d, "touch.txt"), "w").write("x\n")
        subprocess.run(["git", "add", "touch.txt"], cwd=d, check=True)
        subprocess.run(["git", "commit", "-m", "chore: touch"], cwd=d, check=True)

    r = run_repo({}, setup)
    assert r.returncode == 0, r.stdout + r.stderr


def test_co_authored_trailer():
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["git", "init", "-b", "main"], cwd=d, capture_output=True, check=True)
        subprocess.run(["git", "config", "user.email", "41898282+shfqrkhn@users.noreply.github.com"], cwd=d, check=True)
        subprocess.run(["git", "config", "user.name", "shfqrkhn"], cwd=d, check=True)
        open(os.path.join(d, "README.md"), "w").write("t\n")
        subprocess.run(["git", "add", "README.md"], cwd=d, check=True)
        subprocess.run(["git", "commit", "-m", "init"], cwd=d, check=True)
        subprocess.run(["git", "checkout", "-b", "feature"], cwd=d, check=True)
        msg = "feat: thing\n\nCo-authored-by: Zephyr Quokka <zephyr@users.noreply.github.com>\n"
        subprocess.run(["git", "commit", "--allow-empty", "-m", msg], cwd=d, check=True)
        fake_origin_main(d)
        ev_path = os.path.join(d, "event.json")
        json.dump({"pull_request": {"title": "ok", "body": ""}}, open(ev_path, "w"))
        env = {
            **os.environ,
            "CI": "true",
            "PRIVACY_NAMES": FAKE,
            "GITHUB_EVENT_NAME": "pull_request",
            "GITHUB_BASE_REF": "main",
            "GITHUB_SHA": "HEAD",
            "GITHUB_EVENT_PATH": ev_path,
        }
        r = subprocess.run([sys.executable, "-B", GATE], capture_output=True, text=True, cwd=d, env=env)
        assert r.returncode != 0
        assert "Co-authored-by" in r.stdout
        assert "Zephyr" not in r.stdout


def test_bad_pr_title():
    def setup(d):
        subprocess.run(["git", "commit", "--allow-empty", "-m", "empty"], cwd=d, check=True)

    ev = {
        "pull_request": {
            "title": "Notes for Zephyr Quokka",
            "body": "ok",
        }
    }
    with tempfile.TemporaryDirectory() as d:
        pass  # use custom event in run via monkeypatch - simpler inline test:

    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["git", "init", "-b", "main"], cwd=d, capture_output=True, check=True)
        subprocess.run(["git", "config", "user.email", "41898282+shfqrkhn@users.noreply.github.com"], cwd=d, check=True)
        subprocess.run(["git", "config", "user.name", "shfqrkhn"], cwd=d, check=True)
        open(os.path.join(d, "README.md"), "w").write("t\n")
        subprocess.run(["git", "add", "README.md"], cwd=d, check=True)
        subprocess.run(["git", "commit", "-m", "init"], cwd=d, check=True)
        subprocess.run(["git", "checkout", "-b", "feature"], cwd=d, check=True)
        subprocess.run(["git", "commit", "--allow-empty", "-m", "step"], cwd=d, check=True)
        fake_origin_main(d)
        ev_path = os.path.join(d, "event.json")
        json.dump({"pull_request": {"title": "Meet Zephyr Quokka", "body": ""}}, open(ev_path, "w"))
        env = {
            **os.environ,
            "CI": "true",
            "PRIVACY_NAMES": FAKE,
            "GITHUB_EVENT_NAME": "pull_request",
            "GITHUB_BASE_REF": "main",
            "GITHUB_SHA": "HEAD",
            "GITHUB_EVENT_PATH": ev_path,
        }
        r = subprocess.run([sys.executable, "-B", GATE], capture_output=True, text=True, cwd=d, env=env)
        assert r.returncode != 0 and "pr-title" in r.stdout and "Zephyr" not in r.stdout


def main():
    test_clean_commit()
    test_co_authored_trailer()
    test_bad_pr_title()
    print("test_commit_privacy: OK")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as e:
        print("test_commit_privacy: FAIL", e)
        sys.exit(1)