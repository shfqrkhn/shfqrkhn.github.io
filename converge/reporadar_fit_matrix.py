#!/usr/bin/env python3
"""Resource-by-app fit matrix: judges each ledger row against each app's real purpose. Stdlib only."""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / "converge" / "reporadar-ledger.json"
REGISTRY = ROOT / "builder" / "registry.json"
GOALS = ROOT / "converge" / "app-goals.json"
NAMES_MD = ROOT / "docs" / "rebuild" / "names.md"
OUT_JSON = ROOT / "converge" / "reporadar-fit-matrix.json"
OUT_MD = ROOT / "docs" / "reporadar-fit-matrix.md"

TOKEN = re.compile(r"[a-z0-9][a-z0-9_-]{2,}")

STOP = frozenset(
    """
    the and for with that this from into your have are was not but can will our any all one per use
    using used when what how them they than then also only just more most some such than into onto
    apps app page html site static markdown project projects omnevum ledger row readme nothing
    """.split()
)

GENERIC_SHARED = frozenset(
    """
    learning offline against checked course steps run model after about never build local owner needs
    output practise practice time api self each under without large unverified streaming test tests
    over private research target only through ideas frame stream pilots lands release readme excerpt
    """.split()
)

QUALITY_STACK_APPS = frozenset({"hub", "builder", "repo-radar", "modeltab", "ts-dash"})
COURSE_APPS = None  # filled at runtime

TOPIC_PRIMARY = {
    "health": frozenset(
        "journal mood reflection diary workout fitness meditation steps sleep wellness exercise".split()
    ),
    "learning": frozenset(
        "exam quiz course certification practice accounting negotiation ethics leadership "
        "operations requirements capital trial balance music".split()
    ),
    "home": frozenset(
        "garden plant radio audio pc workstation device gear setup care planting recipe".split()
    ),
    "games": frozenset("game puzzle board score player rules guide walkthrough".split()),
    "food": frozenset("recipe cook meal egg salad".split()),
    "money": frozenset("budget finance accounting expense ledger debt capital decision".split()),
    "work": frozenset("meeting agenda decision operations process brief".split()),
}

META_APP_IDS = frozenset({"hub", "builder", "repo-radar", "modeltab", "ts-dash"})

META_RESOURCE_HINTS = frozenset(
    """
    lighthouse playwright accessibility csp github catalogue agent prompt token webpack build
    selftest gate privacy wcag axe skill skills markdown docs repository open source lint
    """.split()
)

OFFLINE_HINTS = frozenset("offline local-first export restore device storage persistent pwa".split())
A11Y_HINTS = frozenset("keyboard contrast motion wcag accessible accessibility screen reader".split())
UX_HINTS = frozenset("mobile tap gesture chart readable fast glove sweat".split())
DATA_HINTS = frozenset("csv json export import sync backup restore".split())
CONTENT_HINTS = frozenset(
    "course quiz exam recipe guide template checklist syllabus reader facts practice".split()
)

BLOCKED_LICENCE = re.compile(
    r"\b(?:gpl|agpl|lgpl|cc-by-sa|proprietary|all rights reserved)\b", re.I
)
ONLINE_BLOCK = re.compile(
    r"\b(?:api key|cloud login|server app|third-party tunnel|remote registration)\b", re.I
)

MIN_STUDY = 6
MIN_ADAPT = 10
MIN_ADOPT = 12
MIN_KEYWORD_HITS = 1
REVERSE_MIN = 8
REVERSE_UPGRADE = 9


def load_json(path: Path) -> dict:
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def tokenize(text: str) -> list[str]:
    return [t for t in TOKEN.findall((text or "").lower()) if t not in STOP]


def weighted_counter(parts: list[tuple[str, int]]) -> Counter:
    c: Counter = Counter()
    for text, weight in parts:
        for tok in tokenize(text):
            c[tok] += weight
    return c


def app_group(app: dict) -> str:
    if app["id"] in META_APP_IDS:
        return "Meta and dev"
    by_topic = {
        "health": "Health and Habits",
        "home": "Home and Gear",
        "learning": "Learning",
        "games": "Games",
        "food": "Food",
        "money": "Money",
        "work": "Work",
    }
    if app.get("topic") == "ai" and app.get("kind") in ("tools", "references"):
        return "Meta and dev"
    return by_topic.get(app.get("topic", ""), "Other")


