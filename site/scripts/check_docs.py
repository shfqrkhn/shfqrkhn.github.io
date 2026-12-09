"""Documentation gate. Standard library only. Run from anywhere: python site/scripts/check_docs.py

The repository documents must be high signal and low noise, cheap to read and cheap for an AI to load:
  - no filler or slop phrases (SLOP rubric), no em or en dashes, no emoji
  - DRY: no sentence of 10 or more words appears twice (one rule, one home)
  - readable: Flesch-Kincaid grade and average sentence length stay under a limit per document
  - structure: one H1 first, no skipped heading levels, every code fence names its language
  - token budget: each document stays under its size budget (trim text, or adjust the budget in this file on purpose)
  - AGENTS.md byte over budget fails the gate (agent router; FRAMEWORK lesson 14). Other listed documents WARN only.
    Soft versus hard doc and site size gates: docs/FRAMEWORK.md#p-11-size-gates
Other problems fail the check.
"""
import os, re, sys

HOME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# document: (max bytes, max Flesch-Kincaid grade, max average sentence length in words)
DOCS = {
    "README.md": (6_000, 10, 18),
    "AGENTS.md": (4_600, 10, 20),  # a router: rules live in docs/FRAMEWORK.md; O-09 resumption block
    "CONTRIBUTING.md": (1_500, 10, 18),
    "SECURITY.md": (3_200, 11, 20),
    "docs/PRIVACY.md": (4_500, 10, 20),
    "docs/FRAMEWORK.md": (52_000, 12, 22),
    "docs/HOWTO.md": (24_000, 12, 22),
    "docs/CHANGELOG.md": (8_000, 12, 22),
    "docs/STAGE0-BASELINE.md": (4_500, 11, 20),
    "docs/STAGE0-ROLLBACK.md": (5_500, 11, 20),
    "docs/STAGE0-OWNER.md": (6_500, 11, 20),
    "docs/BACKLOG.md": (5_000, 12, 22),
    "docs/STATUS.md": (6_500, 12, 22),
    "docs/rebuild/PLAN.md": (18_000, 12, 22),
    "docs/rebuild/FOSS-SHOPPING.md": (12_000, 12, 22),
    "docs/rebuild/ADR-001-visual-system.md": (3_500, 11, 20),
    "docs/rebuild/COMPONENTS.md": (4_000, 11, 20),
    "docs/design/concepts/README.md": (3_000, 11, 20),
}
# AGENTS.md alone hard-fails on byte budget; other listed docs WARN (FRAMEWORK lesson 14, O-09).
AGENTS_BYTE_HARD_FAIL = "AGENTS.md"
JUSTIFY_SIZE = " (state measured size and reason in the PR; docs/FRAMEWORK.md#p-11-size-gates)"
FILLER = ("in order to", "it is important to note", "please note", "basically", "obviously", "needless to say", "it should be noted",
          "due to the fact", "at this point in time", "a number of", "as a matter of fact", "it goes without saying", "needless")
# anti-slop rubric (stop-slop, unslop): stock AI phrasing and hype words; checked in prose only (code and tables are skipped)
SLOP = re.compile(r"\b(delve[sd]?|leverag(?:e|es|ed|ing)|seamless(?:ly)?|game[- ]chang\w*|cutting[- ]edge|tapestry|in today['\u2019]s|dive into|elevate[sd]?|empower(?:s|ed|ing)?|revolutioni[sz]\w*|synerg\w*|let['\u2019]s explore|it['\u2019]s worth noting)\b", re.I)
EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿⬀-⯿\ufe0f\u203c\u2122\u2139\u2194-\u21aa\u2300-\u23ff\u25a0-\u25ff]")
AGENT_BC = re.compile(r"\bbc-[0-9a-f]{8}\b", re.I)
BACKTICK = re.compile(r"`([^`\n]+)`")
errors = []
warnings = []


def _tracked_markdown_extra():
    """Markdown outside the DOCS budget table still gets hygiene warnings."""
    out = []
    for name in (".github/pull_request_template.md",):
        p = os.path.join(HOME, name)
        if os.path.isfile(p):
            out.append(name)
    for d in ("docs", "converge"):
        root = os.path.join(HOME, d)
        if not os.path.isdir(root):
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [x for x in dirnames if not x.startswith(".") and x not in ("__pycache__", "receipts")]
            for fn in filenames:
                if not fn.endswith(".md"):
                    continue
                rel = os.path.relpath(os.path.join(dirpath, fn), HOME).replace("\\", "/")
                if rel not in DOCS:
                    out.append(rel)
    return sorted(set(out))


def _warn_public_hygiene(rel, raw):
    if AGENT_BC.search(raw):
        msg = "%s: cloud agent id (remove from public docs)" % rel
        warnings.append(msg)
        print("WARN " + msg, file=sys.stderr)
    for m in BACKTICK.finditer(raw):
        token = m.group(1).strip()
        if "://" in token or " " in token or len(token) < 4:
            continue
        if "/" not in token and not token.endswith(".py") and not token.endswith(".json"):
            continue
        candidate = os.path.normpath(os.path.join(HOME, token.replace("\\", "/")))
        if token.startswith("docs/") or token.startswith("builder/") or token.startswith("converge/") or token.startswith("sources/"):
            if not os.path.exists(candidate):
                msg = "%s: backtick path missing near line %d" % (rel, raw.count("\n", 0, m.start()) + 1)
                warnings.append(msg)
                print("WARN " + msg, file=sys.stderr)


