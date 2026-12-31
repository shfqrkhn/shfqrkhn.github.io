"""[hidden] must beat display rules in shared and app CSS.

Flip HIDDEN_STRICT to True only when this check reports 0 warnings on main;
builder/test_hidden_display.py enforces that pairing.
"""
import glob
import os
import re
import sys

HOME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# True only when this gate prints 0 warnings on main (see test_hidden_display.py).
HIDDEN_STRICT = True
sys.path.insert(0, os.path.join(HOME, "builder"))
from vendor_inline import inline_kit  # noqa: E402  (shared kit stylesheets sit behind /* @@KIT-CSS:<Name>@@ */ markers)

DISPLAY = re.compile(r"\bdisplay\s*:", re.I)
HIDDEN_GLOBAL = re.compile(r"\[hidden\]\s*\{[^}]*\bdisplay\s*:\s*none\s*!important", re.I | re.S)
HIDDEN_GLOBAL_ANY = re.compile(r"\[hidden\]\s*\{[^}]*\bdisplay\s*:\s*none\s*!important", re.I | re.S)
COMPETING_IMPORTANT = re.compile(
    r"\[hidden\][^{]*\{[^}]*\bdisplay\s*:(?!\s*none\b)\s*[^;}]+!important", re.I
)
STYLE_BLOCK = re.compile(r"<style[^>]*>(.*?)</style>", re.I | re.S)
INLINE_HIDDEN_STYLE = re.compile(
    r"<\w+[^>]*\shidden\b[^>]*\bstyle\s*=\s*['\"][^'\"]*\bdisplay\s*:", re.I
)
JS_S1_DISPLAY = re.compile(r"\bS1\s*\(\s*[^,]+,\s*\{[^}]*\bdisplay\s*:", re.S)
JS_STYLE_DISPLAY = re.compile(r"\.style\.(?:display|setProperty)\s*(?:=|\()", re.I)


def strip_css_comments(text):
    return re.sub(r"/\*.*?\*/", "", text, flags=re.S)


def strip_at_media_blocks(css):
    """Drop @media { ... } blocks so global rules can be judged fairly."""
    out, i, n = [], 0, len(css)
    while i < n:
        j = css.find("@media", i)
        if j < 0:
            out.append(css[i:])
            break
        out.append(css[i:j])
        i = j + 6
        while i < n and css[i] != "{":
            i += 1
        if i >= n:
            break
        depth, i = 1, i + 1
        while i < n and depth:
            if css[i] == "{":
                depth += 1
            elif css[i] == "}":
                depth -= 1
            i += 1
    return "".join(out)


def effective_global_override(css):
    body = strip_css_comments(strip_at_media_blocks(css))
    return bool(HIDDEN_GLOBAL.search(body))


def media_only_hidden_override(css):
    plain = strip_css_comments(css)
    return bool(HIDDEN_GLOBAL_ANY.search(plain)) and not effective_global_override(css)


def competing_hidden_important(css):
    """[hidden] rules with display:!important that is not none (beats the global fix)."""
    return [m.group(0)[:120] for m in COMPETING_IMPORTANT.finditer(strip_css_comments(css))]


def sample_display_selectors(css, limit=4):
    sels = []
    for sel, body in re.findall(r"([^{}]+)\{([^}]*)\}", strip_css_comments(css)):
        sel = sel.strip()
        if not DISPLAY.search(body):
            continue
        if re.search(r"@(?:media|font-face|keyframes)", sel, re.I):
            continue
        if "base64" in sel or "url(" in sel.lower():
            continue
        first = sel.split(",")[-1].strip()
        if not first.startswith((".", "#", "[", ":")) and not re.match(r"^[a-z][\w-]*$", first, re.I):
            continue
        if first in sels:
            continue
        sels.append(first[:72])
        if len(sels) >= limit:
            break
    if not sels and ".flip .fd" in css:
        sels.append(".flip .fd")
    return sels