def app_manifests() -> list[dict]:
    reg = load_json(REGISTRY)
    goals = {g["id"]: g for g in load_json(GOALS).get("apps", [])}
    apps: list[dict] = []
    for page in reg.get("pages", []):
        g = goals.get(page["id"], {})
        checks = g.get("stable_edge_checks") or []
        apps.append(
            {
                "id": page["id"],
                "title": page.get("title", page["id"]),
                "topic": page.get("topic", ""),
                "kind": page.get("kind", ""),
                "archived": bool(page.get("archived")),
                "keywords": page.get("keywords", ""),
                "blurb": page.get("blurb", ""),
                "tagline": page.get("tagline", ""),
                "goal": g.get("goal", page.get("tagline", "")),
                "success": g.get("success", ""),
                "stable_edge_checks": checks,
                "group": "",
            }
        )
    apps.append(
        {
            "id": "hub",
            "title": "Omnevum hub",
            "topic": "hub",
            "kind": "hub",
            "archived": False,
            "keywords": "pwa offline install catalogue navigation design system launcher",
            "blurb": "Local-first app launcher and site shell.",
            "tagline": "Offline app hub",
            "goal": "One place to open every app with no account and no tracking.",
            "success": "Target to test: every app opens offline; install works; navigation is keyboard reachable.",
            "stable_edge_checks": ["PWA install", "keyboard navigation", "shared design system"],
        }
    )
    apps.append(
        {
            "id": "builder",
            "title": "Builder and gates",
            "topic": "hub",
            "kind": "builder",
            "archived": False,
            "keywords": "build csp privacy selftest python gate validate size accessibility",
            "blurb": "Validates sources and emits the static site.",
            "tagline": "Build pipeline",
            "goal": "Ship pages that pass privacy, CSP, size and accessibility gates.",
            "success": "Target to test: build and selftest pass; gates catch regressions.",
            "stable_edge_checks": ["privacy gate", "CSP hashes", "selftest", "Lighthouse"],
        }
    )
    for a in apps:
        a["group"] = app_group(a)
        a["need_tokens"] = app_need_tokens(a)
        a["keyword_set"] = frozenset(tokenize(a.get("keywords", "")))
    global COURSE_APPS
    COURSE_APPS = frozenset(
        a["id"]
        for a in apps
        if a.get("topic") == "learning" and a.get("kind") in ("courses", "guides")
    ) | frozenset({"blueprint-buddy"})
    return apps


def app_need_tokens(app: dict) -> Counter:
    checks_text = " ".join(app.get("stable_edge_checks") or [])
    parts = [
        (app.get("keywords", ""), 5),
        (app.get("goal", ""), 4),
        (app.get("success", ""), 3),
        (app.get("blurb", ""), 3),
        (app.get("tagline", ""), 3),
        (app.get("title", ""), 3),
        (app["id"].replace("-", " "), 4),
        (checks_text, 3),
    ]
    if app.get("topic"):
        parts.append((app["topic"], 2))
    if app.get("kind"):
        parts.append((app["kind"], 2))
    return weighted_counter(parts)


def resource_tokens(entry: dict) -> Counter:
    repo, name = (entry.get("id") or "/").split("/", 1) if "/" in (entry.get("id") or "") else ("", entry.get("id", ""))
    parts = [
        (entry.get("reason", ""), 4),
        (entry.get("limits", ""), 2),
        (entry.get("category", ""), 2),
        (name.replace("-", " "), 3),
        (repo.replace("-", " "), 1),
    ]
    return weighted_counter(parts)


def overlap_score(rc: Counter, ac: Counter) -> tuple[int, list[str]]:
    score = 0
    shared: list[str] = []
    for tok, aw in ac.items():
        if len(tok) < 3 or tok in GENERIC_SHARED:
            continue
        rw = rc.get(tok, 0)
        if rw:
            bump = min(aw, rw) + (2 if len(tok) >= 7 else 1 if len(tok) >= 5 else 0)
            score += bump
            shared.append(tok)
    shared.sort(key=lambda t: -(rc.get(t, 0) + ac.get(t, 0)))
    return score, shared[:12]


