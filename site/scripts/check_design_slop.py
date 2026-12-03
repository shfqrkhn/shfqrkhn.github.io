"""Design slop gate for app sources and the hub. Standard library only.

Flags mechanically detectable AI-template tells. See docs/ANTI-SLOP-DESIGN.md.
Run: python site/scripts/check_design_slop.py
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(ROOT)
APP_SRC = os.path.join(REPO, "sources", "apps")

ICON_LIBS = re.compile(
    r"\b(lucide-react|lucide-|heroicons?|fontawesome|font-awesome|fa-solid|"
    r"bootstrap-icons|material-icons|@tabler/icons-react)\b",
    re.I,
)

PURPLE_GRAD = re.compile(
    r"linear-gradient\s*\([^)]*(?:#(?:6[0-9a-f]{2}|7[0-9a-f]{2}|8b5cf6|6366f1|7c3aed)|"
    r"\bindigo\b|\bviolet\b|\bpurple\b)",
    re.I,
)

GRAD_TEXT = re.compile(
    r"-webkit-background-clip\s*:\s*text|background-clip\s*:\s*text",
    re.I,
)

BACKDROP_USE = re.compile(
    r"-webkit-backdrop-filter\s*:\s*(?!none)([^;]+)|backdrop-filter\s*:\s*(?!none)([^;]+)",
    re.I,
)

UPPER_TRACKED = re.compile(
    r"text-transform\s*:\s*uppercase[^;]{0,100}letter-spacing\s*:\s*0\.(?:0[5-9]|[1-9])",
    re.I,
)

COLOURED_GLOW = re.compile(
    r"--(?:hud-glow|primary-glow)\s*:[^;]{0,120}(?:0\s+0\s+[1-9]\d*px|blur)|"
    r"box-shadow\s*:[^;]{0,80}0\s+0\s+[1-9]\d*px\s+[^;]*(?:var\(--acc\)|color-mix)",
    re.I,
)

# Aligned with erkamyaman/unslop-anything scripts/detect.js (subset).
TRANSITION_ALL = re.compile(
    r"\btransition-all\b|(?<![\w-])transition\s*:\s*[^;\"']{0,200}\ball\b",
    re.I,
)
HOVER_SCALE = re.compile(
    r":hover[^{]{0,40}\{[^}]{0,900}?(?:scale\s*\(\s*1\.0?[2-9]|transform:[^;]{0,120}scale\s*\(\s*1\.0?[2-9])",
    re.I | re.S,
)
DECORATIVE_PULSE = re.compile(
    r"\banimate-pulse\b|\banimate-ping\b|@keyframes\s+pulse\b",
    re.I,
)
ZOOM_DISABLED = re.compile(
    r"user-scalable\s*=\s*(?:no|0)|maximum-scale\s*=\s*1(?:\.0+)?(?![\d.])",
    re.I,
)
OOPS_COPY = re.compile(
    r"\b(?:wh)?oops\b|something went wrong|\boh no\b|\buh[- ]?oh\b",
    re.I,
)
BUZZWORD = re.compile(
    r"unlock (?:your|the) (?:full )?potential|\bseamless(?:ly)?\b|\beffortless(?:ly)?\b|"
    r"\bsupercharg\w*|all in one place|\bnext[- ]level\b|\belevate your\b|\bgame[- ]?changer\b|"
    r"\ball[- ]in[- ]one\b|\bboost your productivity\b",
    re.I,
)
WELCOME_BACK = re.compile(
    r"\bwelcome back\b|\bgood (?:morning|afternoon|evening)\s*,",
    re.I,
)

EXEC_SCRIPT = re.compile(
    r"<script\b(?![^>]*\btype\s*=\s*['\"]application/(?:json|ld\+json))",
    re.I,
)

RADIUS_DECL = re.compile(r"border-radius\s*:\s*([^;}{]+)", re.I)
RADIUS_CHART_OK = re.compile(
    r"chart|scatter|plot-dot|data-mark|graph-dot|radius-allow",
    re.I,
)
BASELINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "design_radius_baseline.json")


def _strip_scripts(text):
    out, i = [], 0
    for m in EXEC_SCRIPT.finditer(text):
        out.append(text[i : m.start()])
        end = text.find("</script>", m.end())
        if end < 0:
            i = m.end()
            continue
        out.append(" " * (end + 9 - m.start()))
        i = end + 9
    out.append(text[i:])
    return "".join(out)


def _visible_copy(text):
    """Text outside scripts and embedded data for copy rules (chrome only)."""
    body = text
    blocks = (
        r"(?is)<(?:script|template)\b[^>]*(?:type\s*=\s*['\"]application/"
        r"(?:json|ld\+json)['\"]|data-kd)[^>]*>.*?</(?:script|template)>"
    )
    body = re.sub(blocks, " ", body)
    body = _strip_scripts(body)
    body = re.sub(r"<style[^>]*>.*?</style>", " ", body, flags=re.I | re.S)
    body = re.sub(r"<[^>]+>", " ", body)
    return re.sub(r"\s+", " ", body)[:120_000]


def _authored_style(text):
    """Keep kit, overrides, and app style; drop one-line vendor blobs when possible."""
    chunks = []
    for m in re.finditer(r"<style[^>]*>(.*?)</style>", text, re.I | re.S):
        block = m.group(1)
        if len(block) < 8000 or "OMNEVUM KIT" in block or "glass-panel" in block:
            chunks.append(block)
    if chunks:
        return "\n".join(chunks)
    return _strip_scripts(text)[:200_000]


def _scan_lines(body, label):
    """Scan line by line so minified vendor bundles are skipped."""
    errs = []
    for no, line in enumerate(body.splitlines(), 1):
        if len(line) > 1200:
            continue
        for pat, msg in (
            (PURPLE_GRAD, "purple or indigo gradient [slop-gradient]"),
            (GRAD_TEXT, "gradient text [gradient-text]"),
            (BACKDROP_USE, "backdrop-filter blur (glass) [glass-everywhere]"),
            (UPPER_TRACKED, "uppercase tracked label [tracked-caps-label]"),
            (COLOURED_GLOW, "coloured glow [glow-shadow]"),
            (TRANSITION_ALL, "transition on all properties [transition-all]"),
            (HOVER_SCALE, "card grows on hover [hover-scale]"),
            (DECORATIVE_PULSE, "decorative pulse animation [decorative-pulse]"),
        ):
            if not pat.search(line):
                continue
            if msg.startswith("gradient text") and "background:none!important" in line:
                continue
            if msg.startswith("backdrop-filter") and re.search(
                r"backdrop-filter\s*:\s*none", line, re.I
            ):
                continue
            if msg.startswith("coloured glow") and re.search(
                r"--(?:hud-glow|primary-glow)\s*:\s*none", line
            ):
                continue
            if msg.startswith("decorative pulse") and re.search(
                r"animation\s*:\s*none", line, re.I
            ):
                continue
            errs.append("%s line %d: %s" % (label, no, msg))
    return errs


def scan_file(path, label):
    try:
        raw = open(path, encoding="utf-8", errors="replace").read()
    except OSError as e:
        return ["%s: unreadable (%s)" % (label, e)]
    body = _authored_style(raw)
    errs = _scan_lines(body, label)
    head = raw[:80_000]
    if ZOOM_DISABLED.search(head):
        errs.append("%s: pinch zoom disabled in viewport [zoom-disabled]")
    prose = _visible_copy(raw)
    for pat, msg in (
        (OOPS_COPY, "generic error copy [oops-error]"),
        (BUZZWORD, "marketing filler in UI [buzzword-copy]"),
        (WELCOME_BACK, "greeting in prime chrome [welcome-back]"),
    ):
        if pat.search(prose):
            errs.append("%s: %s" % (label, msg))
            break
    if "FINA-PennyPlanner" not in path:
        head = body[:500_000]
        for m in ICON_LIBS.finditer(head):
            line = body.count("\n", 0, m.start()) + 1
            errs.append("%s line %d: non-Tabler icon library (%s)" % (label, line, m.group(0)))
            break
    return errs


def _radius_var_ok(raw):
    v = raw.strip().lower()
    if not v.startswith("var("):
        return False
    if re.search(r"999|50%|[1-9]\d*(?:px|rem|em|%)\b", v):
        return False
    return True


def _radius_value_ok(raw):
    v = raw.strip().lower()
    if v in ("0", "0px"):
        return True
    if _radius_var_ok(raw):
        return True
    if re.fullmatch(r"50%", v) or re.fullmatch(r"50%\s*/\s*50%", v):
        return None
    return False


def _scan_radius_text(text, label):
    hits = []
    for i, line in enumerate(text.splitlines(), 1):
        for m in RADIUS_DECL.finditer(line):
            raw = m.group(1).strip()
            if _radius_value_ok(raw) is True:
                continue
            if raw.lower().startswith("50%") and RADIUS_CHART_OK.search(line):
                continue
            if "radius-allow" in line:
                continue
            hits.append("%s:%d: border-radius not square (%s) [rounded-slop]" % (label, i, raw))
    return hits


def _load_radius_baseline():
    try:
        data = json.load(open(BASELINE, encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return set()
    apps = data.get("warn_apps") or data.get("allow_warn") or []
    return set(apps)


def collect_frame_radius_paths():
    paths = []
    ui = os.path.join(ROOT, "scripts", "ui.css")
    if os.path.isfile(ui):
        paths.append((ui, "site/scripts/ui.css"))
    rb = os.path.join(ROOT, "scripts", "rebuild")
    if os.path.isdir(rb):
        for fn in sorted(os.listdir(rb)):
            if fn.endswith(".css"):
                p = os.path.join(rb, fn)
                paths.append((p, "site/scripts/rebuild/" + fn))
    return paths


def collect_paths():
    paths = []
    if os.path.isdir(APP_SRC):
        for fn in sorted(os.listdir(APP_SRC)):
            if fn.endswith(".html"):
                paths.append((os.path.join(APP_SRC, fn), "sources/" + fn))
    hub = os.path.join(ROOT, "index.html")
    if os.path.isfile(hub):
        paths.append((hub, "hub"))
    for kind in ("apps", "tools", "games", "guides", "recipes", "courses", "references"):
        gp = os.path.join(ROOT, kind, "index.html")
        if os.path.isfile(gp):
            paths.append((gp, "group/" + kind))
    return paths


def main():
    errors = []
    warnings = []
    paths = collect_paths()
    for path, label in paths:
        errors.extend(scan_file(path, label))

    baseline = _load_radius_baseline()
    for path, label in collect_frame_radius_paths():
        try:
            text = open(path, encoding="utf-8", errors="replace").read()
        except OSError as e:
            errors.append("%s: unreadable (%s)" % (label, e))
            continue
        errors.extend(_scan_radius_text(text, label))

    build_py = os.path.join(REPO, "builder", "build.py")
    if os.path.isfile(build_py):
        text = open(build_py, encoding="utf-8").read()
        start = text.find("#pzd{border:")
        if start >= 0:
            errors.extend(
                _scan_radius_text(text[start : start + 8000], "builder/build.py (hub chrome)")
            )

    if os.path.isdir(APP_SRC):
        for fn in sorted(os.listdir(APP_SRC)):
            if not fn.endswith(".html"):
                continue
            p = os.path.join(APP_SRC, fn)
            label = "sources/apps/" + fn
            raw = open(p, encoding="utf-8", errors="replace").read()
            body = _authored_style(raw)
            hits = _scan_radius_text(body, label)
            if fn in baseline:
                warnings.extend(hits)
            else:
                errors.extend(hits)

    for w in warnings[:12]:
        print("WARN " + w)
    if len(warnings) > 12:
        print("WARN ... %d more app radius (shrink design_radius_baseline.json)" % (len(warnings) - 12))
    for e in errors:
        print(e)
    if errors:
        print("\n design slop: %d finding(s)" % len(errors))
        if warnings:
            print(" design slop: %d app radius warning(s)" % len(warnings))
        sys.exit(1)
    if warnings:
        print("design slop: ok (%d files, %d radius warning(s))" % (len(paths), len(warnings)))
    else:
        print("design slop: ok (%d files)" % len(paths))


if __name__ == "__main__":
    main()