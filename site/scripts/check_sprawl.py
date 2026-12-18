"""Sprawl gate: fixed hub groups, frozen topics and kinds, new-page justification, pun names.
Hub Apps may use #appFilter (name filter only); free-form search/filter chrome stays out.
Run by builder/build.py after the site tree exists. Standard library only."""
import json
import os
import re
import sys

HOME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OM = os.path.join(HOME, "builder")
OUT = os.path.join(HOME, "site")
BASE = json.load(open(os.path.join(OM, "sprawl-baseline.json"), encoding="utf-8"))
errors = []
STOP = {"the", "and", "for", "with", "your", "from", "that", "this", "into", "over", "under", "about", "their", "have", "will"}


def words(s):
    return {w for w in re.findall(r"[a-z]{4,}", (s or "").lower()) if w not in STOP}


def jaccard(a, b):
    if not a or not b:
        return 0.0
    u = a | b
    return len(a & b) / len(u) if u else 0.0


topics_live = set()
for g in BASE["hub_groups"]:
    topics_live |= set(g["topics"])

top = json.load(open(os.path.join(OM, "topics.json"), encoding="utf-8"))
ids = {t["id"] for t in top}
frozen = set(BASE["topics_frozen"])
if ids != frozen:
    extra = sorted(ids - frozen)
    missing = sorted(frozen - ids)
    if extra:
        errors.append("topics.json adds topics not in sprawl-baseline.json: " + ", ".join(extra))
    if missing:
        errors.append("topics.json dropped frozen topics: " + ", ".join(missing))

reg = json.load(open(os.path.join(OM, "registry.json"), encoding="utf-8"))
pages = reg["pages"] if isinstance(reg, dict) else reg
known = set(BASE["page_ids"])
pun = re.compile(BASE["pun_word_pattern"])
threshold = float(BASE.get("near_duplicate_jaccard", 0.62))

live = [p for p in pages if not p.get("archived")]
for p in pages:
    who = p.get("id", "?")
    if p.get("kind") not in BASE["kinds_frozen"]:
        errors.append("%s: kind '%s' is not one of the frozen kinds" % (who, p.get("kind")))
    if not p.get("archived") and p.get("topic") not in topics_live:
        errors.append("%s: live page topic '%s' is outside the four hub groups (fold into an app or archive)" % (who, p.get("topic")))
    if who not in known:
        j = (p.get("new_app_justification") or "").strip()
        if len(j.split()) < 25:
            errors.append(
                "%s: new registry page needs new_app_justification (25+ words: no host app, distinct job, budgets, duplication check)"
            )
        known.add(who)
    if not p.get("archived"):
        first = (p.get("title") or "").split(None, 1)[0]
        if first and not pun.match(first):
            errors.append("%s: title pun '%s' must be CamelCase (NoodleNudge style)" % (who, first))

for i, a in enumerate(live):
    wa = words(a.get("tagline", "") + " " + a.get("blurb", ""))
    for b in live[i + 1 :]:
        wb = words(b.get("tagline", "") + " " + b.get("blurb", ""))
        if jaccard(wa, wb) >= threshold:
            errors.append(
                "near-duplicate purpose: %s and %s (tagline/blurb overlap %.0f%%; fold or differentiate)"
                % (a.get("id"), b.get("id"), jaccard(wa, wb) * 100)
            )

build_py = open(os.path.join(OM, "build.py"), encoding="utf-8").read()
gm = re.search(r"GROUPS\s*=\s*(\[.*?\])\s*\nGROUP_OF", build_py, re.S)
if not gm:
    errors.append("build.py: could not read GROUPS for sprawl check")
else:
    got = []
    for m in re.finditer(r'\("([^"]+)",\s*"([^"]+)",\s*\(([^)]*)\)', gm.group(1)):
        topics = tuple(x.strip().strip("'\"") for x in m.group(3).split(",") if x.strip())
        got.append((m.group(1), m.group(2), topics))
    want = [(g["id"], g["title"], tuple(g["topics"])) for g in BASE["hub_groups"]]
    if got != want:
        errors.append("hub GROUPS in build.py do not match builder/sprawl-baseline.json (four groups are fixed)")

hub = os.path.join(OUT, "index.html")
if os.path.isfile(hub):
    h = open(hub, encoding="utf-8", errors="replace").read().lower()
    if "data-k=" in h or 'id="search"' in h or re.search(r'class="[^"]*\bsearch\b', h):
        errors.append("hub index.html must not add tile search indexes or generic search chrome")
    if 'type="search"' in h:
        errors.append("hub index.html must not use type=search; use #appFilter with type=text role=searchbox")
    if 'id="appfilter"' not in h:
        errors.append("hub Apps panel must include #appFilter for local name filtering")

if errors:
    print("sprawl gate failed:\n" + "\n".join("  - " + e for e in errors))
    sys.exit(1)
print("sprawl gate: %d live pages, %d hub groups, topics frozen at %d" % (len(live), len(BASE["hub_groups"]), len(frozen)))
sys.exit(0)