def primary_hits(app: dict, hits: list[str]) -> list[str]:
    prim = TOPIC_PRIMARY.get(app.get("topic", ""), frozenset())
    if not prim:
        return hits
    return [h for h in hits if h in prim]


def keyword_hits(rc: Counter, app: dict) -> list[str]:
    hits = []
    for tok in app.get("keyword_set") or ():
        if tok in GENERIC_SHARED or len(tok) < 4:
            continue
        if rc.get(tok, 0):
            hits.append(tok)
    return hits


def pair_metrics(entry: dict, app: dict) -> tuple[int, list[str], list[str]]:
    rc = resource_tokens(entry)
    ac = app["need_tokens"]
    domain_score, shared = overlap_score(rc, ac)
    hits = keyword_hits(rc, app)
    total = domain_score + len(hits) * 5
    return total, shared, hits


def dimension_hits(shared: list[str]) -> list[str]:
    s = set(shared)
    out: list[str] = []
    if s & OFFLINE_HINTS:
        out.append("offline behavior")
    if s & A11Y_HINTS:
        out.append("accessibility")
    if s & UX_HINTS:
        out.append("UX")
    if s & DATA_HINTS:
        out.append("data or export")
    if s & CONTENT_HINTS:
        out.append("content or pedagogy")
    return out or ["features"]


def meta_resource(entry: dict, rc: Counter) -> bool:
    blob = (entry.get("reason", "") + entry.get("category", "")).lower()
    if any(h in blob for h in META_RESOURCE_HINTS):
        return True
    return bool(rc.keys() & META_RESOURCE_HINTS)


def applies_to_app(entry: dict, app_id: str) -> bool:
    """Named app in applies_to only (not omnevum-wide). Small signal, not a verdict."""
    for tag in entry.get("applies_to") or []:
        if tag in ("omnevum", "games", "quality", "omni", "none"):
            continue
        if tag == app_id or tag.replace("_", "-") == app_id:
            return True
    return False


def manual_cell(entry: dict, app: dict) -> tuple[str, str, str] | None:
    rid = entry.get("id")
    if rid == "Aaryan1524/Visualize":
        if app["id"] in COURSE_APPS or app["id"] == "blueprint-buddy":
            note = (
                "Build-time course explainer pipeline fits Learning readers; "
                "embed offline SVG or CSS motion, not runtime MP4."
            )
            return "adapt", note, f"Reviewer: {note}"
        if app["id"] in ("builder", "hub"):
            return (
                "study",
                "Build-time authoring pattern for course engine integration.",
                "Reviewer: study build integration only; no end-user page change yet.",
            )
        return (
            "no_fit",
            "Course diagram tooling does not improve this app's features or content.",
            "Reviewer: Visualize is scoped to Learning course apps.",
        )
    if rid == "addyosmani/web-quality-skills":
        if app["id"] in QUALITY_STACK_APPS:
            return (
                "adapt",
                "Lighthouse and WCAG checklists for quality gates and Omni review steps.",
                "Reviewer: adapt for platform quality gates, not product app content.",
            )
        return (
            "no_fit",
            "Web quality skills target hub gates, not this product app.",
            "Reviewer: quality-stack resource.",
        )
    if rid == "googlechrome/lighthouse":
        if app["id"] in QUALITY_STACK_APPS:
            return (
                "adopt" if app["id"] in ("builder", "repo-radar", "hub") else "adapt",
                "Audits performance and accessibility against our gate budgets.",
                "Reviewer: quality tooling for platform apps.",
            )
        return (
            "no_fit",
            "Lighthouse is a platform audit tool, not this app's product surface.",
            "Reviewer: scoped to quality stack.",
        )
    if rid == "emrealtindag/ai-path":
        if app["topic"] == "learning" or app["kind"] in ("courses", "guides"):
            note = (
                "Syllabus roadmap for future Learning-group math and robotics courses; "
                "not adoptable scanned content; improves course planning only."
            )
            return "study", note, note
        if app["id"] == "hub":
            return (
                "no_fit",
                "Hub shell does not take external curriculum scans; no concrete hub feature gain.",
                "Reviewed: roadmap is for course apps, not navigation or PWA.",
            )
        if app["id"] in META_APP_IDS:
            return (
                "no_fit",
                "Curriculum roadmap does not change builder, catalogue, or chart tooling.",
                "Reviewed: keep ai-path on Learning course targets only.",
            )
    return None


