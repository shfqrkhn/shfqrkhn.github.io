#!/usr/bin/env python3
"""Mechanical resource-by-app fit matrix for RepoRadar ledger rows. Stdlib only."""
from __future__ import annotations

import argparse
import json
import random
import re
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / "converge" / "reporadar-ledger.json"
REGISTRY = ROOT / "builder" / "registry.json"
GOALS = ROOT / "converge" / "app-goals.json"
OUT_JSON = ROOT / "converge" / "reporadar-fit-matrix.json"
OUT_MD = ROOT / "docs" / "reporadar-fit-matrix.md"

TOPIC_HINTS: dict[str, tuple[str, ...]] = {
    "learning": ("course", "exam", "quiz", "study", "tutorial", "education", "pmp", "certification"),
    "health": ("journal", "workout", "mood", "fitness", "wellness", "exercise", "meditation"),
    "games": ("game", "puzzle", "board", "quiz", "score", "player"),
    "ai": ("agent", "llm", "prompt", "chart", "csv", "model", "token"),
    "home": ("garden", "plant", "radio", "audio", "pc", "workstation", "device"),
    "money": ("budget", "accounting", "finance", "ledger", "expense"),
    "work": ("meeting", "operations", "process", "brief", "decision"),
    "food": ("recipe", "cook", "meal", "egg"),
}

APPLIES_TO_APP: dict[str, tuple[str, ...]] = {
    "noodle-nudge": ("noodle-nudge",),
    "blueprint-buddy": ("blueprint-buddy",),
    "games": ("fifa-wc-sim", "codex-ludus", "hades-eris-protocol", "blueprint-buddy"),
    "omni": ("modeltab", "repo-radar", "ts-dash"),
    "quality": ("repo-radar", "ts-dash", "modeltab"),
    "none": (),
}

BLOCKED_LICENCE = re.compile(
    r"\b(?:gpl|agpl|lgpl|cc-by-sa|proprietary|all rights reserved)\b", re.I
)
ONLINE_BLOCK = re.compile(
    r"\b(?:api key|cloud|login|server app|third-party tunnel|remote registration)\b", re.I
)
TOKEN = re.compile(r"[a-z0-9][a-z0-9_-]{2,}")


def load_json(path: Path) -> dict:
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def app_manifests() -> list[dict]:
    reg = load_json(REGISTRY)
    goals = {g["id"]: g for g in load_json(GOALS).get("apps", [])}
    apps: list[dict] = []
    for page in reg.get("pages", []):
        g = goals.get(page["id"], {})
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
            }
        )
    apps.append(
        {
            "id": "hub",
            "title": "Omnevum hub",
            "topic": "hub",
            "kind": "hub",
            "archived": False,
            "keywords": "pwa offline install catalogue navigation design system",
            "blurb": "Local-first app launcher and site shell.",
            "tagline": "Offline app hub",
            "goal": "One place to open every app with no account and no tracking.",
        }
    )
    apps.append(
        {
            "id": "builder",
            "title": "Builder and gates",
            "topic": "hub",
            "kind": "builder",
            "archived": False,
            "keywords": "build csp privacy selftest python gate validate",
            "blurb": "Validates sources and emits the static site.",
            "tagline": "Build pipeline",
            "goal": "Ship pages that pass privacy, CSP, size and accessibility gates.",
        }
    )
    return apps


def tokens(text: str) -> set[str]:
    return set(TOKEN.findall((text or "").lower()))


def resource_blob(entry: dict) -> str:
    parts = [
        entry.get("reason", ""),
        entry.get("limits", ""),
        entry.get("category", ""),
        entry.get("id", ""),
        " ".join(entry.get("applies_to") or []),
    ]
    return " ".join(parts)


def app_blob(app: dict) -> str:
    parts = [
        app["id"],
        app.get("title", ""),
        app.get("topic", ""),
        app.get("kind", ""),
        app.get("keywords", ""),
        app.get("blurb", ""),
        app.get("tagline", ""),
        app.get("goal", ""),
    ]
    topic = app.get("topic", "")
    if topic in TOPIC_HINTS:
        parts.extend(TOPIC_HINTS[topic])
    return " ".join(parts)


def applies_hit(entry: dict, app_id: str) -> bool:
    for tag in entry.get("applies_to") or []:
        if tag == "omnevum":
            continue
        if tag == app_id or app_id in APPLIES_TO_APP.get(tag, (tag,)):
            return True
        if tag.replace("_", "-") == app_id:
            return True
    rid = (entry.get("id") or "").lower()
    if app_id.replace("-", "") in rid.replace("/", " "):
        return True
    return False


