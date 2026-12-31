"""Design slop gate for app sources and the hub. Standard library only.

Flags mechanically detectable AI-template tells, including deterministic rules
from converge/unslop-rules.json.
Run: python site/scripts/check_design_slop.py
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(REPO, "builder"))
from vendor_inline import inline_kit  # noqa: E402  (shared kit stylesheets sit behind /* @@KIT-CSS:<Name>@@ */ markers)
APP_SRC = os.path.join(REPO, "sources", "apps")
UNSLOP_RULES_REL = "converge/unslop-rules.json"
UNSLOP_RULES_PATH = os.path.join(REPO, "converge", "unslop-rules.json")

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


def load_unslop_rules():
    """Load deterministic anti-slop rules from converge/unslop-rules.json."""
    if not os.path.isfile(UNSLOP_RULES_PATH):
        return [], []
    try:
        data = json.load(open(UNSLOP_RULES_PATH, encoding="utf-8"))
    except (OSError, ValueError) as e:
        return [], ["%s unreadable: %s" % (UNSLOP_RULES_REL, e)]
    rules = []
    errs = []
    for entry in data.get("rules") or []:
        rid = entry.get("id")
        pat_s = entry.get("pattern")
        if not rid or not pat_s:
            errs.append("%s: rule missing id or pattern" % UNSLOP_RULES_REL)
            continue
        try:
            pat = re.compile(pat_s, re.I)
            ign = re.compile(entry["ignore_pattern"], re.I) if entry.get("ignore_pattern") else None
        except re.error as e:
            errs.append("%s rule %s invalid regex: %s" % (UNSLOP_RULES_REL, rid, e))
            continue
        waivers = set()
        for w in entry.get("waivers") or []:
            if isinstance(w, str):
                waivers.add(w)
            elif isinstance(w, dict) and w.get("file"):
                waivers.add(w["file"])
        rules.append({
            "id": rid,
            "severity": (entry.get("severity") or "error").lower(),
            "scope": (entry.get("scope") or "style").lower(),
            "message": entry.get("message") or ("rule violation [%s]" % rid),
            "pattern": pat,
            "ignore": ign,
            "waivers": waivers,
        })
    return rules, errs


def _is_waived(rule, path, label):
    waivers = rule["waivers"]
    if not waivers:
        return False
    base = os.path.basename(path)
    return label in waivers or base in waivers or any(w in path.replace(os.sep, "/") for w in waivers)


def _scan_unslop_rules(rules, path, label, raw, body, prose):
    errs = []
    warns = []
    raw_no_scripts = None
    for rule in rules:
        if _is_waived(rule, path, label):
            continue
        scope = rule["scope"]
        if scope == "style":
            target = body
        elif scope == "prose":
            target = prose
        else:
            if raw_no_scripts is None:
                raw_no_scripts = _strip_scripts(raw)
            target = raw_no_scripts
        for no, line in enumerate(target.splitlines(), 1):
            if len(line) > 1200:
                continue
            if not rule["pattern"].search(line):
                continue
            if rule["ignore"] and rule["ignore"].search(line):
                continue
            finding = "%s line %d: %s" % (label, no, rule["message"])
            if rule["severity"] == "warn":
                warns.append(finding)
            else:
                errs.append(finding)
            break
    return errs, warns


def scan_file(path, label, unslop_rules=None):
    try:
        raw = inline_kit(open(path, "rb").read(), path).decode("utf-8", "replace")
    except OSError as e:
        return ["%s: unreadable (%s)" % (label, e)], []
    body = _authored_style(raw)
    errs = _scan_lines(body, label)
    warns = []
    head = raw[:80_000]
    if ZOOM_DISABLED.search(head):
        errs.append("%s: pinch zoom disabled in viewport [zoom-disabled]" % label)
    prose = _visible_copy(raw)
    for pat, msg in (
        (OOPS_COPY, "generic error copy [oops-error]"),
        (BUZZWORD, "marketing filler in UI [buzzword-copy]"),
        (WELCOME_BACK, "greeting in prime chrome [welcome-back]"),
    ):
        if pat.search(prose):
            errs.append("%s: %s" % (label, msg))
            break
    if unslop_rules:
        u_errs, u_warns = _scan_unslop_rules(unslop_rules, path, label, raw, body, prose)
        errs.extend(u_errs)
        warns.extend(u_warns)
    if label == "hub":
        errs.extend(_radius_findings(body, label))
    if "FINA-StashSensei" not in path:
        head = body[:500_000]
        for m in ICON_LIBS.finditer(head):
            line = body.count("\n", 0, m.start()) + 1
            errs.append("%s line %d: non-Tabler icon library (%s)" % (label, line, m.group(0)))
            break
    return errs, warns


_RADIUS_SELECTOR = re.compile(r"(?:^|[\s,])(?:[a-zA-Z0-9_#.:\[\]=-]*?(?:card|panel|tile|btn|chip|palette|filter)[a-zA-Z0-9_#.:\[\]=-]*)\s*(?:[>+~]|\s+|$)", re.I)
_RADIUS_VALUE = re.compile(r"border-radius\s*:\s*([0-9]+(?:\.[0-9]+)?)px", re.I)


def _radius_findings(body, label):
    """Hub-only radius discipline (UNSLOP-05, hub scope): literal radii over 8px on
    container/control selectors. var(--r) tokens are skipped here; the kit token
    itself is a site-wide decision tracked separately (currently 16px)."""
    errs = []
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", body):
        selector, block = m.group(1), m.group(2)
        if not _RADIUS_SELECTOR.search(selector):
            continue
        for rm in _RADIUS_VALUE.finditer(block):
            if float(rm.group(1)) > 8:
                line = body.count("\n", 0, m.start()) + 1
                errs.append("%s line %d: border-radius %spx over 8px on %s [radius-over-8px]" % (label, line, rm.group(1), selector.strip()[:60]))
                break
    return errs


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
    unslop_rules, errors = load_unslop_rules()
    warnings = []
    paths = collect_paths()
    for path, label in paths:
        f_errs, f_warns = scan_file(path, label, unslop_rules)
        errors.extend(f_errs)
        warnings.extend(f_warns)
    for w in warnings:
        print("WARN " + w)
    for e in errors:
        print(e)
    if errors:
        print("\n design slop: %d finding(s)" % len(errors))
        sys.exit(1)
    print("design slop: ok (%d files, %d unslop rules)" % (len(paths), len(unslop_rules)))


if __name__ == "__main__":
    main()