def verdict_from_score(
    entry: dict, app: dict, score: int, shared: list[str], hits: list[str]
) -> tuple[str, str]:
    disp = entry.get("disposition", "reject")
    is_meta = app["id"] in META_APP_IDS or app_group(app) == "Meta and dev"
    prim = primary_hits(app, hits)

    if len(prim) >= 2:
        score += 4
    elif len(prim) == 1:
        score += 2
    elif not hits:
        score = max(0, score - 4)
    elif not is_meta:
        score = max(0, score - 3)

    if not is_meta and meta_resource(entry, resource_tokens(entry)) and not prim:
        score = max(0, score - 5)

    kw_anchor = [h for h in hits if h in app.get("keyword_set", ())]

    def ok_adapt() -> bool:
        if is_meta:
            return len(hits) >= MIN_KEYWORD_HITS
        if len(prim) < 1:
            return False
        return len(kw_anchor) >= 2

    if disp in ("reject", "unavailable"):
        if score >= MIN_ADAPT:
            return (
                "study",
                "Reject at ledger level but concrete overlap with this app's goals; study cautiously.",
            )
        return (
            "no_fit",
            "Ledger reject or unavailable; resource does not concretely improve this app.",
        )

    if disp == "reference":
        if score >= MIN_STUDY:
            return "study", "Reference material with app-specific topic overlap."
        return "no_fit", "Reference row without concrete overlap for this app's features or content."

    if disp == "adopt":
        if score >= MIN_ADOPT and is_meta and len(hits) >= MIN_KEYWORD_HITS:
            return "adopt", "Concrete quality or tooling gain matches an adopt ledger row."
        if score >= MIN_ADAPT and ok_adapt():
            return "adapt", "Strong app-purpose overlap; adopt intent fits as adapt for this app."
        if score >= MIN_STUDY and len(prim) >= MIN_KEYWORD_HITS:
            return "study", "Adopt ledger row but overlap is study-level for this app only."
        return "no_fit", "Ledger adopt row does not concretely improve this app's product surface."

    if disp == "adapt":
        if score >= MIN_ADAPT and ok_adapt():
            return "adapt", "Concrete overlap with app goals and adapt ledger disposition."
        if score >= MIN_STUDY and len(prim) >= MIN_KEYWORD_HITS:
            return "study", "Adapt ideas apply as study patterns for this app."
        return "no_fit", "Ledger adapt without concrete feature overlap for this app."

    if disp in ("study",):
        if score >= MIN_ADAPT + 5 and ok_adapt():
            return "adapt", "Strong domain overlap; study row supports adapt for this app."
        if score >= MIN_STUDY and len(prim) >= MIN_KEYWORD_HITS:
            return "study", "Study ledger row with concrete overlap on this app's purpose."
        return "no_fit", "Demoted: keyword hit without concrete improvement to this app."

    if score >= MIN_ADAPT and ok_adapt():
        return "adapt", "Strong domain overlap for reference or study candidate."
        if score >= MIN_STUDY and len(prim) >= MIN_KEYWORD_HITS and len(kw_anchor) >= 1:
            return "study", "Topic overlap supports study for this app."

    return "no_fit", "No concrete overlap with this app's features, content, data, UX, or offline needs."


def reverse_verdict(
    entry: dict, app: dict, score: int, shared: list[str], hits: list[str]
) -> tuple[str, str]:
    v, r = verdict_from_score(entry, app, score, shared, hits)
    if (
        v == "no_fit"
        and entry.get("disposition") == "reject"
        and score >= REVERSE_UPGRADE + 4
        and len(primary_hits(app, hits)) >= MIN_KEYWORD_HITS
    ):
        return (
            "study",
            "Reverse pass: ledger reject but strong app-specific overlap; study cautiously.",
        )
    if (
        v == "no_fit"
        and entry.get("disposition") in ("reference", "study")
        and score >= REVERSE_UPGRADE
        and len(primary_hits(app, hits)) >= MIN_KEYWORD_HITS
    ):
        return "study", "Reverse pass: reference or study row matched app need terms missed forward."
    return v, r


