"""Safe-HTML DOM sink gate: fail hard on unwaived non-literal HTML parser sinks.

Checks all 5 dangerous DOM sink types when fed non-literal strings across
published scripts (`site/scripts/`) and app/engine sources (`sources/`):
  - .innerHTML = / +=
  - .outerHTML = / +=
  - .insertAdjacentHTML(pos, html)
  - document.write(...) / document.writeln(...)
  - .createContextualFragment(html)

Pure string literals (and '+' concatenation of pure string literals) are allowed.
Documented RiffReady vendor exceptions (`sources/riffready/VENDOR-DOM.md`) and
frozen legacy app baseline caps are tracked explicitly; any new file, new sink
type, or count above cap fails hard (exit 1). Pass --strict to ignore legacy
baseline caps.

Run from repo root: python site/scripts/check_innerhtml_sink.py [--root PATH] [--strict]
"""
import argparse
from html.parser import HTMLParser
import os
import re
import sys

_SCRIPT_SITE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SKIP_PARTS = ("/vendor/", "/__pycache__/", "/.git/")

# Documented upstream vendor DOM exceptions (preserved even under --strict).
# See sources/riffready/VENDOR-DOM.md for alphaTab 1.9.0 score surface render.
VENDOR_EXCEPTIONS = {
    "sources/apps/APPS-EDUC-RiffReady-v0.3.0.html": {"innerHTML": 1},
    # Minified React DOM inlined in the app (dangerouslySetInnerHTML and the SVG/script creation paths); app code has no sink.
    "sources/apps/APPS-FINA-StashSensei-v1.6.0.html": {"innerHTML": 2},
    "sources/apps/APPS-GUID-DiceDigest-v14.7.0.html": {"innerHTML": 2},
    "sources/apps/APPS-TOOL-ChartChomp-v1.7.0.html": {"innerHTML": 2},
    "sources/nesteggninja/src/bundle/02-react-dom-18.3.1.js": {"innerHTML": 2},
    # Bootstrap 5 tooltip/popover template, which runs its sanitizer first (_maybeSanitize); app code has no sink.
    "sources/apps/APPS-LIFE-MusingMug-v1.8.1.html": {"innerHTML": 2},
    # Sealed AGPL single-file build (digest-pinned in builder/registry.json): sinks are its bundled React DOM internals.
    "sources/apps/APPS-APPS-PlanePeeper-single.5.html": {"innerHTML": 7},
}

# Legacy hub-era app baseline caps (rel_path -> {sink_kind: max_non_literal_count}).
# Any new file, new sink kind, or count above its cap fails hard (exit 1).
# Empty since 2026-12-16: FixtureFortune, FlexxFiles and YapYard reached 0 once DOMPurify moved behind @@DOMPURIFY@@, and the
# remaining sinks sit in upstream libraries (VENDOR_EXCEPTIONS). Never add an entry without review.
LEGACY_BASELINE = {}

# Caps match by app, not by version: a version bump (git mv to -vX.Y.Z) keeps its cap.
def unversioned(rel):
    return re.sub(r"-v\d+(?:\.\d+)*\.html$", ".html", rel)


VENDOR_CAPS = {unversioned(k): v for k, v in VENDOR_EXCEPTIONS.items()}
LEGACY_CAPS = {unversioned(k): v for k, v in LEGACY_BASELINE.items()}

QUICK_RE = re.compile(
    r"innerHTML|outerHTML|insertAdjacentHTML|createContextualFragment|"
    r"(?:contentDocument|document)\s*(?:\??\.\s*write(?:ln)?|\[\s*['\"]write(?:ln)?['\"]\s*\])"
)

REGEX_PREV_KEYWORDS = frozenset({
    "return", "case", "throw", "else", "do", "typeof", "void",
    "delete", "in", "of", "new", "yield", "await",
})
MULTI_OPS = (
    "===", "!==", ">>>", "<<=", ">>=", "**=", "&&=", "||=", "??=",
    "==", "!=", "<=", ">=", "+=", "-=", "*=", "/=", "%=", "&=", "|=", "^=",
    "&&", "||", "??", "=>", "++", "--", "?.", "<<", ">>", "**", "...",
)
RHS_STOP = frozenset({";", ",", ")", "]", "}"})
PREV_CONT = frozenset({"+", "=", "+=", "?", ":", "(", "[", "{", ",", ".", "?.", "&&", "||", "??", "!"})
NEXT_CONT = frozenset({"+", ".", "?.", "?", ":", "&&", "||", "??", "(", "["})