def scan_css_sheet(label, css):
    issues = []
    if not DISPLAY.search(strip_css_comments(css)):
        return issues
    if not effective_global_override(css):
        sels = sample_display_selectors(css)
        tail = ", ".join(sels) if sels else "(display rules, no sampled selector)"
        issues.append(
            {"file": label, "kind": "missing-global", "detail": tail}
        )
    if media_only_hidden_override(css):
        issues.append(
            {"file": label, "kind": "media-trapped", "detail": "[hidden]{display:none!important} only inside @media"}
        )
    for hit in competing_hidden_important(css):
        issues.append({"file": label, "kind": "competing-important", "detail": hit})
    return issues


def scan_html_sources(path, rel):
    issues = []
    html = inline_kit(open(path, "rb").read(), path).decode("utf-8", "replace")
    for block in STYLE_BLOCK.findall(html):
        issues.extend(scan_css_sheet(rel + " <style>", block))
    for m in INLINE_HIDDEN_STYLE.finditer(html):
        snippet = m.group(0)[:100].replace("\n", " ")
        issues.append(
            {"file": rel, "kind": "inline-style", "detail": snippet}
        )
    return issues


def scan_js_sources(path, rel):
    issues = []
    text = open(path, encoding="utf-8", errors="replace").read()
    issues.extend(scan_css_sheet(rel, text))
    if JS_S1_DISPLAY.search(text):
        issues.append(
            {
                "file": rel,
                "kind": "js-s1-display",
                "detail": "S1(..., { display: ... }) sets inline display (see ENGN-KD)",
            }
        )
    if JS_STYLE_DISPLAY.search(text):
        issues.append(
            {
                "file": rel,
                "kind": "js-style-display",
                "detail": ".style.display or setProperty (must not bypass [hidden])",
            }
        )
    # .hidden = without setAttribute is OK in HTML5 (reflects attribute); flag CSS class .hidden only.
    if re.search(r"\.hidden\s*\{[^}]*\bdisplay\s*:", text, re.I):
        issues.append(
            {
                "file": rel,
                "kind": "css-class-hidden",
                "detail": ".hidden class display is not the HTML hidden attribute",
            }
        )
    return issues


def iter_targets():
    ui = os.path.join(HOME, "site", "scripts", "ui.css")
    if os.path.isfile(ui):
        yield "site/scripts/ui.css", "css", ui
    for path in sorted(glob.glob(os.path.join(HOME, "site", "scripts", "rebuild", "*.css"))):
        yield (
            os.path.relpath(path, HOME).replace("\\", "/"),
            "css",
            path,
        )
    for path in sorted(glob.glob(os.path.join(HOME, "sources", "engine", "*"))):
        if os.path.isfile(path):
            yield (
                os.path.relpath(path, HOME).replace("\\", "/"),
                "js",
                path,
            )
    for path in sorted(glob.glob(os.path.join(HOME, "sources", "apps", "*.html"))):
        yield (
            os.path.relpath(path, HOME).replace("\\", "/"),
            "html",
            path,
        )


def format_warn(issue):
    return "WARN %s | %s: %s" % (issue["file"], issue["kind"], issue["detail"])


def _standalone_pinned_sources():
    """Source paths of digest-pinned standalone builds (sealed third-party files, published byte for byte)."""
    import json

    reg_path = os.path.join(HOME, "builder", "registry.json")
    if not os.path.isfile(reg_path):
        return set()
    reg = json.load(open(reg_path, encoding="utf-8"))
    return {"sources/" + p["source"] for p in reg["pages"] if p.get("standalone_sha256") and p.get("source")}


def collect_issues():
    items = []
    pinned = _standalone_pinned_sources()
    for label, kind, path in iter_targets():
        if label in pinned:
            continue
        if kind == "css":
            css = open(path, encoding="utf-8", errors="replace").read()
            items.extend(scan_css_sheet(label, css))
        elif kind == "html":
            items.extend(scan_html_sources(path, label))
        else:
            items.extend(scan_js_sources(path, label))
    return items


def main():
    issues = collect_issues()
    missing = [i for i in issues if i["kind"] == "missing-global"]
    for issue in issues:
        print(format_warn(issue))
    strict_fail = HIDDEN_STRICT and missing
    if strict_fail:
        print("hidden display gate: %d failure(s)" % len(missing))
        return 1
    print(
        "hidden display gate: OK (%d warn%s, %d missing-global)"
        % (len(issues), "" if len(issues) == 1 else "s", len(missing))
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())