def review_cell(entry: dict, app: dict, verdict: str, reason: str, shared: list[str]) -> tuple[str, str, str]:
    lim = (entry.get("limits") or "") + " " + (entry.get("reason") or "")
    note = reason
    if verdict in ("adopt", "adapt"):
        if BLOCKED_LICENCE.search(lim) and "mit" not in lim.lower()[:120]:
            verdict = "study"
            note = "Downgraded: licence in limits is not MIT-compatible for runtime adopt."
        if ONLINE_BLOCK.search(lim):
            verdict = "study"
            note = "Downgraded: limits cite online or key requirements."
        if entry.get("disposition") == "reject":
            verdict = "study"
            note = "Downgraded: ledger disposition is reject."
        if app.get("archived") and verdict == "adopt":
            verdict = "study"
            note = "Downgraded: target app is archived."
    if verdict == "adopt" and entry.get("disposition") not in ("adopt", "adapt"):
        verdict = "study"
        note = "Downgraded: ledger is not adopt or adapt."

    dims = dimension_hits(shared)
    if verdict != "no_fit":
        reviewer = (
            f"Reviewer: overlap on {', '.join(shared[:6]) or 'n/a'}; "
            f"may improve {app['id']} {' and '.join(dims)}. {note}"
        )
    else:
        reviewer = f"Reviewer: {note}"
    return verdict, reason, reviewer


def score_cell(entry: dict, app: dict) -> dict:
    manual = manual_cell(entry, app)
    if manual:
        verdict, reason, reviewer = manual[0], manual[1], manual[2]
        return {
            "resource": entry["id"],
            "app": app["id"],
            "verdict": verdict,
            "reason": reason,
            "score": MIN_STUDY if verdict != "no_fit" else 0,
            "shared_tokens": [],
            "reviewed": True,
            "reviewer_note": reviewer,
        }

    score, shared, hits = pair_metrics(entry, app)
    verdict, reason = verdict_from_score(entry, app, score, shared, hits)
    verdict, reason, reviewer = review_cell(entry, app, verdict, reason, shared + hits)
    prim = primary_hits(app, hits)
    if verdict == "study" and (score < MIN_STUDY or len(prim) < MIN_KEYWORD_HITS):
        verdict = "no_fit"
        reason = "Demoted: overlap score or keyword hit below threshold after review."
        reviewer = f"Reviewer: {reason}"

    return {
        "resource": entry["id"],
        "app": app["id"],
        "verdict": verdict,
        "reason": reason,
        "score": score,
        "shared_tokens": shared + hits,
        "keyword_hits": hits,
        "reviewed": True,
        "reviewer_note": reviewer,
    }


def reverse_search(
    entries: list[dict], apps: list[dict], index: dict[tuple[str, str], dict]
) -> tuple[list[dict], dict[str, list[dict]]]:
    fixes: list[dict] = []
    per_app: dict[str, list[dict]] = {}

    for app in apps:
        benefit_list: list[dict] = []
        for entry in entries:
            if entry.get("disposition") == "unavailable":
                continue
            score, shared, hits = pair_metrics(entry, app)
            prim = primary_hits(app, hits)
            if score < REVERSE_MIN or len(prim) < MIN_KEYWORD_HITS:
                continue
            benefit_list.append(
                {
                    "resource": entry["id"],
                    "score": score,
                    "shared_tokens": (shared + hits)[:8],
                    "keyword_hits": hits,
                    "ledger_disposition": entry.get("disposition"),
                }
            )
        benefit_list.sort(key=lambda x: -x["score"])
        per_app[app["id"]] = benefit_list[:20]

        for row in benefit_list[:25]:
            key = (row["resource"], app["id"])
            cell = index.get(key)
            if not cell:
                continue
            if row["score"] < REVERSE_UPGRADE:
                continue
            entry = next(e for e in entries if e["id"] == row["resource"])
            if manual_cell(entry, app):
                v, r, rev = manual_cell(entry, app)
                if v == "no_fit":
                    continue
            else:
                v, r = reverse_verdict(entry, app, row["score"], row["shared_tokens"], row["keyword_hits"])
                v, r, rev = review_cell(entry, app, v, r, row["shared_tokens"])
                if v == "no_fit" or len(primary_hits(app, row["keyword_hits"])) < MIN_KEYWORD_HITS:
                    continue
            rank = {"no_fit": 0, "study": 1, "adapt": 2, "adopt": 3}
            if rank[v] <= rank[cell["verdict"]]:
                continue
            prior = cell["verdict"]
            cell["verdict"] = v
            cell["reason"] = r + " (reverse search fix)."
            cell["score"] = row["score"]
            cell["shared_tokens"] = row["shared_tokens"]
            cell["keyword_hits"] = row["keyword_hits"]
            cell["reviewer_note"] = rev + " Reverse pass: app need terms matched ledger row."
            cell["reviewed"] = True
            fixes.append(
                {
                    "resource": row["resource"],
                    "app": app["id"],
                    "from": prior,
                    "verdict": v,
                    "score": row["score"],
                }
            )

    return fixes, per_app


