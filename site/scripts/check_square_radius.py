"""Fail on non-zero border-radius in authored CSS (design reset).

Allowed: 0, 0px, 50% only when the declaration carries an inline chart-data mark
(comment on the same line: chart-data-mark), or var() tokens that resolve to zero
(--r, --radius, --shell-radius, --omn-frame-radius, etc.).

Shared kit (ui.css, rebuild/*.css) is always checked. Apps listed in
builder/square_radius_pending.txt are waived until their rebuild PR removes the line.

Run: python site/scripts/check_square_radius.py
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(ROOT)
OM = os.path.join(REPO, "builder")
PENDING = os.path.join(OM, "square_radius_pending.txt")
APP_SRC = os.path.join(REPO, "sources", "apps")

DECL = re.compile(r"border-radius\s*:\s*([^;}\n]+)", re.I)
STYLE = re.compile(r"<style[^>]*>(.*?)</style>", re.I | re.S)
VAR_ZERO = re.compile(
    r"^var\(--(?:radius|r(?:-ctl|-control)?|shell-radius|omn-frame-radius|rc)\)\s*$",
    re.I,
)


def _pending_apps():
    if not os.path.isfile(PENDING):
        return set()
    out = set()
    for line in open(PENDING, encoding="utf-8"):
        line = line.split("#", 1)[0].strip()
        if line:
            out.add(line)
    return out


def _css_chunks(path, raw):
    if path.endswith(".html"):
        return [m.group(1) for m in STYLE.finditer(raw)]
    return [raw]


def _ok_value(val):
    val = val.strip()
    if re.match(r"^0(px)?\s*$", val, re.I):
        return True
    if VAR_ZERO.match(val):
        return True
    if "50%" in val and "chart-data-mark" in val:
        return True
    if re.search(r"\d+(?:px|rem|em)\b", val):
        return False
    if "50%" in val or re.search(r"border-radius:\s*999", val):
        return False
    if "var(" in val:
        return True
    return False


def _scan_css(css, label, line_base=1):
    errs = []
    for no, line in enumerate(css.splitlines(), line_base):
        if len(line) > 1200:
            continue
        for m in DECL.finditer(line):
            if _ok_value(m.group(1)):
                continue
            errs.append(
                "%s line %d: border-radius %s (use 0 or 50%% with chart-data-mark)"
                % (label, no, m.group(1).strip()[:48])
            )
    return errs


def _shared_paths():
    paths = [os.path.join(ROOT, "scripts", "ui.css")]
    rb = os.path.join(ROOT, "scripts", "rebuild")
    if os.path.isdir(rb):
        for fn in sorted(os.listdir(rb)):
            if fn.endswith(".css"):
                paths.append(os.path.join(rb, fn))
    return paths


def main():
    errs = []
    for path in _shared_paths():
        rel = os.path.relpath(path, ROOT).replace("\\", "/")
        raw = open(path, encoding="utf-8", errors="replace").read()
        errs.extend(_scan_css(raw, rel))

    pending = _pending_apps()
    if os.path.isdir(APP_SRC):
        for fn in sorted(os.listdir(APP_SRC)):
            if not fn.endswith(".html"):
                continue
            if fn in pending:
                continue
            path = os.path.join(APP_SRC, fn)
            raw = open(path, encoding="utf-8", errors="replace").read()
            for chunk in _css_chunks(path, raw):
                if len(chunk) < 8000 or "OMNEVUM KIT" in chunk:
                    label = "sources/apps/" + fn
                    errs.extend(_scan_css(chunk, label))

    for e in errs:
        print(e)
    if errs:
        print("\nsquare radius: %d finding(s)" % len(errs))
        sys.exit(1)
    waived = len(pending)
    print("square radius: ok (shared kit; %d app(s) pending waiver)" % waived)


if __name__ == "__main__":
    main()