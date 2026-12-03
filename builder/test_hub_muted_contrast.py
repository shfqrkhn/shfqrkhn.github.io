"""Hub deploy-smoke must not ship data-look=auto as the first paint.

Headless axe on data-look=auto with prefers-color-scheme:dark pairs dark-theme muted text
with a light sampled page background and fails color-contrast (main deploy run 47096346151).
The hub defaults to paper; prefs script and the look control still apply auto when saved."""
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
    if 'look:"paper",hue:null' not in src:
        bad.append('hub prefs default look must be paper (axe smoke first paint)')
    load = src.split("function load()", 1)[1].split("function save", 1)[0]
    if 'P.look="paper"' not in load:
        bad.append('hub load() must reset look to paper before reading storage')
    if 'meta[name=color-scheme]' not in src.split("function look()", 1)[1].split("var tt=null", 1)[0]:
        bad.append("hub look() must sync meta color-scheme with the active look")
    if '<meta name="color-scheme" content="light">' not in src:
        bad.append('hub template meta color-scheme must be light on first paint')
    axe = open(os.path.join(os.path.dirname(OM), "site", "scripts", "check_axe_hub.py"), encoding="utf-8").read()
    if "force-prefers-color-scheme=light" not in axe:
        bad.append("check_axe_hub must force light color scheme for stable hub smoke")
    if "preferredColorScheme=0" not in axe:
        bad.append("check_axe_hub must pin blink preferredColorScheme=0 (Ubuntu headless auto-dark)")
    if 'LOAD_DELAY_MS = "500"' not in axe or "--load-delay" not in axe:
        bad.append("check_axe_hub must wait for hub vault prefetch (load-delay)")
    if "/axe-charcoal/" not in axe or "preferredColorScheme=1" not in axe:
        bad.append("check_axe_hub must audit charcoal-dark look (second pass)")
    css = open(UICSS, encoding="utf-8").read()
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