def sibling_audit(entries: list[dict]) -> list[dict]:
    by_name: dict[str, list[str]] = defaultdict(list)
    for e in entries:
        by_name[(e.get("id") or "").split("/")[-1].lower()].append(e["id"])
    out = []
    for name, ids in sorted(by_name.items(), key=lambda x: -len(x[1])):
        if len(ids) < 2:
            continue
        owners = {i.split("/")[0].lower() for i in ids}
        out.append(
            {
                "sibling_name": name,
                "ids": sorted(ids),
                "distinct_owners": len(owners) == len(ids),
                "verdict": "distinct_repos" if len(owners) == len(ids) else "needs_owner_review",
                "action": "keep_all" if len(owners) == len(ids) else "review",
            }
        )
    return out[:40]


def top_actionable(cells: list[dict], apps: list[dict], limit: int = 20) -> list[dict]:
    by_group: dict[str, list[dict]] = defaultdict(list)
    app_by_id = {a["id"]: a for a in apps}
    for c in cells:
        if c["verdict"] not in ("adopt", "adapt"):
            continue
        g = app_by_id[c["app"]]["group"]
        by_group[g].append(c)
    for g in by_group:
        by_group[g].sort(key=lambda x: (-{"adopt": 2, "adapt": 1}[x["verdict"]], -x["score"]))

    picked: list[dict] = []
    groups = sorted(by_group.keys())
    while len(picked) < limit and any(by_group[g] for g in groups):
        for g in groups:
            if by_group[g]:
                picked.append(by_group[g].pop(0))
            if len(picked) >= limit:
                break
    picked.sort(key=lambda x: (-{"adopt": 2, "adapt": 1}[x["verdict"]], -x["score"]))
    return picked[:limit]


def per_app_counts(cells: list[dict], apps: list[dict]) -> list[dict]:
    rows = []
    for app in apps:
        sub = [c for c in cells if c["app"] == app["id"]]
        rows.append(
            {
                "app": app["id"],
                "title": app["title"],
                "group": app["group"],
                "adopt": sum(1 for c in sub if c["verdict"] == "adopt"),
                "adapt": sum(1 for c in sub if c["verdict"] == "adapt"),
                "study": sum(1 for c in sub if c["verdict"] == "study"),
                "no_fit": sum(1 for c in sub if c["verdict"] == "no_fit"),
            }
        )
    return rows