def mechanical_verdict(entry: dict, app: dict) -> tuple[str, str, int]:
    disp = entry.get("disposition", "reject")
    blob_r = resource_blob(entry)
    blob_a = app_blob(app)
    overlap = tokens(blob_r) & tokens(blob_a)
    score = len(overlap)
    if "omnevum" in (entry.get("applies_to") or []) and disp in ("study", "adapt", "reference"):
        score += 2
    if applies_hit(entry, app["id"]):
        score += 5

    if disp == "unavailable" or disp == "reject":
        if score < 4:
            return "no_fit", "Ledger reject or unavailable; no topic overlap.", score
        return "study", "Reject at ledger level but topic overlap; study cautiously.", score

    if applies_hit(entry, app["id"]):
        if disp == "adopt":
            return "adopt", "Ledger adopt and applies_to match.", score
        if disp == "adapt":
            return "adapt", "Ledger adapt and applies_to match.", score
        if disp == "reference":
            return "study", "Ledger reference row; syllabus or link only.", score
        return "study", "Ledger study with applies_to match.", score

    if score >= 6 and disp in ("adapt", "adopt"):
        return "adapt" if disp == "adapt" else "adopt", "Strong keyword overlap with app goal.", score
    if score >= 4 and disp in ("study", "reference", "adapt"):
        return "study", "Topic overlap; ledger suggests study.", score
    if score >= 3 and app["topic"] in ("learning", "ai") and "course" in blob_r:
        return "study", "Course-related resource and learning app.", score

    return "no_fit", "No applies_to match and weak keyword overlap.", score


def review_cell(entry: dict, app: dict, verdict: str, reason: str) -> tuple[str, str]:
    lim = (entry.get("limits") or "") + " " + (entry.get("reason") or "")
    if verdict in ("adopt", "adapt"):
        if BLOCKED_LICENCE.search(lim) and "mit" not in lim.lower()[:80]:
            verdict = "study"
            reason = "Downgraded: licence in limits is not MIT-compatible for runtime adopt."
        if ONLINE_BLOCK.search(lim):
            verdict = "study"
            reason = "Downgraded: limits cite online or key requirements."
        if entry.get("disposition") == "reject":
            verdict = "study"
            reason = "Downgraded: ledger disposition is reject."
        if app.get("archived") and verdict == "adopt":
            verdict = "study"
            reason = "Downgraded: target app is archived."
    if verdict == "adopt" and entry.get("disposition") not in ("adopt", "adapt"):
        verdict = "study"
        reason = "Downgraded: ledger is not adopt or adapt."
    return verdict, reason


def sibling_groups(entries: list[dict]) -> list[dict]:
    by_name: dict[str, list[str]] = defaultdict(list)
    for e in entries:
        name = (e.get("id") or "").split("/")[-1].lower()
        by_name[name].append(e["id"])
    dups = [{"sibling_name": k, "ids": v} for k, v in by_name.items() if len(v) > 1]
    return sorted(dups, key=lambda x: -len(x["ids"]))[:40]


