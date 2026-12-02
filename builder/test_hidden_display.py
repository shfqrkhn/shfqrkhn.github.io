"""Agent rule 15: [hidden] override in CSS. Strict after engine hotfix is on main.

FOLLOW-UP (#52): After the hotfix lands on main, set REQUIRE_HIDDEN_STRICT = True.
"""
import os
import subprocess
import sys

OM = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(OM)
CHK = os.path.join(ROOT, "site", "scripts", "check_hidden_display.py")
REQUIRE_HIDDEN_STRICT = False


def main():
    bad = []
    src = open(CHK, encoding="utf-8").read()
    if "HIDDEN_STRICT" not in src or "HIDDEN_OVERRIDE" not in src:
        bad.append("check_hidden_display.py must enforce [hidden]{display:none!important}")
    if REQUIRE_HIDDEN_STRICT and "HIDDEN_STRICT = False" in src:
        bad.append("set HIDDEN_STRICT True in check_hidden_display.py after hotfix on main")
    r = subprocess.run([sys.executable, CHK], cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0 and not REQUIRE_HIDDEN_STRICT:
        bad.append("gate should warn-only before hotfix on main: " + (r.stderr or r.stdout)[-400:])
    if REQUIRE_HIDDEN_STRICT and r.returncode != 0:
        bad.append("gate must pass when STRICT after hotfix")
    if REQUIRE_HIDDEN_STRICT and "display:none!important" not in open(os.path.join(ROOT, "site", "scripts", "ui.css"), encoding="utf-8").read():
        bad.append("ui.css must ship [hidden]{display:none!important} when STRICT")

    if bad:
        print("\n".join("FAIL " + b for b in bad))
        return 1
    note = "strict" if REQUIRE_HIDDEN_STRICT else "warn-only pending hotfix on main"
    print("OK hidden display gate (%s)" % note)
    return 0


if __name__ == "__main__":
    sys.exit(main())