class _ScriptExtractor(HTMLParser):
    """Extract inline JavaScript <script> blocks with 1-based starting line numbers."""

    def __init__(self):
        super().__init__(convert_charrefs=False)
        self._in_script = False
        self._buf = []
        self._start_line = None
        self.scripts = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "script":
            ad = {k.lower(): (v or "") for k, v in attrs}
            stype = ad.get("type", "").split(";", 1)[0].strip().lower()
            if "src" not in ad and stype in ("", "text/javascript", "application/javascript", "module"):
                self._in_script = True
                self._buf = []
                self._start_line = None

    def handle_endtag(self, tag):
        if tag.lower() == "script" and self._in_script:
            if self._buf:
                self.scripts.append((self._start_line or 1, "".join(self._buf)))
            self._in_script = False
            self._buf = []

    def handle_data(self, data):
        if self._in_script:
            if self._start_line is None:
                self._start_line = self.getpos()[0]
            self._buf.append(data)


def _can_start_regex(prev):
    if prev is None:
        return True
    kind, val, _ = prev
    if kind == "IDENT":
        return val in REGEX_PREV_KEYWORDS
    if kind == "OP":
        return val not in (")", "]", "}", "++", "--")
    return False


def _scan_template(code, i, line):
    """Scan a JS template literal starting at code[i] == '`'."""
    n = len(code)
    start_line = line
    i += 1
    has_expr = False
    while i < n:
        ch = code[i]
        if ch == "\\":
            if i + 1 < n and code[i + 1] == "\n":
                line += 1
            i += 2
            continue
        if ch == "`":
            return ("TPL_DYN" if has_expr else "TPL_STATIC"), i + 1, line, start_line
        if ch == "$" and i + 1 < n and code[i + 1] == "{":
            has_expr = True
            i += 2
            depth = 1
            while i < n and depth > 0:
                c = code[i]
                if c == "\n":
                    line += 1
                    i += 1
                elif c == "{":
                    depth += 1
                    i += 1
                elif c == "}":
                    depth -= 1
                    i += 1
                elif c in ("'", '"'):
                    q = c
                    i += 1
                    while i < n:
                        if code[i] == "\\":
                            if i + 1 < n and code[i + 1] == "\n":
                                line += 1
                            i += 2
                        elif code[i] == q:
                            i += 1
                            break
                        else:
                            if code[i] == "\n":
                                line += 1
                            i += 1
                elif c == "`":
                    _, i, line, _ = _scan_template(code, i, line)
                elif c == "/" and i + 1 < n and code[i + 1] == "/":
                    i += 2
                    while i < n and code[i] != "\n":
                        i += 1
                elif c == "/" and i + 1 < n and code[i + 1] == "*":
                    i += 2
                    while i + 1 < n and not (code[i] == "*" and code[i + 1] == "/"):
                        if code[i] == "\n":
                            line += 1
                        i += 1
                    i += 2
                else:
                    i += 1
            continue
        if ch == "\n":
            line += 1
        i += 1
    return ("TPL_DYN" if has_expr else "TPL_STATIC"), n, line, start_line


