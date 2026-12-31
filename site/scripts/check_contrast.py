"""Contrast gate for the design system. Standard library only. Run from anywhere: python site/scripts/check_contrast.py

Reads scripts/ui.css and checks, in every look (paper, charcoal, black, ink, auto-dark), against WCAG 2.2:
  text pairs >= 4.5:1, icon and focus colours >= 3:1, for every icon hue (0-359 in steps of 5).
"""
import colorsys, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
css = open(os.path.join(ROOT, "scripts", "ui.css"), encoding="utf-8").read()
if "\\" in css:
    raise SystemExit("ui.css: a backslash escape (the gate cannot read escaped tokens or selectors)")
def _strip_comments(t):
    """Remove /* */ comments, leaving quoted strings intact (a comment marker inside a string is not a comment)."""
    out, i, q = [], 0, None
    while i < len(t):
        c = t[i]
        if q:
            if c in "{};":
                raise SystemExit("ui.css: a brace or semicolon inside a string (the gate cannot parse it safely)")
            out.append(c); q = None if c == q else q; i += 1
        elif c in "\"'":
            q = c; out.append(c); i += 1
        elif t.startswith("/*", i):
            j = t.find("*/", i + 2); i = len(t) if j < 0 else j + 2
        else:
            out.append(c); i += 1
    return "".join(out)


css = re.sub(r"(?<!\s)\s+(?=[{}\[\]=,;])|(?<=[{}\[\]=,;])\s+", "", _strip_comments(css)).lower()  # no space beside a delimiter; written so a long run of spaces is read once
css = re.sub(r"(--[\w-]+)\s+:", r"\1:", css)  # one canonical form, so spacing or case cannot hide a rule


def block(selector_start):
    """Return the declarations of every rule with exactly this selector, later rules winning, as in CSS."""
    ms = list(re.finditer(re.escape(selector_start) + r"\{([^}]*)\}", css))
    if not ms:
        raise SystemExit("ui.css: rule not found: " + selector_start)
    out = {}
    for m in ms:
        out.update(re.findall(r"(--[\w-]+):\s*([^;]+)(?:;|$)", m.group(1)))
    return out


_unknown = set(re.findall(r"data-look=[\"']?(\w+)", css)) - {"charcoal", "black", "auto", "ink"}
if _unknown:
    raise SystemExit("ui.css: a look the contrast gate does not check: " + ", ".join(sorted(_unknown)))
_READ = {":root[data-look=charcoal]", ":root[data-look=black]", ":root[data-look=charcoal],:root[data-look=black]", ":root[data-look=auto]", ":root[data-look=ink]"}
def _rules(text):
    """Yield (enclosing at-rule or '', selector, declarations) for every plain rule, by brace depth."""
    stack, start = [], 0
    for i, ch in enumerate(text):
        if ch == "{":
            if stack and not stack[-1].startswith("@"):
                raise SystemExit("ui.css: a rule nested inside " + stack[-1] + " (nested CSS is not read by the gate)")
            stack.append(text[start:i].strip().split("}")[-1].strip()); start = i + 1
        elif ch == "}":
            if stack:
                head = stack.pop()
                if not head.startswith("@"):
                    yield (stack[-1] if stack else ""), head, text[start:i]
            start = i + 1


for _at, _sel, _body in _rules(css):
    _toks = re.findall(r"(?:^|;)\s*(--[\w-]+)\s*:([^;]*)", _body)
    if not _toks:
        continue
    if re.search(r"[\"']", _body):
        raise SystemExit("ui.css: a quoted string in token rule " + _sel + " (the gate cannot model it)")
    if any("!important" in v for _, v in _toks):
        raise SystemExit("ui.css: !important on a token in " + _sel + " (the gate cannot model it)")
    if _sel not in _READ | {":root", ":root[data-app]"}:
        raise SystemExit("ui.css: tokens set in a rule the contrast gate does not read: " + _sel)
    if _sel == ":root[data-app]" and {t for t, _ in _toks} - {"--acc", "--on-acc"}:
        raise SystemExit("ui.css: :root[data-app] may set only --acc and --on-acc")
    if _sel == ":root[data-app]" and {t: re.sub(r"\s+", " ", v).strip() for t, v in _toks} != {"--acc": "hsl(var(--hue,215) var(--app-s) var(--app-l))", "--on-acc": "var(--app-on)"}:
        raise SystemExit("ui.css: :root[data-app] values must be the app-s, app-l and app-on tokens (the gate checks those, not a literal)")
    if re.sub(r"\s+", "", _at) != ("@media(prefers-color-scheme:dark)" if _sel == ":root[data-look=auto]" else ""):
        raise SystemExit("ui.css: token rule %s sits in %s, where the gate does not expect it" % (_sel, _at or "no at-rule"))


paper = block(":root")
def look_rules(sel):
    """Declarations of every rule whose selector list names this look, in file order, later rules winning, as in CSS."""
    out = {}
    for m in re.finditer(r"(?:^|(?<=\}))([^{}@]+)\{([^}]*)\}", css):
        if sel in m.group(1).split(","):
            out.update(re.findall(r"(--[\w-]+):\s*([^;]+)(?:;|$)", m.group(2)))
    return out
block(":root[data-look=charcoal]"); block(":root[data-look=black]"); block(":root[data-look=ink]")  # each look must have a rule
charcoal = {**paper, **look_rules(":root[data-look=charcoal]")}
black = {**paper, **look_rules(":root[data-look=black]")}
ink = {**paper, **look_rules(":root[data-look=ink]")}
auto_dark = {**paper, **block(":root[data-look=auto]")}  # data-look=auto matches only :root and its own rule, as in the browser
LOOKS = {"paper": paper, "charcoal": charcoal, "black": black, "ink": ink, "auto-dark": auto_dark}


