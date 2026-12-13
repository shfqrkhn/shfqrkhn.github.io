"""Hub deploy-smoke must not ship data-look=auto as the first paint.

Headless axe on data-look=auto with prefers-color-scheme:dark pairs dark-theme muted text
with a light sampled page background and fails color-contrast (main deploy run 47096346151).
The hub defaults to paper; prefs script and Settings Look still apply auto when saved."""
import os
import re
import sys

OM = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(OM, "build.py")
UICSS = os.path.join(OM, "..", "site", "scripts", "ui.css")


def main():
    bad = []
    src = open(BUILD, encoding="utf-8").read()
    if not re.search(
        r'page = \(\s*\'<!doctype html>\\n<html lang="en" data-look="paper"[^>]*>',
        src,
    ):
        bad.append('hub page template must set data-look="paper" on first paint')
    if 'THEME="precision-slab"' not in src or 'look:"paper"' not in src:
        bad.append('hub prefs default look must be paper with Precision slab theme')
    load = src.split("function load()", 1)[1].split("function save", 1)[0]
    if 'P.look="paper"' not in load:
        bad.append('hub load() must reset look to paper before reading storage')
    chrome = src.split("function applyChrome()", 1)[1].split("var tt=null", 1)[0]
    if "meta[name=color-scheme]" not in chrome:
        bad.append("hub applyChrome() must sync meta color-scheme with the active look")
    if '<meta name="color-scheme" content="light">' not in src:
        bad.append('hub template meta color-scheme must be light on first paint')
    axe = open(os.path.join(os.path.dirname(OM), "site", "scripts", "check_axe_hub.py"), encoding="utf-8").read()
    if 'new_context(color_scheme=color_scheme' not in axe or 'run_axe(browser, url, source, "paper", "light")' not in axe:
        bad.append("check_axe_hub must audit paper with an explicit light preference")
    if 'run_axe(browser, url, source, "charcoal", "dark")' not in axe:
        bad.append("check_axe_hub must audit charcoal with an explicit dark preference")
    if 'wait_until="networkidle"' not in axe or "dataset.look === look" not in axe:
        bad.append("check_axe_hub must wait for page requests and the selected look before auditing")
    css = open(UICSS, encoding="utf-8").read()
    def norm(s):
        return re.sub(r"\s+", "", s).lower()

    css_n = norm(css)
    paper_need = [
        "--bg:#f7f4ee", "--fg:#1a1816", "--mut:#5a544c",
        "--card:#fffefb", "--line:#d4cfc4", "--acc:#2a6358", "--on-acc:#ffffff",
    ]
    for tok in paper_need:
        if tok not in css_n.split(":root[data-look=charcoal]", 1)[0]:
            bad.append("ui.css paper must set " + tok)
    charcoal = css_n.split(":root[data-look=charcoal]", 1)[1].split(":root[data-look=black]", 1)[0]
    for tok in [
        "--bg:#1a1916", "--fg:#e8e4dc", "--mut:#a8a296",
        "--card:#24221e", "--line:#3d3a33", "--acc:#8bc4b4", "--on-acc:#12110e",
    ]:
        if tok not in charcoal:
            bad.append("ui.css charcoal must set " + tok)
    auto = css_n.split("@media(prefers-color-scheme:dark)", 1)[1]
    if "--bg:#1a1916" not in auto:
        bad.append("ui.css auto-dark must mirror Soft Night --bg")
    if 'content="#f7f4ee"' not in src and "content='#f7f4ee'" not in src:
        bad.append('hub theme-color first paint must be #f7f4ee')
    tok = open(os.path.join(OM, "..", "site", "scripts", "rebuild", "tokens.css"), encoding="utf-8").read()
    if ":root[data-look=charcoal],:root[data-look=black]" in norm(tok):
        bad.append("tokens.css must not share charcoal and black in one selector")
    if "color-scheme:light only}" not in css.split(":root[data-look=charcoal]", 1)[0]:
        bad.append("ui.css paper :root must declare color-scheme: light only")
    if "color-scheme:dark only}" not in css:
        bad.append("ui.css dark looks must declare color-scheme: dark only")
    if bad:
        print("\n".join("FAIL hub_muted_contrast: " + b for b in bad))
        return 1
    print("test_hub_muted_contrast: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
