"""Regression tests for check_commit_privacy (synthetic names only; no literals in source)."""
import json
import os
import subprocess
import sys
import tempfile

OM = os.path.dirname(os.path.abspath(__file__))
GATE = os.path.join(os.path.dirname(OM), "site", "scripts", "check_commit_privacy.py")


def _synth_name():
    return " ".join(("Example", "Person"))


def _privacy_names():
    return os.environ.get("TEST_PRIVACY_NAMES", _synth_name())


def _noreply_email():
    return "+".join(("41898282", "shfqrkhn")) + "@" + "users.noreply.github.com"


def _github_noreply_email():
    return "noreply" + "@" + "github.com"


def _co_authored_trailer():
    addr = "ex" + "@" + "example.invalid"
    return "\n".join(("", "Co-authored-by: " + _synth_name() + " <" + addr + ">", ""))


def fake_origin_main(d, base="main"):
    sha = subprocess.check_output(["git", "rev-parse", base], cwd=d, text=True).strip()
    subprocess.run(["git", "update-ref", "refs/remotes/origin/%s" % base, sha], cwd=d, check=True)


def run_pr(d, env):
    return subprocess.run(
        [sys.executable, "-B", GATE],
        capture_output=True,
        text=True,
        cwd=d,
        env=env,
    )


def _git_identity(d):
    subprocess.run(["git", "config", "user.email", _noreply_email()], cwd=d, check=True)
    subprocess.run(["git", "config", "user.name", "shfqrkhn"], cwd=d, check=True)


def test_clean_commit():
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["git", "init", "-b", "main"], cwd=d, capture_output=True, check=True)
        _git_identity(d)
        open(os.path.join(d, "README.md"), "w").write("test\n")
        subprocess.run(["git", "add", "README.md"], cwd=d, check=True)
        subprocess.run(["git", "commit", "-m", "init"], cwd=d, check=True)
        subprocess.run(["git", "checkout", "-b", "feature"], cwd=d, check=True)
        open(os.path.join(d, "touch.txt"), "w").write("x\n")
        subprocess.run(["git", "add", "touch.txt"], cwd=d, check=True)
        subprocess.run(["git", "commit", "-m", "chore: touch"], cwd=d, check=True)
        fake_origin_main(d)
        ev_path = os.path.join(d, "event.json")
        json.dump(
            {"pull_request": {"title": "Neutral", "body": "ok", "user": {"login": "shfqrkhn"}}},
            open(ev_path, "w"),
        )
        env = {
            **os.environ,
            "CI": "true",
            "PRIVACY_NAMES": _privacy_names(),
            "GITHUB_EVENT_NAME": "pull_request",
            "GITHUB_BASE_REF": "main",
            "GITHUB_SHA": "HEAD",
            "GITHUB_EVENT_PATH": ev_path,
        }
        r = run_pr(d, env)
        assert r.returncode == 0, r.stdout + r.stderr


def test_co_authored_trailer_warn_only():
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["git", "init", "-b", "main"], cwd=d, capture_output=True, check=True)
        _git_identity(d)
        open(os.path.join(d, "README.md"), "w").write("t\n")
        subprocess.run(["git", "add", "README.md"], cwd=d, check=True)
        subprocess.run(["git", "commit", "-m", "init"], cwd=d, check=True)
        subprocess.run(["git", "checkout", "-b", "feature"], cwd=d, check=True)
        msg = "feat: thing" + _co_authored_trailer()
        subprocess.run(["git", "commit", "--allow-empty", "-m", msg], cwd=d, check=True)
        fake_origin_main(d)
        ev_path = os.path.join(d, "event.json")
        json.dump(
            {"pull_request": {"title": "ok", "body": "", "user": {"login": "shfqrkhn"}}},
            open(ev_path, "w"),
        )
        env = {
            **os.environ,
            "CI": "true",
            "PRIVACY_NAMES": _privacy_names(),
            "GITHUB_EVENT_NAME": "pull_request",
            "GITHUB_BASE_REF": "main",
            "GITHUB_SHA": "HEAD",
            "GITHUB_EVENT_PATH": ev_path,
        }
        r = run_pr(d, env)
        assert r.returncode == 0, r.stdout + r.stderr
        assert "WARN" in r.stdout
        assert _synth_name().split()[0] not in r.stdout