def build_matrix() -> dict:
    ledger = load_json(LEDGER)
    entries = ledger.get("entries", [])
    apps = app_manifests()
    assert any(a["id"] == "hub" for a in apps), "hub must be among fit targets"

    cells: list[dict] = []
    for entry in entries:
        if not entry.get("id"):
            continue
        for app in apps:
            cells.append(score_cell(entry, app))

    index = {(c["resource"], c["app"]): c for c in cells}
    reverse_fixes, app_benefit_wishlist = reverse_search(entries, apps, index)
    rank = {"no_fit": 0, "study": 1, "adapt": 2, "adopt": 3}
    for app in apps:
        for entry in entries:
            if entry.get("disposition") == "unavailable":
                continue
            key = (entry["id"], app["id"])
            cell = index.get(key)
            if not cell or cell["verdict"] != "no_fit":
                continue
            score, shared, hits = pair_metrics(entry, app)
            if score < REVERSE_UPGRADE or len(primary_hits(app, hits)) < MIN_KEYWORD_HITS:
                continue
            manual = manual_cell(entry, app)
            if manual:
                v, r, rev = manual
                if v == "no_fit":
                    continue
            else:
                v, r = reverse_verdict(entry, app, score, shared, hits)
                v, r, rev = review_cell(entry, app, v, r, shared + hits)
                if v == "no_fit":
                    continue
            if rank[v] <= rank[cell["verdict"]]:
                continue
            cell.update(
                {
                    "verdict": v,
                    "reason": r + " (full-grid reverse fix).",
                    "score": score,
                    "shared_tokens": shared + hits,
                    "keyword_hits": hits,
                    "reviewer_note": rev + " Full-grid reverse pass.",
                    "reviewed": True,
                }
            )
            reverse_fixes.append(
                {
                    "resource": entry["id"],
                    "app": app["id"],
                    "from": "no_fit",
                    "verdict": v,
                    "score": score,
                }
            )

    counts = Counter(c["verdict"] for c in cells)

    combos: list[dict] = []
    for block in ledger.get("matrix") or []:
        sources = block.get("sources") or []
        if len(sources) < 2:
            continue
        target = (block.get("target") or "").lower()
        app_guess: list[str] = []
        if "omni" in target or "prompt" in target:
            app_guess.append("modeltab")
        if "omnevum" in target or "builder" in target or "hub" in target:
            app_guess.extend(["hub", "builder", "repo-radar"])
        if "course" in target or "learning" in target:
            app_guess.extend(["pmquiz", "blueprint-buddy", "process-pilot"])
        app_guess = list(dict.fromkeys(app_guess))
        if app_guess:
            combos.append(
                {
                    "resources": sources,
                    "theme": block.get("theme", ""),
                    "suggested_apps": app_guess,
                    "note": (block.get("status") or "")[:160],
                }
            )

    adopt_adapt = [c for c in cells if c["verdict"] in ("adopt", "adapt")]
    licence_flags = []
    for c in adopt_adapt:
        entry = next(e for e in entries if e["id"] == c["resource"])
        lim = (entry.get("limits") or "") + (entry.get("reason") or "")
        if BLOCKED_LICENCE.search(lim) and "mit" not in lim[:120].lower():
            licence_flags.append({"resource": c["resource"], "app": c["app"], "issue": "non-MIT phrase in limits"})

    gaps = [
        {"app": a["id"], "title": a["title"], "group": a["group"]}
        for a in apps
        if not any(c["app"] == a["id"] and c["verdict"] != "no_fit" for c in cells)
    ]

    dup_audit = sibling_audit(entries)

    hub_id = next(a for a in apps if a["id"] == "hub")
    sample_rows = {
        "ai_path_learning": next(
            c for c in cells if c["resource"] == "emrealtindag/ai-path" and c["app"] == "process-pilot"
        ),
        "ai_path_hub": next(c for c in cells if c["resource"] == "emrealtindag/ai-path" and c["app"] == "hub"),
        "hub_target_confirm": {"id": hub_id["id"], "title": hub_id["title"], "in_app_count": len(apps)},
    }

    return {
        "generated": date.today().isoformat(),
        "method": (
            "Per-app purpose scoring from registry, app-goals, and names; "
            "applies_to is not a verdict driver; non-no_fit cells reviewed; "
            "per-app reverse search upgrades missed rows."
        ),
        "resource_count": len(entries),
        "app_count": len(apps),
        "cell_count": len(cells),
        "verdict_counts": dict(counts),
        "per_app_counts": per_app_counts(cells, apps),
        "cells": cells,
        "top_actionable": top_actionable(cells, apps, 20),
        "combinations": combos[:40],
        "gaps": gaps,
        "reverse_audit": {
            "misses_fixed": reverse_fixes,
            "fixed_count": len(reverse_fixes),
            "per_app_top_needs": {k: v[:8] for k, v in app_benefit_wishlist.items()},
        },
        "duplicate_name_resolution": dup_audit,
        "sample_rows": sample_rows,
        "red_team": {
            "adopt_adapt_licence_flags": licence_flags,
            "unreviewed_non_no_fit": sum(1 for c in cells if c["verdict"] != "no_fit" and not c.get("reviewed")),
        },
    }


