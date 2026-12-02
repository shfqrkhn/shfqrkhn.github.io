"""Private name list scanning (fake fixture names only)."""
import os, subprocess, sys, tempfile, textwrap

OM = os.path.dirname(os.path.abspath(__file__))
GATE = os.path.join(os.path.dirname(OM), "site", "scripts", "check_privacy.py")
# PLANTED_FIXTURE names — not real people
FAKE = "Zephyr Quokka\nXy Testperson"


def run(root, body, names=FAKE, extra_env=None):
    env = {**os.environ, "PRIVACY_NAMES": names, "CI": "true"}
    if extra_env:
        env.update(extra_env)
    open(os.path.join(root, "note.md"), "w", encoding="utf-8").write(body)
    return subprocess.run(
        [sys.executable, "-B", GATE, "--root", root],
        capture_output=True,
        text=True,
        env=env,
    )


def test_full_name():
    with tempfile.TemporaryDirectory() as d:
        r = run(d, "Meeting with Zephyr Quokka tomorrow.")
        assert r.returncode != 0 and "private name match" in r.stdout
        assert "Zephyr" not in r.stdout and "Quokka" not in r.stdout


def test_initials():
    with tempfile.TemporaryDirectory() as d:
        r = run(d, "Signed: Z. Quokka")
        assert r.returncode != 0 and "note.md:1: private name match" in r.stdout


def test_clean_skip_when_no_secret():
    with tempfile.TemporaryDirectory() as d:
        env = {k: v for k, v in os.environ.items() if k != "PRIVACY_NAMES"}
        env["CI"] = "true"
        open(os.path.join(d, "note.md"), "w", encoding="utf-8").write("Zephyr Quokka")
        r = subprocess.run([sys.executable, "-B", GATE, "--root", d], capture_output=True, text=True, env=env)
        assert r.returncode == 0 and "PRIVACY_NAMES is not configured" in (r.stdout + r.stderr)


def test_warn_empty_secret():
    with tempfile.TemporaryDirectory() as d:
        r = run(d, "hello", names="   \n")
        assert r.returncode == 0 and "PRIVACY_NAMES is not configured" in (r.stdout + r.stderr)


def main():
    test_full_name()
    test_initials()
    test_clean_skip_when_no_secret()
    test_warn_empty_secret()
    print("test_privacy_names: OK")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as e:
        print("test_privacy_names: FAIL", e)
        sys.exit(1)