def rgb(v):
    v = v.strip()
    m = re.fullmatch(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})", v)
    if m:
        h = m.group(1); h = "".join(c * 2 for c in h) if len(h) == 3 else h
        return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    raise SystemExit("ui.css: a colour the contrast gate cannot read: " + v + " (use #rgb or #rrggbb)")


def lum(c):
    f = lambda x: x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4
    r, g, b = (f(x) for x in c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def hsl(h, s, l):
    r, g, b = colorsys.hls_to_rgb(h / 360, l / 100, s / 100)
    return (r, g, b)


def pct(v):
    try:
        return float(v.strip().rstrip("%"))
    except ValueError:
        raise SystemExit("ui.css: a percentage the contrast gate cannot read: " + v)


_NEED = ("--bg", "--fg", "--mut", "--card", "--acc", "--on-acc", "--app-s", "--app-l", "--app-on", "--ic-fg-s", "--ic-fg-l", "--ic-bg-s", "--ic-bg-l", "--sic-bg-l")
for _n, _t in LOOKS.items():
    _miss = [k for k in _NEED if k not in _t]
    if _miss:
        raise SystemExit("ui.css: the %s look has no %s" % (_n, ", ".join(_miss)))


fails, checked = [], 0
for name, t in LOOKS.items():
    pairs = [("text on page", "--fg", "--bg", 4.5), ("text on card", "--fg", "--card", 4.5), ("muted on page", "--mut", "--bg", 4.5),
             ("muted on card", "--mut", "--card", 4.5), ("label on accent", "--on-acc", "--acc", 4.5), ("accent on page (focus, icons)", "--acc", "--bg", 3.0),
             ("accent on card (focus, icons)", "--acc", "--card", 3.0)]
    for label, a, b, need in pairs:
        got = ratio(rgb(t[a]), rgb(t[b])); checked += 1
        if got < need:
            fails.append("%s: %s is %.2f:1 (needs %.1f)" % (name, label, got, need))
    for h in range(0, 360, 5):  # a page's own accent colour, every hue: as text or focus ring on the page and card, and as a button with its label
        acc = hsl(h, pct(t["--app-s"]), pct(t["--app-l"])); on = rgb(t["--app-on"])
        for label, a, b, need in (("accent on page", acc, rgb(t["--bg"]), 4.5), ("accent on card", acc, rgb(t["--card"]), 3.0), ("label on accent button", on, acc, 4.5)):
            got = ratio(a, b); checked += 1
            if got < need:
                fails.append("%s: %s at hue %d is %.2f:1 (needs %.1f)" % (name, label, h, got, need))
        fg = hsl(h, pct(t["--ic-fg-s"]), pct(t["--ic-fg-l"]))
        for tag, bgl in (("icon on tile", t["--ic-bg-l"]), ("icon on heading badge", t["--sic-bg-l"])):
            got = ratio(fg, hsl(h, pct(t["--ic-bg-s"]), pct(bgl))); checked += 1
            if got < 3.0:
                fails.append("%s: %s at hue %d is %.2f:1 (needs 3.0)" % (name, tag, h, got))
_bfile = os.path.join(os.environ.get("OMNEVUM_BUILDER") or os.path.join(os.path.dirname(ROOT), "builder"), "build.py")
bsrc = open(_bfile, encoding="utf-8").read() if os.path.isfile(_bfile) else ""
if not bsrc:
    raise SystemExit("contrast gate: builder/build.py not found for phosphor tokens: " + _bfile)
for _tname in ("phosphor-green", "phosphor-amber"):
    _m = re.search(re.escape(':root[data-theme="%s"]' % _tname) + r"\{([^}]*)\}", bsrc)
    if not _m:
        fails.append("%s: token rule missing from build.py" % _tname)
        continue
    _t = dict(re.findall(r"(--[\w-]+):\s*([^;]+)(?:;|$)", _m.group(1)))
    _miss = [k for k in ("--bg", "--card", "--fg", "--mut", "--acc", "--on-acc", "--bad") if k not in _t]
    if _miss:
        fails.append("%s: missing %s" % (_tname, ", ".join(_miss)))
        continue
    for _lbl, _a, _b, _need in (
        ("fg on bg", "--fg", "--bg", 4.5), ("fg on card", "--fg", "--card", 4.5),
        ("mut on bg", "--mut", "--bg", 4.5), ("mut on card", "--mut", "--card", 4.5),
        ("on-acc on acc", "--on-acc", "--acc", 4.5),
        ("bad on bg", "--bad", "--bg", 4.5), ("bad on card", "--bad", "--card", 4.5),
        ("acc on bg", "--acc", "--bg", 3.0), ("acc on card", "--acc", "--card", 3.0),
    ):
        _got = ratio(rgb(_t[_a]), rgb(_t[_b])); checked += 1
        if _got < _need:
            fails.append("%s: %s is %.2f:1 (needs %.1f)" % (_tname, _lbl, _got, _need))
if fails:
    print("\n".join("FAIL " + f for f in fails[:25]))
    print("contrast gate: %d problem(s) in %d checks" % (len(fails), checked))
    sys.exit(1)
print("contrast gate: OK (%d checks: %d looks + 2 phosphor themes)" % (checked, len(LOOKS)))