def test_bad_pr_title():
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["git", "init", "-b", "main"], cwd=d, capture_output=True, check=True)
        _git_identity(d)
        open(os.path.join(d, "README.md"), "w").write("t\n")
        subprocess.run(["git", "add", "README.md"], cwd=d, check=True)
        subprocess.run(["git", "commit", "-m", "init"], cwd=d, check=True)
        subprocess.run(["git", "checkout", "-b", "feature"], cwd=d, check=True)
        subprocess.run(["git", "commit", "--allow-empty", "-m", "step"], cwd=d, check=True)
        fake_origin_main(d)
        ev_path = os.path.join(d, "event.json")
        bad_title = "Meet " + _synth_name()
        json.dump(
            {"pull_request": {"title": bad_title, "body": "", "user": {"login": "shfqrkhn"}}},
            open(ev_path, "w"),
        )
        env = {
            **os.environ,
            "CI": "true",
            "PRIVACY_NAMES": _privacy_names(),
            "GITHUB_EVENT_NAME": "pull_request",
            "GITHUB_BASE_REF": "main",
            "GITHUB_SHA": "HEAD",
            "GITHUB_EVENT_PATH": ev_path,
        }
        r = run_pr(d, env)
        assert r.returncode != 0 and "pr-title" in r.stdout
        assert _synth_name().split()[0] not in r.stdout


def test_main_push_profile_display_name_ok():
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["git", "init", "-b", "main"], cwd=d, capture_output=True, check=True)
        open(os.path.join(d, "README.md"), "w").write("t\n")
        subprocess.run(["git", "add", "README.md"], cwd=d, check=True)
        author_name = _synth_name()
        email = _noreply_email()
        env_c = {
            **os.environ,
            "GIT_AUTHOR_NAME": author_name,
            "GIT_AUTHOR_EMAIL": email,
            "GIT_COMMITTER_NAME": "GitHub",
            "GIT_COMMITTER_EMAIL": _github_noreply_email(),
        }
        subprocess.run(["git", "commit", "-m", "init"], cwd=d, check=True, env=env_c)
        before = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=d, text=True).strip()
        subprocess.run(
            ["git", "commit", "--allow-empty", "-m", "squash subject only"],
            cwd=d,
            check=True,
            env=env_c,
        )
        after = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=d, text=True).strip()
        ev_path = os.path.join(d, "push.json")
        json.dump({"before": before, "after": after}, open(ev_path, "w"))
        env = {
            **os.environ,
            "CI": "true",
            "PRIVACY_NAMES": _privacy_names(),
            "GITHUB_EVENT_NAME": "push",
            "GITHUB_REF": "refs/heads/main",
            "GITHUB_SHA": after,
            "GITHUB_EVENT_PATH": ev_path,
        }
        r = run_pr(d, env)
        assert r.returncode == 0, r.stdout + r.stderr
        assert author_name.split()[0] not in r.stdout


def test_main_push_co_author_without_name_list():
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["git", "init", "-b", "main"], cwd=d, capture_output=True, check=True)
        _git_identity(d)
        open(os.path.join(d, "README.md"), "w").write("t\n")
        subprocess.run(["git", "add", "README.md"], cwd=d, check=True)
        subprocess.run(["git", "commit", "-m", "init"], cwd=d, check=True)
        before = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=d, text=True).strip()
        subprocess.run(
            ["git", "commit", "--allow-empty", "-m", "squash" + _co_authored_trailer()],
            cwd=d,
            check=True,
        )
        after = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=d, text=True).strip()
        ev_path = os.path.join(d, "push.json")
        json.dump({"before": before, "after": after}, open(ev_path, "w"))
        env = {
            **os.environ,
            "CI": "true",
            "GITHUB_EVENT_NAME": "push",
            "GITHUB_REF": "refs/heads/main",
            "GITHUB_SHA": after,
            "GITHUB_EVENT_PATH": ev_path,
        }
        r = run_pr(d, env)
        assert r.returncode != 0 and "Co-authored-by" in r.stdout