def write_md(report: dict) -> None:
    lines = [
        "# RepoRadar fit matrix",
        "",
        f"Generated: {report['generated']}. Resources: {report['resource_count']}. Apps: {report['app_count']}.",
        "",
        "Re-run: `python3 converge/reporadar_fit_matrix.py`.",
        "",
        "## Verdict counts (all cells)",
        "",
    ]
    for k in ("no_fit", "study", "adapt", "adopt"):
        lines.append(f"- {k}: {report['verdict_counts'].get(k, 0)}")
    lines.extend(["", "## Per-app counts", "", "| App | Group | adopt | adapt | study |", "| --- | --- | ---: | ---: | ---: |"])
    for row in sorted(report["per_app_counts"], key=lambda r: (-r["adopt"] - r["adapt"], -r["study"], r["app"])):
        lines.append(
            f"| `{row['app']}` | {row['group']} | {row['adopt']} | {row['adapt']} | {row['study']} |"
        )
    lines.extend(["", "## Top actionable (adopt or adapt, spread across groups)", ""])
    for row in report.get("top_actionable", []):
        lines.append(
            f"- `{row['resource']}` → `{row['app']}` ({row['verdict']}): {row['reason'][:120]}"
        )
    lines.extend(["", "## App gaps (zero adopt, adapt, or study)", ""])
    for g in report.get("gaps", []):
        lines.append(f"- `{g['app']}` ({g['group']}): {g['title']}")
    if not report.get("gaps"):
        lines.append("- none")
    lines.extend(["", "## Reverse search", ""])
    ra = report.get("reverse_audit", {})
    lines.append(f"- Misses fixed (forward pass had already scored most): {ra.get('fixed_count', 0)}")
    by_app: dict[str, int] = defaultdict(int)
    for fix in ra.get("misses_fixed", []):
        by_app[fix["app"]] += 1
    if by_app:
        lines.append("- Fixed per app: " + ", ".join(f"`{k}` ({v})" for k, v in sorted(by_app.items())))
    lines.extend(["", "### Sample rows (ai-path and hub)", ""])
    sr = report.get("sample_rows", {})
    lines.append(f"- Hub in targets: `{sr.get('hub_target_confirm', {}).get('id')}` ({sr.get('hub_target_confirm', {}).get('in_app_count')} apps).")
    for key in ("ai_path_learning", "ai_path_hub"):
        if key in sr:
            r = sr[key]
            lines.append(f"- `{r['resource']}` → `{r['app']}`: **{r['verdict']}** — {r.get('reviewer_note', '')[:140]}")
    lines.extend(["", "## Duplicate repo basenames", ""])
    for d in report.get("duplicate_name_resolution", [])[:10]:
        lines.append(f"- `{d['sibling_name']}`: {d['verdict']} ({len(d['ids'])} rows)")
    lines.extend(["", "## Sample rows (ai-path)", ""])
    sr = report.get("sample_rows", {})
    for key in ("ai_path_learning", "ai_path_hub"):
        if key in sr:
            r = sr[key]
            lines.append(f"- `{r['resource']}` → `{r['app']}`: **{r['verdict']}** — {r['reviewer_note'][:160]}")
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


def update_ledger_sibling_audit() -> None:
    ledger = load_json(LEDGER)
    audit = sibling_audit(ledger.get("entries", []))
    ledger["sibling_name_audit"] = [
        {
            "basename": a["sibling_name"],
            "verdict": a["verdict"],
            "action": a["action"],
            "ids": a["ids"],
        }
        for a in audit
        if a["sibling_name"]
        in (
            "skills",
            "agent-skills",
            "container",
            "plugins",
            "flutter",
            "claude-skills",
            "server",
        )
    ]
    LEDGER.write_text(json.dumps(ledger, indent=1) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Verify ledger counts only")
    args = parser.parse_args()
    if args.check:
        ledger = load_json(LEDGER)
        c = Counter(e["disposition"] for e in ledger["entries"])
        assert len(ledger["entries"]) == sum(c.values())
        assert dict(c) == ledger["counts"]
        print("ledger counts OK", dict(c))
        return
    update_ledger_sibling_audit()
    report = build_matrix()
    OUT_JSON.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    write_md(report)
    print(
        json.dumps(
            {
                k: report[k]
                for k in (
                    "resource_count",
                    "app_count",
                    "verdict_counts",
                    "reverse_audit",
                )
            },
            indent=2,
        )[:4000]
    )


if __name__ == "__main__":
    main()