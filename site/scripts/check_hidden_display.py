"""[hidden] must beat display rules in shared and app CSS. Warn until engine hotfix is on main."""
import glob
import os
import re
import sys

HOME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# Set True after the global [hidden] hotfix is on main (merge routine: right after #45).
HIDDEN_STRICT = False

DISPLAY = re.compile(r"display\s*:", re.I)
HIDDEN_OVERRIDE = re.compile(r"\[hidden\]\s*\{[^}]*display\s*:\s*none\s*!important", re.I | re.S)
STYLE_BLOCK = re.compile(r"<style[^>]*>(.*?)</style>", re.I | re.S)


def strip_css_comments(text):
    return re.sub(r"/\*.*?\*/", "", text, flags=re.S)


def lacks_hidden_override(css, label):
    body = strip_css_comments(css)
    if not DISPLAY.search(body):
        return None
    if HIDDEN_OVERRIDE.search(css):
        return None
    return label


def iter_styles():
    ui = os.path.join(HOME, "site", "scripts", "ui.css")
    if os.path.isfile(ui):
        yield "site/scripts/ui.css", open(ui, encoding="utf-8", errors="replace").read()
    for path in sorted(glob.glob(os.path.join(HOME, "site", "scripts", "rebuild", "*.css"))):
        yield os.path.relpath(path, HOME).replace("\\", "/"), open(path, encoding="utf-8", errors="replace").read()
    for path in sorted(glob.glob(os.path.join(HOME, "sources", "engine", "*"))):
        if os.path.isfile(path):
            yield os.path.relpath(path, HOME).replace("\\", "/"), open(path, encoding="utf-8", errors="replace").read()
    for path in sorted(glob.glob(os.path.join(HOME, "sources", "apps", "*.html"))):
        rel = os.path.relpath(path, HOME).replace("\\", "/")
        html = open(path, encoding="utf-8", errors="replace").read()
        blocks = STYLE_BLOCK.findall(html)
        if not blocks:
            continue
        combined = "\n".join(blocks)
        yield rel + " <style>", combined


def main():
    warns = []
    for label, css in iter_styles():
        miss = lacks_hidden_override(css, label)
        if miss:
            warns.append(miss)
    for w in warns:
        print(
            "WARN %s: stylesheet has display rules but no [hidden]{display:none!important}; "
            "see FRAMEWORK agent-lesson-15"
            % w
        )
    if HIDDEN_STRICT and warns:
        print("hidden display gate: %d failure(s)" % len(warns))
        for w in warns[:20]:
            print("  FAIL " + w)
        return 1
    print("hidden display gate: OK (%d warn%s)" % (len(warns), "" if len(warns) == 1 else "s"))
    return 0


if __name__ == "__main__":
    sys.exit(main())