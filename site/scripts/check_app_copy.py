"""Lightweight anti-slop gate for user-facing app chrome: registry blurbs and taglines, and short visible strings in app HTML.
Does not scan JSON course data, script bundles, or RecipeRolodex/WalkthroughWizard lesson bodies. Run: python site/scripts/check_app_copy.py"""
import json, os, re, sys

HOME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REG = os.path.join(HOME, "builder", "registry.json")
APPS = os.path.join(HOME, "sources", "apps")
SKIP = re.compile(r"RecipeRolodex|WalkthroughWizard", re.I)
SLOP = re.compile(
    r"\b(delve[sd]?|leverag(?:e|es|ed|ing)|seamless(?:ly)?|game[- ]chang\w*|cutting[- ]edge|tapestry|in today['\u2019]s|dive into|elevate[sd]?|empower(?:s|ed|ing)?|revolutioni[sz]\w*|synerg\w*|let['\u2019]s explore|it['\u2019]s worth noting)\b",
    re.I,
)
EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿⬀-⯿\ufe0f\u203c\u2122\u2139\u2194-\u21aa\u2300-\u23ff\u25a0-\u25ff]")
errors = []


def check_text(label, text):
    t = re.sub(r"[\s\u00a0]+", " ", text or "")
    for m in SLOP.finditer(t):
        errors.append("%s: slop phrase '%s'" % (label, m.group(0)))
    if EMOJI.search(t):
        errors.append("%s: emoji in chrome text" % label)


reg = json.load(open(REG, encoding="utf-8"))
for p in reg["pages"]:
    who = p.get("id", "?")
    for field in ("blurb", "tagline"):
        if field in p and isinstance(p[field], str):
            check_text("registry %s %s" % (who, field), p[field])

if os.path.isdir(APPS):
    for fn in sorted(os.listdir(APPS)):
        if not fn.endswith(".html") or SKIP.search(fn):
            continue
        path = os.path.join(APPS, fn)
        raw = open(path, encoding="utf-8", errors="replace").read()
        # Visible chrome only: title, description, aria-label, title= on controls, button/link text outside scripts.
        body = re.sub(r"<script\b[^>]*>[\s\S]*?</script[^>]*>", " ", raw, flags=re.I)
        body = re.sub(r"<style\b[^>]*>[\s\S]*?</style[^>]*>", " ", body, flags=re.I)
        body = re.sub(r"<!--[\s\S]*?-->", " ", body)
        body = re.sub(r"<script\b[^>]*>[\s\S]*", " ", body, flags=re.I)
        for m in re.finditer(r"<title[^>]*>([^<]+)</title>", body, re.I):
            check_text(fn + " title", m.group(1))
        for m in re.finditer(r'content="([^"]{1,200})"', body):
            if "description" in raw[max(0, m.start() - 40) : m.start()]:
                check_text(fn + " description", m.group(1))
        for m in re.finditer(r'aria-label="([^"]{1,120})"', body):
            check_text(fn + " aria-label", m.group(1))
        for m in re.finditer(r"<button[^>]*>([^<]{1,80})</button>", body, re.I):
            check_text(fn + " button", m.group(1).strip())

if errors:
    print("\n".join(errors))
    sys.exit(1)
print("check_app_copy: ok")