def build_matrix() -> dict:
    ledger = load_json(LEDGER)
    entries = ledger.get("entries", [])
    apps = app_manifests()
    cells: list[dict] = []
    for entry in entries:
        rid = entry.get("id")
        if not rid:
            continue
        for app in apps:
            verdict, reason, score = mechanical_verdict(entry, app)
            if verdict != "no_fit":
                verdict, reason = review_cell(entry, app, verdict, reason)
            cells.append(
                {
                    "resource": rid,
                    "app": app["id"],
                    "verdict": verdict,
                    "reason": reason,
                    "score": score,
                    "reviewed": verdict != "no_fit",
                }
            )

    counts = Counter(c["verdict"] for c in cells)
    by_app: dict[str, list[dict]] = defaultdict(list)
    for c in cells:
        if c["verdict"] != "no_fit":
            by_app[c["app"]].append(c)

    multi_app = []
    for entry in entries:
        rid = entry.get("id")
        hits = [c for c in cells if c["resource"] == rid and c["verdict"] in ("adopt", "adapt", "study")]
        if len(hits) >= 4:
            multi_app.append(
                {
                    "resource": rid,
                    "apps": sorted({h["app"] for h in hits})[:12],
                    "best_verdict": max(hits, key=lambda x: {"adopt": 3, "adapt": 2, "study": 1}[x["verdict"]])[
                        "verdict"
                    ],
                }
            )

    combos: list[dict] = []
    themes = ledger.get("matrix") or []
    for block in themes:
        sources = block.get("sources") or []
        if len(sources) < 2:
            continue
        target = block.get("target", "")
        app_guess = []
        tl = target.lower()
        if "omni" in tl:
            app_guess.append("modeltab")
        if "omnevum" in tl or "builder" in tl:
            app_guess.extend(["hub", "builder", "repo-radar"])
        if "course" in tl or "app" in tl:
            app_guess.extend(["pmquiz", "blueprint-buddy"])
        app_guess = list(dict.fromkeys(app_guess))
        if not app_guess:
            continue
        combos.append(
            {
                "resources": sources,
                "theme": block.get("theme", ""),
                "suggested_apps": app_guess,
                "note": block.get("status", "")[:120],
            }
        )

    pair_hits: dict[tuple[str, str], set[str]] = defaultdict(set)
    for app_id, rows in by_app.items():
        ids = [r["resource"] for r in rows if r["verdict"] in ("adapt", "adopt")]
        for i, a in enumerate(ids):
            for b in ids[i + 1 :]:
                if a > b:
                    a, b = b, a
                pair_hits[(a, b)].add(app_id)
    resource_pairs = [
        {"resources": [a, b], "apps": sorted(appset)}
        for (a, b), appset in pair_hits.items()
        if len(appset) >= 1
    ]
    resource_pairs.sort(key=lambda x: -len(x["apps"]))
    combos.extend(resource_pairs[:25])

    no_fit_cells = [c for c in cells if c["verdict"] == "no_fit"]
    sample = random.Random(20261202).sample(no_fit_cells, min(30, len(no_fit_cells)))
    audit_misses = []
    for c in sample:
        entry = next(e for e in entries if e["id"] == c["resource"])
        app = next(a for a in apps if a["id"] == c["app"])
        v2, _, sc2 = mechanical_verdict(entry, app)
        if sc2 >= 5:
            audit_misses.append({"resource": c["resource"], "app": c["app"], "score": sc2, "would_be": v2})

    adopt_adapt = [c for c in cells if c["verdict"] in ("adopt", "adapt")]
    licence_flags = []
    for c in adopt_adapt:
        entry = next(e for e in entries if e["id"] == c["resource"])
        lim = (entry.get("limits") or "") + (entry.get("reason") or "")
        if BLOCKED_LICENCE.search(lim) and "mit" not in lim[:60].lower():
            licence_flags.append({"resource": c["resource"], "app": c["app"], "issue": "non-MIT phrase in limits"})

    gaps = [
        {"app": a["id"], "title": a["title"]}
        for a in apps
        if not any(c["app"] == a["id"] and c["verdict"] != "no_fit" for c in cells)
    ]

    actionable = sorted(
        [c for c in cells if c["verdict"] in ("adopt", "adapt")],
        key=lambda x: (-{"adopt": 2, "adapt": 1}[x["verdict"]], -x["score"]),
    )[:15]

    return {
        "generated": date.today().isoformat(),
        "method": "Mechanical keyword and applies_to pass, then rule review on non-no_fit cells.",
        "resource_count": len(entries),
        "app_count": len(apps),
        "cell_count": len(cells),
        "verdict_counts": dict(counts),
        "cells": cells,
        "top_actionable": actionable,
        "combinations": combos[:40],
        "multi_app_resources": multi_app[:30],
        "gaps": gaps,
        "red_team": {
            "no_fit_sample_size": len(sample),
            "no_fit_possible_misses": audit_misses,
            "adopt_adapt_licence_flags": licence_flags,
            "sibling_duplicate_names": sibling_groups(entries),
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
        "## Verdict counts",
        "",
    ]
    for k in ("no_fit", "study", "adapt", "adopt"):
        lines.append(f"- {k}: {report['verdict_counts'].get(k, 0)}")
    lines.extend(["", "## Top actionable (adopt or adapt)", ""])
    for row in report.get("top_actionable", [])[:15]:
        lines.append(f"- `{row['resource']}` → `{row['app']}` ({row['verdict']}): {row['reason']}")
    lines.extend(["", "## App gaps (no non-no_fit cells)", ""])
    for g in report.get("gaps", [])[:20]:
        lines.append(f"- `{g['app']}`: {g['title']}")
    if len(report.get("gaps", [])) > 20:
        lines.append(f"- … and {len(report['gaps']) - 20} more")
    lines.extend(["", "## Red-team summary", ""])
    rt = report.get("red_team", {})
    lines.append(f"- No-fit sample audit possible misses: {len(rt.get('no_fit_possible_misses', []))}")
    lines.append(f"- Adopt or adapt licence flags: {len(rt.get('adopt_adapt_licence_flags', []))}")
    lines.append(f"- Sibling name groups: {len(rt.get('sibling_duplicate_names', []))}")
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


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
    report = build_matrix()
    OUT_JSON.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    write_md(report)
    print(json.dumps({k: report[k] for k in ("resource_count", "app_count", "verdict_counts")}))


if __name__ == "__main__":
    main()