def prose(text):
    """The text a person reads: no code, tables, comments, inline code or link targets."""
    t = re.sub(r"```.*?```", "", text, flags=re.S)
    t = re.sub(r"<!--.*?-->", "", t, flags=re.S)
    t = re.sub(r"^\|.*$", "", t, flags=re.M)
    t = re.sub(r"`[^`\n]*`", "x", t)
    t = re.sub(r"\]\([^)]*\)", "]", t)
    return t


def sentences(t):
    return [s.strip(" -*#>") for s in re.split(r"(?<=[.!?])\s+|\n+", t) if len(s.split()) >= 3]


def syllables(w):
    w = w.lower()
    n = len(re.findall(r"[aeiouy]+", w))
    if w.endswith("e") and n > 1:
        n -= 1
    return max(n, 1)


def grade(t):
    words = re.findall(r"[A-Za-z']+", t)
    sents = sentences(t)
    if not words or not sents:
        return 0.0, 0.0
    avg = len(words) / len(sents)
    return 0.39 * avg + 11.8 * sum(syllables(w) for w in words) / len(words) - 15.59, avg


def main():
    seen = {}
    for rel, (budget, max_grade, max_avg) in DOCS.items():
        path = os.path.join(HOME, *rel.split("/"))
        if not os.path.exists(path):
            errors.append("%s: the document is missing (update the list in check_docs.py if it moved)" % rel)
            continue
        try:
            raw = open(path, encoding="utf-8-sig").read()
        except UnicodeDecodeError:
            errors.append("%s: the document must be UTF-8 text" % rel)
            continue
        if not raw.strip():
            errors.append("%s: the document is empty" % rel)
        low = re.sub(r"[\s\u00a0]+", " ", raw.lower())  # one space between words, so a line break or a no-break space cannot hide a phrase
        if len(raw.encode("utf-8")) > budget:
            msg = "%s: %d bytes is over its %d byte budget (trim text, or adjust the budget in check_docs.py on purpose)" % (rel, len(raw.encode("utf-8")), budget)
            if rel == AGENTS_BYTE_HARD_FAIL:
                errors.append(msg)
            else:
                warn = msg + JUSTIFY_SIZE
                warnings.append(warn)
                print("WARN " + warn, file=sys.stderr)
                print("WARN " + warn)
        for f in FILLER:
            if f in low:
                errors.append("%s: filler phrase '%s' (say it shorter)" % (rel, f))
        for m in SLOP.finditer(re.sub(r"[\s\u00a0]+", " ", prose(raw))):
            errors.append("%s: slop phrase '%s' (plain words, one fact once)" % (rel, m.group(0)))
        if re.search("[\u2012-\u2015\u2212]", raw):
            errors.append("%s: em or en dash (house style)" % rel)
        if EMOJI.search(raw):
            errors.append("%s: emoji (house style)" % rel)
        _warn_public_hygiene(rel, raw)
        g, avg = grade(prose(raw))
        if g > max_grade:
            errors.append("%s: reading grade %.1f is over %d (shorter sentences, plainer words)" % (rel, g, max_grade))
        if avg > max_avg:
            errors.append("%s: average sentence is %.1f words, over %d" % (rel, avg, max_avg))
        level, fence, first = 0, False, True
        for n, line in enumerate(raw.split("\n"), 1):
            if line.startswith("```"):
                if not fence and line.strip() == "```":
                    errors.append("%s:%d: code fence without a language" % (rel, n))
                fence = not fence
                continue
            if fence:
                continue
            m = re.match(r"(#{1,6}) ", line)
            if m:
                lv = len(m.group(1))
                if first and lv != 1:
                    errors.append("%s:%d: the first heading must be H1" % (rel, n))
                if not first and lv == 1:
                    errors.append("%s:%d: a second H1" % (rel, n))
                if level and lv > level + 1:
                    errors.append("%s:%d: heading jumps from H%d to H%d" % (rel, n, level, lv))
                level, first = lv, False
            if line != line.rstrip():
                errors.append("%s:%d: trailing whitespace" % (rel, n))
        for s in sentences(prose(raw)):
            if len(s.split()) >= 10:
                seen.setdefault(re.sub(r"\s+", " ", s.lower()), []).append(rel)
    for s, where in seen.items():
        if len(where) > 1:
            errors.append("DRY: one sentence appears %d times (%s): %s" % (len(where), ", ".join(sorted(set(where))), s[:80]))
    for rel in _tracked_markdown_extra():
        path = os.path.join(HOME, *rel.split("/"))
        if not os.path.isfile(path):
            continue
        try:
            raw = open(path, encoding="utf-8-sig").read()
        except UnicodeDecodeError:
            continue
        _warn_public_hygiene(rel, raw)
    if warnings:
        print("docs gate: %d warning(s)" % len(warnings))
    if errors:
        print("docs gate: %d problem(s)" % len(errors))
        for e in errors[:40]:
            print("  FAIL " + e)
        sys.exit(1)
    print("docs gate: OK (%d documents)" % len(DOCS))


if __name__ == "__main__":
    main()
