"""Agent rule 5: every config path a check script names must exist (optional paths listed in builder/agent_rules_paths.json)."""
import glob
import json
import os
import re
import sys

HOME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CFG = os.path.join(HOME, "builder", "agent_rules_paths.json")
PATH_LIT = re.compile(
    r"""["']((?:builder|site|docs|converge|sources)/[^"'\\]+?\.(?:json|txt|toml|yaml|yml|md))["']"""
)


def load_optional():
    if not os.path.isfile(CFG):
        return []
    data = json.load(open(CFG, encoding="utf-8"))
    return list(data.get("optional_paths") or [])


def main():
    optional = set(load_optional())
    problems = []
    config = json.load(open(CFG, encoding="utf-8")) if os.path.isfile(CFG) else {}
    for pattern in config.get("scan_globs") or ["site/scripts/check_*.py", "builder/*.py"]:
        for path in sorted(glob.glob(os.path.join(HOME, pattern.replace("/", os.sep)))):
            if path.endswith("check_config_paths.py"):
                continue
            text = open(path, encoding="utf-8", errors="replace").read()
            rel = os.path.relpath(path, HOME).replace(os.sep, "/")
            for m in PATH_LIT.finditer(text):
                ref = m.group(1)
                if "*" in ref or "?" in ref:
                    continue
                if ref in optional or any(ref.startswith(o.rstrip("/") + "/") for o in optional if o.endswith("/")):
                    continue
                full = os.path.join(HOME, ref.replace("/", os.sep))
                if not os.path.exists(full):
                    problems.append("%s references missing path %s" % (rel, ref))
    if not os.path.isfile(CFG):
        problems.append("missing builder/agent_rules_paths.json")
    if problems:
        print("\n".join("FAIL " + p for p in problems))
        print("config paths gate: %d problem(s)" % len(problems))
        return 1
    print("config paths gate: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())