def tokenize_js(code, start_line=1):
    """Tokenize JS code, stripping comments while preserving line numbers."""
    toks = []
    n = len(code)
    i = 0
    line = start_line
    while i < n:
        ch = code[i]
        if ch in " \t\r\f\v":
            i += 1
            continue
        if ch == "\n":
            line += 1
            i += 1
            continue
        if ch == "/" and i + 1 < n:
            nxt = code[i + 1]
            if nxt == "/":
                i += 2
                while i < n and code[i] != "\n":
                    i += 1
                continue
            if nxt == "*":
                i += 2
                while i + 1 < n and not (code[i] == "*" and code[i + 1] == "/"):
                    if code[i] == "\n":
                        line += 1
                    i += 1
                i += 2
                continue
            if _can_start_regex(toks[-1] if toks else None):
                j = i + 1
                in_cls = False
                closed = False
                while j < n and code[j] != "\n":
                    c = code[j]
                    if c == "\\":
                        j += 2
                        continue
                    if c == "[":
                        in_cls = True
                    elif c == "]":
                        in_cls = False
                    elif c == "/" and not in_cls:
                        j += 1
                        while j < n and code[j].isalpha():
                            j += 1
                        closed = True
                        break
                    j += 1
                if closed:
                    toks.append(("REGEX", code[i:j], line))
                    i = j
                    continue
        if ch in ("'", '"'):
            q = ch
            j = i + 1
            s_line = line
            while j < n:
                c = code[j]
                if c == "\\":
                    if j + 1 < n and code[j + 1] == "\n":
                        line += 1
                    j += 2
                    continue
                if c == q:
                    j += 1
                    break
                if c == "\n":
                    line += 1
                j += 1
            toks.append(("STR", code[i:j], s_line))
            i = j
            continue
        if ch == "`":
            kind, j, line, s_line = _scan_template(code, i, line)
            toks.append((kind, code[i:j], s_line))
            i = j
            continue
        if ch.isalpha() or ch in "_$":
            j = i + 1
            while j < n and (code[j].isalnum() or code[j] in "_$"):
                j += 1
            toks.append(("IDENT", code[i:j], line))
            i = j
            continue
        if ch.isdigit():
            j = i + 1
            while j < n and (code[j].isalnum() or code[j] in "._"):
                j += 1
            toks.append(("NUM", code[i:j], line))
            i = j
            continue
        matched = None
        for op in MULTI_OPS:
            if code.startswith(op, i):
                matched = op
                break
        if matched:
            toks.append(("OP", matched, line))
            i += len(matched)
        else:
            toks.append(("OP", ch, line))
            i += 1
    return toks


def _is_literal_tokens(toks):
    """True only when toks represent pure string literals (optionally joined with '+')."""
    if not toks:
        return False
    while len(toks) >= 2 and toks[0][:2] == ("OP", "(") and toks[-1][:2] == ("OP", ")"):
        depth = 0
        wraps = True
        for idx, (k, v, _) in enumerate(toks):
            if k == "OP" and v == "(":
                depth += 1
            elif k == "OP" and v == ")":
                depth -= 1
                if depth == 0 and idx < len(toks) - 1:
                    wraps = False
                    break
        if wraps:
            toks = toks[1:-1]
        else:
            break
    if not toks:
        return False
    parts = []
    cur = []
    depth = 0
    for t in toks:
        k, v, _ = t
        if k == "OP" and v in ("(", "[", "{"):
            depth += 1
            cur.append(t)
        elif k == "OP" and v in (")", "]", "}"):
            depth -= 1
            cur.append(t)
        elif depth == 0 and k == "OP" and v == "+":
            parts.append(cur)
            cur = []
        else:
            cur.append(t)
    parts.append(cur)
    for part in parts:
        if not part:
            return False
        if len(part) == 1 and part[0][0] in ("STR", "TPL_STATIC"):
            continue
        if part[0][:2] == ("OP", "(") and part[-1][:2] == ("OP", ")") and _is_literal_tokens(part):
            continue
        return False
    return True


def _read_rhs(toks, start):
    """Read assignment RHS tokens up to the statement/expression boundary."""
    out = []
    depth = 0
    qdepth = 0
    n = len(toks)
    k = start
    while k < n:
        tk, tv, tl = toks[k]
        if depth == 0:
            if tk == "OP" and tv in RHS_STOP:
                break
            if tk == "OP" and tv == ":" and qdepth == 0:
                break
            if out and tl > out[-1][2]:
                prev_k, prev_v, _ = out[-1]
                prev_cont = prev_k == "OP" and prev_v in PREV_CONT
                next_cont = tk == "OP" and tv in NEXT_CONT
                if not prev_cont and not next_cont:
                    break
        if tk == "OP":
            if tv in ("(", "[", "{"):
                depth += 1
            elif tv in (")", "]", "}"):
                depth -= 1
            elif depth == 0 and tv == "?":
                qdepth += 1
            elif depth == 0 and tv == ":" and qdepth > 0:
                qdepth -= 1
        out.append(toks[k])
        k += 1
    return out


def _read_call_args(toks, lparen_idx):
    """Read comma-separated argument token lists inside a call's parentheses."""
    args = []
    cur = []
    depth = 1
    k = lparen_idx + 1
    n = len(toks)
    while k < n and depth > 0:
        tk, tv, _ = toks[k]
        if tk == "OP":
            if tv in ("(", "[", "{"):
                depth += 1
                cur.append(toks[k])
            elif tv in (")", "]", "}"):
                depth -= 1
                if depth == 0:
                    if cur or args:
                        args.append(cur)
                    break
                cur.append(toks[k])
            elif depth == 1 and tv == ",":
                args.append(cur)
                cur = []
            else:
                cur.append(toks[k])
        else:
            cur.append(toks[k])
        k += 1
    return args


