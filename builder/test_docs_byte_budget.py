"""Doc byte budgets in check_docs.py warn only rather than failing the gate."""
import os
import shutil
import subprocess
import sys
import tempfile

OM = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(OM)
CHK = os.path.join(ROOT, "site", "scripts", "check_docs.py")


def _copy_doc_inputs(t):
    for name in ("README.md", "CONTRIBUTING.md", "SECURITY.md", "docs"):
        src = os.path.join(ROOT, name)
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(t, name))
        elif os.path.isfile(src):
            shutil.copy(src, os.path.join(t, name))
    os.makedirs(os.path.join(t, "site", "scripts"), exist_ok=True)
    shutil.copy(CHK, os.path.join(t, "site", "scripts", "check_docs.py"))


def run_check(root):
    return subprocess.run(
        [sys.executable, os.path.join(root, "site", "scripts", "check_docs.py")],
        cwd=root,
        capture_output=True,
        text=True,
    )


def main():
    bad = []
    with tempfile.TemporaryDirectory() as t:
        _copy_doc_inputs(t)
        base = run_check(t)
        if base.returncode != 0:
            bad.append("check_docs should pass on current docs: " + (base.stderr or base.stdout)[-400:])

        open(os.path.join(t, "README.md"), "a", encoding="utf-8").write("\n" + ("x" * 3000))
        readme = run_check(t)
        if readme.returncode != 0:
            bad.append("README.md over byte budget must WARN only, not fail the gate")
        elif "byte budget" not in (readme.stdout + readme.stderr):
            bad.append("README byte WARN should mention byte budget")

    if bad:
        print("\n".join("FAIL " + b for b in bad))
        return 1
    print("OK docs byte budget warns cleanly")
    return 0


if __name__ == "__main__":
    sys.exit(main())