def test_main_push_bad_trailer():
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["git", "init", "-b", "main"], cwd=d, capture_output=True, check=True)
        _git_identity(d)
        open(os.path.join(d, "README.md"), "w").write("t\n")
        subprocess.run(["git", "add", "README.md"], cwd=d, check=True)
        subprocess.run(["git", "commit", "-m", "init"], cwd=d, check=True)
        before = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=d, text=True).strip()
        bad = "squash: x" + _co_authored_trailer()
        subprocess.run(["git", "commit", "--allow-empty", "-m", bad], cwd=d, check=True)
        after = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=d, text=True).strip()
        ev_path = os.path.join(d, "push.json")
        json.dump({"before": before, "after": after}, open(ev_path, "w"))
        env = {
            **os.environ,
            "CI": "true",
            "PRIVACY_NAMES": _privacy_names(),
            "GITHUB_EVENT_NAME": "push",
            "GITHUB_REF": "refs/heads/main",
            "GITHUB_SHA": after,
            "GITHUB_EVENT_PATH": ev_path,
        }
        r = run_pr(d, env)
        assert r.returncode != 0 and "main:" in r.stdout
        assert _synth_name().split()[0] not in r.stdout


def test_pr_commit_with_personal_address_fails():
    address = "person" + "@" + "example.invalid"
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["git", "init", "-b", "main"], cwd=d, capture_output=True, check=True)
        _git_identity(d)
        open(os.path.join(d, "README.md"), "w").write("t\n")
        subprocess.run(["git", "add", "README.md"], cwd=d, check=True)
        subprocess.run(["git", "commit", "-m", "init"], cwd=d, check=True)
        fake_origin_main(d)
        subprocess.run(["git", "checkout", "-b", "feature"], cwd=d, check=True)
        open(os.path.join(d, "touch.txt"), "w").write("x\n")
        subprocess.run(["git", "add", "touch.txt"], cwd=d, check=True)
        subprocess.run(["git", "commit", "-m", "chore: touch", "--author", "P <%s>" % address],
                       cwd=d, check=True)
        ev_path = os.path.join(d, "event.json")
        json.dump(
            {"pull_request": {"title": "Neutral", "body": "ok", "user": {"login": "shfqrkhn"}}},
            open(ev_path, "w"),
        )
        env = {
            **os.environ,
            "CI": "true",
            "PRIVACY_NAMES": "",
            "GITHUB_EVENT_NAME": "pull_request",
            "GITHUB_BASE_REF": "main",
            "GITHUB_SHA": "HEAD",
            "GITHUB_EVENT_PATH": ev_path,
        }
        r = run_pr(d, env)
        assert r.returncode != 0 and "noreply" in r.stdout, r.stdout + r.stderr
        assert address not in r.stdout


def test_pr_commit_by_a_bot_account_passes():
    # GitHub bot addresses carry "[bot]" before the @.
    address = "49699333+dependabot[bot]" + "@" + "users.noreply.github.com"
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["git", "init", "-b", "main"], cwd=d, capture_output=True, check=True)
        _git_identity(d)
        open(os.path.join(d, "README.md"), "w").write("t\n")
        subprocess.run(["git", "add", "README.md"], cwd=d, check=True)
        subprocess.run(["git", "commit", "-m", "init"], cwd=d, check=True)
        fake_origin_main(d)
        subprocess.run(["git", "checkout", "-b", "feature"], cwd=d, check=True)
        open(os.path.join(d, "touch.txt"), "w").write("x\n")
        subprocess.run(["git", "add", "touch.txt"], cwd=d, check=True)
        env = {**os.environ, "GIT_COMMITTER_NAME": "GitHub", "GIT_COMMITTER_EMAIL": _github_noreply_email()}
        subprocess.run(["git", "commit", "-m", "chore: touch", "--author", "dependabot[bot] <%s>" % address],
                       cwd=d, env=env, check=True)
        ev_path = os.path.join(d, "event.json")
        json.dump(
            {"pull_request": {"title": "Neutral", "body": "ok", "user": {"login": "dependabot[bot]"}}},
            open(ev_path, "w"),
        )
        env = {
            **os.environ,
            "CI": "true",
            "PRIVACY_NAMES": "",
            "GITHUB_EVENT_NAME": "pull_request",
            "GITHUB_BASE_REF": "main",
            "GITHUB_SHA": "HEAD",
            "GITHUB_EVENT_PATH": ev_path,
        }
        r = run_pr(d, env)
        assert r.returncode == 0, r.stdout + r.stderr


def main():
    test_clean_commit()
    test_pr_commit_with_personal_address_fails()
    test_pr_commit_by_a_bot_account_passes()
    test_co_authored_trailer_warn_only()
    test_bad_pr_title()
    test_main_push_profile_display_name_ok()
    test_main_push_co_author_without_name_list()
    test_main_push_bad_trailer()
    print("test_commit_privacy: OK")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as e:
        print("test_commit_privacy: FAIL", e)
        sys.exit(1)