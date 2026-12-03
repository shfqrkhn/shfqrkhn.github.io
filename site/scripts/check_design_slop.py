"""Design slop gate for app sources and the hub. Standard library only.

Flags mechanically detectable AI-template tells. See docs/ANTI-SLOP-DESIGN.md.
Run: python site/scripts/check_design_slop.py
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(ROOT)
OM = os.path.join(REPO, "builder")
APP_SRC = os.path.join(REPO, "sources", "apps")
BASELINE = os.path.join(OM, "radius_slop_baseline.txt")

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

RADIUS_DECL = re.compile(r"border-radius\s*:\s*([^;}\n]+)", re.I)
ALLOW_MARK = re.compile(
    r"slop-radius-allow:\s*(radio|spinner|progress-ring|chart-dot|avatar)\b", re.I
)
VAR_RADIUS_ZERO = re.compile(
    r"^var\(--(?:radius|r(?:-ctl|-control)?|shell-radius|omn-frame-radius|rc)\)\s*$",
    re.I,
)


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
    chunks = []
    for m in re.finditer(r"<style[^>]*>(.*?)</style>", text, re.I | re.S):
        block = m.group(1)
        if len(block) < 8000 or "OMNEVUM KIT" in block or "glass-panel" in block:
            chunks.append(block)
    if chunks:
        return "\n".join(chunks)
    return _strip_scripts(text)[:200_000]


def _load_baseline():
    out = set()
    if not os.path.isfile(BASELINE):
        return out
    for line in open(BASELINE, encoding="utf-8"):
        line = line.split("#", 1)[0].strip()
        if line:
            out.add(line)
    return out


def _changed_app_basenames():
    out = set()
    try:
        r = subprocess.run(
            ["git", "diff", "--name-only", "origin/main...HEAD", "--", "sources/apps"],
            capture_output=True,
            text=True,
            cwd=REPO,
            timeout=30,
        )
        if r.returncode == 0 and r.stdout.strip():
            for line in r.stdout.splitlines():
                if line.endswith(".html"):
                    out.add(os.path.basename(line))
            return out
        r = subprocess.run(
            ["git", "diff", "--name-only", "HEAD", "--", "sources/apps"],
            capture_output=True,
            text=True,
            cwd=REPO,
            timeout=30,
        )
        for line in (r.stdout or "").splitlines():
            if line.endswith(".html"):
                out.add(os.path.basename(line))
    except (OSError, subprocess.TimeoutExpired):
        pass
    return out


def _radius_value_ok(val, line, selector_ctx=""):
    val = val.strip()
    if re.match(r"^0(px)?\s*(!important)?\s*$", val, re.I):
        return True
    if VAR_RADIUS_ZERO.match(val.split("!")[0].strip()):
        return True
    if ALLOW_MARK.search(val) or ALLOW_MARK.search(line):
        return True
    if "50%" in val:
        ctx = (selector_ctx + " " + line).lower()
        if re.search(
            r"avatar|spinner|progress|chart-dot|chart-dot|type=radio|\.radio|progress-ring",
            ctx,
        ):
            return True
        if ALLOW_MARK.search(val):
            return True
    if re.search(r"\d+(?:px|rem|em)\b", val):
        return False
    if "50%" in val or "999" in val or re.search(r"\d+%", val):
        return False
    if "var(" in val:
        return True
    return False


def _scan_radius(body, label, basename, baseline, changed_apps, strict=False):
    """Radius rules: strict on shared kit; apps use baseline warn or fail on delta."""
    issues = []
    selector_ctx = ""
    for no, line in enumerate(body.splitlines(), 1):
        if len(line) > 1200:
            continue
        if "{" in line and not RADIUS_DECL.search(line):
            selector_ctx = line.split("{", 1)[0][-120:]
        m = RADIUS_DECL.search(line)
        if not m:
            continue
        val = m.group(1).strip()
        if _radius_value_ok(val, line, selector_ctx):
            continue
        short_val = val[:80]
        if basename and basename.endswith(".html"):
            key = "%s:%d:%s" % (basename, no, short_val)
        else:
            key = "%s:%d:%s" % (label, no, short_val)
        msg = "%s line %d: non-zero radius %s [slop-radius]" % (label, no, short_val)
        if strict or (basename and basename in changed_apps):
            issues.append(("error", msg, key))
        elif key in baseline:
            issues.append(("warn", msg, key))
        else:
            issues.append(("error", msg, key))
    return issues


def _scan_lines(body, label, basename, baseline, changed_apps):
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
    radius_issues = _scan_radius(body, label, basename, baseline, changed_apps)
    for kind, msg, _key in radius_issues:
        if kind == "error":
            errs.append(msg)
    return errs, [m for k, m, _ in radius_issues if k == "warn"]


def scan_file(path, label, baseline, changed_apps):
    try:
        raw = open(path, encoding="utf-8", errors="replace").read()
    except OSError as e:
        return ["%s: unreadable (%s)" % (label, e)], []
    body = _authored_style(raw)
    basename = os.path.basename(path)
    errs, warns = _scan_lines(body, label, basename, baseline, changed_apps)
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
    return errs, warns


def _shared_css_paths():
    paths = [os.path.join(ROOT, "scripts", "ui.css")]
    rb = os.path.join(ROOT, "scripts", "rebuild")
    if os.path.isdir(rb):
        for fn in sorted(os.listdir(rb)):
            if fn.endswith(".css"):
                paths.append(os.path.join(rb, fn))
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
    warns = []
    baseline = _load_baseline()
    changed = _changed_app_basenames()
    for path in _shared_css_paths():
        rel = os.path.relpath(path, ROOT).replace("\\", "/")
        try:
            raw = open(path, encoding="utf-8", errors="replace").read()
        except OSError as e:
            errors.append("%s: unreadable (%s)" % (rel, e))
            continue
        for kind, msg, _ in _scan_radius(raw, rel, "", baseline, changed, strict=True):
            if kind == "error":
                errors.append(msg)
    paths = collect_paths()
    for path, label in paths:
        errs, w = scan_file(path, label, baseline, changed)
        errors.extend(errs)
        warns.extend(w)
    for w in warns:
        print("WARN " + w)
    for e in errors:
        print(e)
    if errors:
        print("\n design slop: %d error(s), %d radius warn(s)" % (len(errors), len(warns)))
        sys.exit(1)
    print(
        "design slop: ok (%d files; %d radius warn(s) on baseline)"
        % (len(paths) + len(_shared_css_paths()), len(warns))
    )


if __name__ == "__main__":
    main()