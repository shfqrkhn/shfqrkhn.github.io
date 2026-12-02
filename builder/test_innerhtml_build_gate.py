"""Build must honour check_innerhtml_sink.py exit code when strict (bug hunt LOW)."""
import os
import subprocess
import sys
import tempfile

OM = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(OM)
CHK = os.path.join(ROOT, "site", "scripts", "check_innerhtml_sink.py")


def main():
    with tempfile.TemporaryDirectory() as t:
        scripts = os.path.join(t, "scripts")
        os.makedirs(scripts)
        open(os.path.join(scripts, "sink.js"), "w", encoding="utf-8").write("x.innerHTML = y;\n")
        r = subprocess.run(
            [sys.executable, CHK, "--root", t, "--strict"],
            capture_output=True,
            text=True,
        )
        if r.returncode == 0:
            print("FAIL check_innerhtml_sink --strict must exit non-zero on a sink")
            return 1
    print("OK innerhtml strict exit code")
    return 0


if __name__ == "__main__":
    sys.exit(main())