def _unquote(s):
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ("'", '"'):
        return s[1:-1]
    return None


def find_non_literal_sinks(code, start_line=1):
    """Return list of (sink_kind, line) for non-literal dangerous DOM sinks in JS code."""
    if not QUICK_RE.search(code):
        return []
    toks = tokenize_js(code, start_line)
    n = len(toks)
    hits = []
    for i in range(n):
        tk, tv, _ = toks[i]
        # Property access via '.' or '?.'
        if tk == "OP" and tv in (".", "?.") and i + 2 < n:
            prop_k, prop_v, prop_l = toks[i + 1]
            if prop_k == "IDENT" and prop_v in ("innerHTML", "outerHTML"):
                if toks[i + 2][0] == "OP" and toks[i + 2][1] in ("=", "+="):
                    rhs = _read_rhs(toks, i + 3)
                    if not _is_literal_tokens(rhs):
                        hits.append((prop_v, prop_l))
            elif prop_k == "IDENT" and prop_v == "insertAdjacentHTML":
                if toks[i + 2][:2] == ("OP", "("):
                    args = _read_call_args(toks, i + 2)
                    if len(args) < 2 or not _is_literal_tokens(args[1]):
                        hits.append(("insertAdjacentHTML", prop_l))
            elif prop_k == "IDENT" and prop_v == "createContextualFragment":
                if toks[i + 2][:2] == ("OP", "("):
                    args = _read_call_args(toks, i + 2)
                    if len(args) < 1 or not _is_literal_tokens(args[0]):
                        hits.append(("createContextualFragment", prop_l))
        # Bracket access: el["innerHTML"] = ..., el["insertAdjacentHTML"](...)
        elif tk == "OP" and tv == "[" and i + 3 < n:
            if toks[i + 1][0] == "STR" and toks[i + 2][:2] == ("OP", "]"):
                prop = _unquote(toks[i + 1][1])
                prop_l = toks[i + 1][2]
                if prop in ("innerHTML", "outerHTML") and toks[i + 3][0] == "OP" and toks[i + 3][1] in ("=", "+="):
                    rhs = _read_rhs(toks, i + 4)
                    if not _is_literal_tokens(rhs):
                        hits.append((prop, prop_l))
                elif prop == "insertAdjacentHTML" and toks[i + 3][:2] == ("OP", "("):
                    args = _read_call_args(toks, i + 3)
                    if len(args) < 2 or not _is_literal_tokens(args[1]):
                        hits.append(("insertAdjacentHTML", prop_l))
                elif prop == "createContextualFragment" and toks[i + 3][:2] == ("OP", "("):
                    args = _read_call_args(toks, i + 3)
                    if len(args) < 1 or not _is_literal_tokens(args[0]):
                        hits.append(("createContextualFragment", prop_l))
        # document.write / document.writeln / contentDocument.write
        if tk == "IDENT" and tv in ("document", "contentDocument") and i + 3 < n:
            if (
                toks[i + 1][0] == "OP"
                and toks[i + 1][1] in (".", "?.")
                and toks[i + 2][0] == "IDENT"
                and toks[i + 2][1] in ("write", "writeln")
                and toks[i + 3][:2] == ("OP", "(")
            ):
                args = _read_call_args(toks, i + 3)
                if args and any(not _is_literal_tokens(a) for a in args):
                    hits.append(("document.write", toks[i + 2][2]))
            elif (
                toks[i + 1][:2] == ("OP", "[")
                and i + 4 < n
                and toks[i + 2][0] == "STR"
                and _unquote(toks[i + 2][1]) in ("write", "writeln")
                and toks[i + 3][:2] == ("OP", "]")
                and toks[i + 4][:2] == ("OP", "(")
            ):
                args = _read_call_args(toks, i + 4)
                if args and any(not _is_literal_tokens(a) for a in args):
                    hits.append(("document.write", toks[i + 2][2]))
    return hits


