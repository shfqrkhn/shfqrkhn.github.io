"""AGENTS.md byte budget in check_docs.py must hard-fail; other router docs WARN only."""
import os
import shutil
import subprocess
import sys
import tempfile

OM = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(OM)
CHK = os.path.join(ROOT, "site", "scripts", "check_docs.py")


def _copy_doc_inputs(t):
    for name in ("README.md", "AGENTS.md", "CONTRIBUTING.md", "SECURITY.md", "docs"):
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
    src = open(CHK, encoding="utf-8").read()
    if "AGENTS_BYTE_HARD_FAIL" not in src:
        bad.append("check_docs.py must define AGENTS_BYTE_HARD_FAIL")
    elif 'if rel == AGENTS_BYTE_HARD_FAIL:' not in src:
        bad.append("check_docs.py must hard-fail only AGENTS.md byte overages")
    if "ROUTER_DOCS" in src and 'if rel in ROUTER_DOCS:' in src:
        bad.append("check_docs.py must not hard-fail README, CONTRIBUTING or SECURITY byte budgets")

    with tempfile.TemporaryDirectory() as t:
        _copy_doc_inputs(t)
        base = run_check(t)
        if base.returncode != 0:
            bad.append("check_docs should pass on current router docs: " + (base.stderr or base.stdout)[-400:])

        open(os.path.join(t, "AGENTS.md"), "a", encoding="utf-8").write("\n" + ("x" * 2500))
        over = run_check(t)
        if over.returncode == 0:
            bad.append("check_docs must fail when AGENTS.md exceeds byte budget")
        elif "byte budget" not in (over.stdout + over.stderr):
            bad.append("over-budget AGENTS failure should mention byte budget")

        with tempfile.TemporaryDirectory() as t2:
            _copy_doc_inputs(t2)
            open(os.path.join(t2, "README.md"), "a", encoding="utf-8").write("\n" + ("x" * 3000))
            readme = run_check(t2)
        if readme.returncode != 0:
            bad.append("README.md over byte budget must WARN only, not fail the gate")
        elif "p-11-size-gates" not in (readme.stdout + readme.stderr):
            bad.append("README byte WARN should cite FRAMEWORK P-11 soft and hard gates")

    if bad:
        print("\n".join("FAIL " + b for b in bad))
        return 1
    print("OK docs AGENTS byte budget hard-fail; other routers WARN")
    return 0


if __name__ == "__main__":
    sys.exit(main())