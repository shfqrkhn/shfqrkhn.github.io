"""A privacy scan spread over several processes reports exactly what one process reports (fake fixtures only)."""
import os, subprocess, sys, tempfile

OM = os.path.dirname(os.path.abspath(__file__))
GATE = os.path.join(os.path.dirname(OM), "site", "scripts", "check_privacy.py")
FAKE = "Zephyr Quokka\nXy Testperson"


def run(root, jobs, names=FAKE):
    env = {k: v for k, v in os.environ.items() if k not in ("CI", "GITHUB_ACTIONS")}
    env["PRIVACY_NAMES"] = names
    return subprocess.run([sys.executable, "-B", GATE, "--root", root, "--jobs", str(jobs)],
                          capture_output=True, text=True, env=env)


def test_parallel_matches_serial():
    with tempfile.TemporaryDirectory() as d:
        for i in range(12):
            body = "clean text\n"
            if i % 4 == 3:
                body += "write to planted.person%d%splanted-mail.org\n" % (i, chr(64))
            if i % 4 == 1:
                body += "Meeting with Zephyr Quokka\n"
            open(os.path.join(d, "note%02d.md" % i), "w", encoding="utf-8").write(body)
        one, many = run(d, 1), run(d, 4)
        assert one.returncode == 1 and many.returncode == 1, one.stdout + many.stdout + many.stderr
        assert one.stdout == many.stdout, one.stdout + "---\n" + many.stdout
        assert one.stdout.count(": email: ") == 3 and one.stdout.count("private name match") == 3, one.stdout
        assert "Quokka" not in many.stdout + many.stderr


def test_parallel_clean_tree_passes():
    with tempfile.TemporaryDirectory() as d:
        for i in range(6):
            open(os.path.join(d, "n%d.md" % i), "w", encoding="utf-8").write("clean\n")
        r = run(d, 4)
        assert r.returncode == 0 and "privacy gate: OK" in r.stdout, r.stdout + r.stderr


def main():
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok  " + name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