def scan_file(path):
    """Scan one .js, .mjs, or .html file and return [(sink_kind, line), ...]."""
    try:
        text = open(path, encoding="utf-8", errors="replace").read()
    except OSError:
        return []
    if not QUICK_RE.search(text):
        return []
    if path.endswith(".html"):
        parser = _ScriptExtractor()
        parser.feed(text)
        hits = []
        for start_line, code in parser.scripts:
            hits.extend(find_non_literal_sinks(code, start_line))
        return hits
    return find_non_literal_sinks(text, 1)


def _resolve_targets(root_arg):
    """Resolve (report_base, [(scan_dir, extensions), ...]) for any CLI invocation."""
    if root_arg is None:
        site_dir = _SCRIPT_SITE_ROOT
        repo_root = os.path.dirname(site_dir)
        targets = []
        scripts_dir = os.path.join(site_dir, "scripts")
        if os.path.isdir(scripts_dir):
            targets.append((scripts_dir, (".js", ".mjs")))
        sources_dir = os.path.join(repo_root, "sources")
        if os.path.isdir(sources_dir):
            targets.append((sources_dir, (".js", ".mjs", ".html")))
        return repo_root, targets

    root = os.path.abspath(root_arg)
    parent = os.path.dirname(root)
    # builder/build.py passes --root <repo>/site; include sibling <repo>/sources too.
    if (
        os.path.basename(root) == "site"
        and os.path.isdir(os.path.join(root, "scripts"))
        and os.path.isdir(os.path.join(parent, "sources"))
    ):
        return parent, [
            (os.path.join(root, "scripts"), (".js", ".mjs")),
            (os.path.join(parent, "sources"), (".js", ".mjs", ".html")),
        ]

    targets = []
    if os.path.isdir(os.path.join(root, "site", "scripts")):
        targets.append((os.path.join(root, "site", "scripts"), (".js", ".mjs")))
    if os.path.isdir(os.path.join(root, "scripts")):
        targets.append((os.path.join(root, "scripts"), (".js", ".mjs")))
    if os.path.isdir(os.path.join(root, "sources")):
        targets.append((os.path.join(root, "sources"), (".js", ".mjs", ".html")))
    return root, targets


def main(argv=None):
    ap = argparse.ArgumentParser(description="Enforce safe-html DOM sink gate.")
    ap.add_argument("--root", default=None, help="site/ or repository root to scan")
    ap.add_argument("--strict", action="store_true", help="disallow legacy baseline caps")
    args = ap.parse_args(argv)

    report_base, targets = _resolve_targets(args.root)
    failures = []
    waived_legacy = 0
    waived_vendor = 0
    seen_paths = set()

    for scan_dir, exts in targets:
        for dp, dn, fn in os.walk(scan_dir):
            dn[:] = sorted(d for d in dn if not d.startswith(".") and d != "__pycache__")
            for f in sorted(fn):
                if not f.endswith(exts):
                    continue
                full = os.path.join(dp, f)
                if full in seen_paths:
                    continue
                seen_paths.add(full)
                rel = os.path.relpath(full, report_base).replace(os.sep, "/")
                if any(part in ("/" + rel) for part in SKIP_PARTS):
                    continue
                hits = scan_file(full)
                if not hits:
                    continue
                by_kind = {}
                for kind, line in hits:
                    by_kind.setdefault(kind, []).append(line)
                key = unversioned(rel)
                for kind, lines in sorted(by_kind.items()):
                    v_cap = VENDOR_CAPS.get(key, {}).get(kind, 0)
                    l_cap = 0 if args.strict else LEGACY_CAPS.get(key, {}).get(kind, 0)
                    allowed = v_cap + l_cap
                    waived_vendor += min(len(lines), v_cap)
                    waived_legacy += min(max(0, len(lines) - v_cap), l_cap)
                    if len(lines) > allowed:
                        for ln in lines[allowed:]:
                            failures.append(
                                "%s:%d [%s] (found %d, allowed %d)"
                                % (rel, ln, kind, len(lines), allowed)
                            )

    if failures:
        for item in failures[:40]:
            print("FAIL safe-html sink: " + item)
        if len(failures) > 40:
            print("FAIL safe-html sink: ... and %d more" % (len(failures) - 40))
        print("safe-html gate: FAIL (%d unwaived non-literal sink(s))" % len(failures))
        return 1

    print(
        "safe-html gate: OK (0 unwaived non-literal sinks; %d legacy baseline, %d vendor exception)"
        % (waived_legacy, waived_vendor)
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
