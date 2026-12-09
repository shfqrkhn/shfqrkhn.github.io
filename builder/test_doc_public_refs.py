"""Warn-first checks: no bc-* agent ids in public markdown."""
import importlib.util
import os
import sys

OM = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(OM)
CHK = os.path.join(ROOT, "site", "scripts", "check_docs.py")


def _load_chk():
    spec = importlib.util.spec_from_file_location("check_docs", CHK)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    mod = _load_chk()
    mod.warnings.clear()
    mod._warn_public_hygiene("probe.md", "cloud agent `bc-deadbeef` in text")
    if not any("cloud agent id" in w for w in mod.warnings) or any("bc-deadbeef" in w for w in mod.warnings):
        print("FAIL expected WARN for agent id")
        return 1
    carry = os.path.join(ROOT, "docs", "rebuild", "carryover.md")
    if os.path.isfile(carry) and mod.AGENT_BC.search(open(carry, encoding="utf-8").read()):
        print("FAIL carryover.md still has bc- id")
        return 1
    print("OK test_doc_public_refs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
