"""Agent lesson 15: [hidden] display override. Flip HIDDEN_STRICT only when the gate has 0 missing-global warns."""
import importlib.util
import os
import re
import subprocess
import sys

OM = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(OM)
CHK = os.path.join(ROOT, "site", "scripts", "check_hidden_display.py")


def load_chk():
    spec = importlib.util.spec_from_file_location("check_hidden_display", CHK)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_gate():
    r = subprocess.run([sys.executable, CHK], cwd=ROOT, capture_output=True, text=True)
    missing = sum(
        1 for line in (r.stdout + r.stderr).splitlines() if " | missing-global: " in line
    )
    return r.returncode, missing, r.stdout + r.stderr


def test_red_team_fixtures():
    mod = load_chk()
    bad = []
    if mod.effective_global_override("@media print{[hidden]{display:none!important}}"):
        bad.append("must not treat @media-only [hidden] as a global override")
    if not mod.effective_global_override("a{display:block}[hidden]{display:none!important}"):
        bad.append("must accept global [hidden]{display:none!important}")
    if not mod.competing_hidden_important("[hidden]{display:block!important}"):
        bad.append("must detect competing [hidden] display:!important")
    if mod.effective_global_override(
        "@media screen{[hidden]{display:none!important}} .x{display:block}"
    ):
        bad.append("must not count @media-only override as global")
    if mod.competing_hidden_important("[hidden] { display: none !important }"):
        bad.append("whitespace before none must not count as competing")
    if mod.INLINE_HIDDEN_STYLE.search('<span aria-hidden="true" style="display:inline">'):
        bad.append("aria-hidden is not the hidden attribute")
    html = '<div hidden style="display:flex">x</div>'
    if not mod.INLINE_HIDDEN_STYLE.search(html):
        bad.append("must detect hidden attribute with inline display style")
    js = "S1(el,{display:'flex',padding:'0'})"
    if not mod.JS_S1_DISPLAY.search(js):
        bad.append("must detect S1 inline display")
    css = ".hidden{display:block}"
    if not re.search(r"\.hidden\s*\{[^}]*\bdisplay\s*:", css, re.I):
        bad.append("fixture broken")
    if not mod.media_only_hidden_override("@media all {[hidden]{display:none!important}}"):
        bad.append("must detect @media-trapped [hidden] override")
    if mod.media_only_hidden_override("[hidden]{display:none!important}"):
        bad.append("plain global override must not count as media-only")
    return bad


def main():
    bad = test_red_team_fixtures()
    src = open(CHK, encoding="utf-8").read()
    strict_on = bool(re.search(r"\bHIDDEN_STRICT\s*=\s*True\b", src))
    rc, missing_n, out = run_gate()
    if missing_n == 0:
        if not strict_on:
            bad.append(
                "set HIDDEN_STRICT = True in check_hidden_display.py when missing-global warn count is 0"
            )
        if rc != 0:
            bad.append("gate must pass when strict and 0 missing-global warns")
    else:
        if strict_on:
            bad.append(
                "HIDDEN_STRICT must stay False while %d missing-global warn(s) remain" % missing_n
            )
        if rc != 0:
            bad.append("gate must warn-only while missing-global warns remain: " + out[-400:])
    if "missing-global" not in out and missing_n:
        bad.append("gate output should tag missing-global warns")

    if bad:
        print("\n".join("FAIL " + b for b in bad))
        return 1
    mode = "strict" if strict_on else "warn-only (%d missing-global)" % missing_n
    print("OK hidden display gate (%s)" % mode)
    return 0


if __name__ == "__main__":
    sys.exit(main())