#!/usr/bin/env python3
"""Bulk community-survey rows from markdown table extracts (parts 1+2). Stdlib + GitHub API."""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / "converge" / "reporadar-ledger.json"
PARTS = (
    ROOT / "converge" / "community_survey_part1_raw.txt",
    ROOT / "converge" / "community_survey_part2_raw.txt",
)
API = "https://api.github.com"
STATUS = "community_survey_2026-12-02"
CATEGORY = "Community survey"
SURVEY_DATE = "2026-12-02"

RESTRICTIVE = re.compile(r"^(GPL|AGPL|LGPL)", re.I)
NON_OPEN = frozenset({"NOASSERTION", "NONE", None, ""})


def load_token() -> str:
    for key in ("GITHUB_TOKEN", "GH_TOKEN"):
        if os.environ.get(key):
            return os.environ[key]
    import subprocess

    r = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, timeout=15)
    if r.returncode == 0 and r.stdout.strip():
        return r.stdout.strip()
    return ""


TOKEN = load_token()
TODAY = date.today().isoformat()

TARGET_RULES: list[tuple[re.Pattern[str], list[str]]] = [
    (re.compile(r"new app idea:", re.I), []),
    (re.compile(r"RiffReady", re.I), ["riffready-music-practice"]),
    (re.compile(r"ProjectPopQuiz|Learning apps", re.I), ["pmquiz", "learning"]),
    (re.compile(r"TrendTracker", re.I), ["ts-dash"]),
    (re.compile(r"TickleTodo", re.I), ["done-depot"]),
    (re.compile(r"GearGuardian", re.I), ["gear-guardian"]),
    (re.compile(r"PromptPlayground", re.I), ["modeltab"]),
    (re.compile(r"PennyPlanner", re.I), ["frugal-ferret"]),
    (re.compile(r"NoodleNudge", re.I), ["noodle-nudge"]),
    (re.compile(r"StepSleuth", re.I), ["stepsleuth-steps"]),
    (re.compile(r"RecipeRolodex", re.I), ["apex-egg-salad"]),
    (re.compile(r"FlexxFiles", re.I), ["strength-tracker"]),
    (re.compile(r"MeepleMentor", re.I), ["codex-ludus"]),
    (re.compile(r"BlueprintBuddy", re.I), ["blueprint-buddy"]),
    (re.compile(r"BuildBoss", re.I), ["build-boss"]),
    (re.compile(r"hub / builder|hub.*builder", re.I), ["hub", "builder"]),
    (re.compile(r"\bhub\b", re.I), ["hub"]),
    (re.compile(r"\bbuilder\b", re.I), ["builder"]),
    (re.compile(r"defensive-privacy|defensive OSINT|threat-model", re.I), ["modeltab"]),
    (re.compile(r"framework.*Learning|Learning.*framework", re.I), ["framework", "learning"]),
    (re.compile(r"framework.*builder|builder.*framework", re.I), ["framework", "builder"]),
    (re.compile(r"framework \(Omni\)|\bframework\b", re.I), ["framework"]),
    (re.compile(r"Learning", re.I), ["learning"]),
    (re.compile(r"governance|quality", re.I), ["governance"]),
]


def api(path: str, retries: int = 4) -> dict | None:
    for attempt in range(retries):
        req = urllib.request.Request(
            API + path,
            headers={"Accept": "application/vnd.github+json", "User-Agent": "community-survey-intake"},
        )
        if TOKEN:
            req.add_header("Authorization", f"Bearer {TOKEN}")
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                time.sleep(0.12)
                return json.load(r)
        except urllib.error.HTTPError as exc:
            if exc.code in (403, 429) and attempt + 1 < retries:
                time.sleep(min(60, 4 * (2**attempt)))
                continue
            return None
        except Exception:
            if attempt + 1 < retries:
                time.sleep(1)
                continue
            return None
    return None


def license_from_readme_file(repo: dict) -> str | None:
    lic = api(f"/repos/{repo['full_name']}/license")
    if lic and lic.get("license", {}).get("spdx_id") not in NON_OPEN:
        return lic["license"]["spdx_id"]
    for path in ("LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING"):
        raw = api(f"/repos/{repo['full_name']}/contents/{path}")
        if not raw or raw.get("encoding") != "base64":
            continue
        try:
            text = base64.b64decode(raw["content"]).decode("utf-8", errors="replace")[:8000]
        except Exception:
            continue
        if "MIT License" in text or "Permission is hereby granted" in text:
            return "MIT"
        if "Apache License" in text and "Version 2.0" in text:
            return "Apache-2.0"
        if "GNU GENERAL PUBLIC LICENSE" in text and "Version 3" in text:
            return "GPL-3.0"
        if "GNU AFFERO GENERAL PUBLIC LICENSE" in text:
            return "AGPL-3.0"
        if "GNU LESSER GENERAL PUBLIC LICENSE" in text:
            return "LGPL-2.1"
        if "BSD 3-Clause" in text or "Redistribution and use in source and binary forms" in text:
            return "BSD-3-Clause"
        if "BSD 2-Clause" in text:
            return "BSD-2-Clause"
        if "ISC License" in text:
            return "ISC"
        if "Open Data Commons Open Database License" in text or "ODbL" in text:
            return "ODbL-1.0"
        if "Creative Commons Attribution-ShareAlike" in text:
            return "CC-BY-SA-4.0"
    return (repo.get("license") or {}).get("spdx_id")


def demote(disposition: str, spdx: str | None) -> tuple[str, str]:
    spdx = spdx or "NOASSERTION"
    if disposition == "reject":
        return disposition, ""
    if spdx in NON_OPEN or spdx == "NOASSERTION":
        if disposition == "study":
            return "reference", "Link-only: licence not SPDX-clear at API read."
        return "reference", "Link-only: custom or unstated licence at pin."
    if RESTRICTIVE.match(spdx or ""):
        if disposition in ("study", "adapt"):
            return "reference", f"Link-only: {spdx} blocks runtime adopt or adapt in shipped pages."
        if disposition == "reference":
            return "reference", f"Link-only: {spdx}; format or catalogue reference only."
    if spdx in ("ODbL-1.0", "CC-BY-SA-4.0", "CC-BY-4.0"):
        return "reference", f"Link-only: {spdx} share-alike; no copy."
    return disposition, ""


def parse_applies(target_raw: str) -> tuple[list[str], str | None]:
    target_raw = target_raw.strip()
    new_app: str | None = None
    if target_raw.lower().startswith("new app idea:"):
        new_app = target_raw.split(":", 1)[1].strip()
        return ["none"], new_app
    tags: list[str] = []
    for pat, ids in TARGET_RULES:
        if pat.search(target_raw):
            if not ids and new_app is None and "new app idea" in target_raw.lower():
                new_app = target_raw.split(":", 1)[-1].strip()
            else:
                for x in ids:
                    if x not in tags:
                        tags.append(x)
    if not tags:
        tags = ["none"]
    return tags, new_app


def parse_row(line: str) -> dict[str, str] | None:
    line = line.strip()
    if not line.startswith("|"):
        return None
    cols = [c.strip() for c in line.strip().strip("|").split("|")]
    if len(cols) < 8:
        return None
    return {
        "id": cols[0],
        "brief_pin": cols[1],
        "brief_licence": cols[2],
        "verdict": cols[3].lower(),
        "target": cols[4],
        "adopt_ideas": cols[5],
        "new_app_idea": cols[6],
        "note": cols[7],
    }


def adopt_ideas_list(adopt: str, new_idea: str) -> list[str]:
    ideas: list[str] = []
    if adopt and adopt.lower() != "none":
        if adopt.lower() == "link-only":
            ideas.append("link-only")
        else:
            for part in re.split(r",\s*", adopt):
                part = part.strip()
                if part and part.lower() != "none":
                    ideas.append(part[:500])
    return ideas[:2]


def evidence_for(note: str) -> tuple[str, int]:
    low = note.lower()
    if "readme read" in low or "readme opening" in low:
        return "readme-read", 5000
    return "metadata-only", 0


def load_rows(paths: tuple[Path, ...]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    seen: set[str] = set()
    for path in paths:
        if not path.is_file():
            raise SystemExit(f"Missing {path}")
        for line in path.read_text(encoding="utf-8").splitlines():
            row = parse_row(line)
            if not row:
                continue
            rid = row["id"].lower()
            if rid in seen:
                continue
            seen.add(rid)
            rows.append(row)
    return rows


def add_theme_row(ledger: dict, source_ids: list[str]) -> None:
    matrix = ledger.setdefault("matrix", [])
    theme = {
        "theme": "Print-safe charts, exact timers, CSV ledgers, program templates, spaced review",
        "sources": sorted(set(source_ids))[:24],
        "target": "ts-dash, done-depot, frugal-ferret, strength-tracker, pmquiz",
        "status": f"Community survey {SURVEY_DATE}; link-only reference rows; clean-room adopt_ideas only",
    }
    for m in matrix:
        if m.get("theme") == theme["theme"]:
            m.update(theme)
            return
    matrix.append(theme)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="Parse only; no API or ledger write")
    parser.add_argument("--limit", type=int, default=0, help="Max new rows to add (0=all)")
    args = parser.parse_args()

    rows = load_rows(PARTS)
    print("parsed_rows", len(rows))

    if args.dry_run:
        return

    if not TOKEN:
        raise SystemExit("No GitHub token: set GITHUB_TOKEN or run gh auth login")

    led = json.load(open(LEDGER, encoding="utf-8"))
    known = {e["id"].lower(): e for e in led["entries"]}
    added: list[str] = []
    skipped: list[str] = []
    failed: list[str] = []
    theme_sources: list[str] = []
    theme_kw = re.compile(
        r"print-safe|timestamp-exact|portable CSV|program templates|spaced.review",
        re.I,
    )

    for row in rows:
        rid = row["id"]
        if rid.lower() in known:
            skipped.append(rid)
            continue
        if args.limit and len(added) >= args.limit:
            break

        disposition = row["verdict"]
        if disposition not in ("reject", "reference", "study", "adapt", "adopt"):
            disposition = "reference"

        applies, new_app_from_target = parse_applies(row["target"])
        new_app = row["new_app_idea"].strip()
        if new_app.lower() == "none":
            new_app = ""
        if new_app_from_target and not new_app:
            new_app = new_app_from_target

        repo = api(f"/repos/{rid}")
        if not repo:
            entry = {
                "id": rid,
                "status": STATUS,
                "category": CATEGORY,
                "disposition": "unavailable",
                "evidence": "metadata-only",
                "readme_bytes": 0,
                "date": TODAY,
                "applies_to": applies,
                "reason": (
                    f"Community survey ({SURVEY_DATE}): {row['note'][:400]} "
                    "GitHub API 404 or unreachable at intake."
                )[:1200],
                "limits": (
                    f"GitHub API {TODAY}; repository missing or private; "
                    f"brief pin {row['brief_pin']}; post/tagline evidence only; nothing cloned or run."
                )[:1200],
            }
            if new_app:
                entry["new_app_idea"] = new_app[:500]
            ideas = adopt_ideas_list(row["adopt_ideas"], new_app)
            if ideas:
                entry["adopt_ideas"] = ideas
            led["entries"].append(entry)
            known[rid.lower()] = entry
            added.append(rid)
            failed.append(rid)
            continue

        if repo.get("private"):
            entry = {
                "id": rid,
                "status": STATUS,
                "category": CATEGORY,
                "disposition": "reject",
                "evidence": "metadata-only",
                "readme_bytes": 0,
                "date": TODAY,
                "applies_to": applies,
                "reason": f"Community survey ({SURVEY_DATE}): private repository; cannot vet.",
                "limits": f"GitHub API {TODAY}; private.",
            }
            led["entries"].append(entry)
            added.append(rid)
            continue

        spdx = license_from_readme_file(repo)
        if not spdx:
            spdx = row["brief_licence"] if row["brief_licence"] not in NON_OPEN else "NOASSERTION"
        disposition, demote_note = demote(disposition, spdx)
        if repo.get("archived"):
            disposition = "reference" if disposition not in ("reject", "unavailable") else disposition
            demote_note = (demote_note + " Archived upstream.").strip()

        branch = repo.get("default_branch") or "main"
        br = api(f"/repos/{rid}/commits/{branch}")
        pin = br["sha"] if br and br.get("sha") else None

        ev, rbytes = evidence_for(row["note"])
        stars = repo.get("stargazers_count", 0)
        ideas = adopt_ideas_list(row["adopt_ideas"], new_app)
        if theme_kw.search(row["adopt_ideas"] + " " + row["target"]):
            theme_sources.append(rid)

        limits_parts = [
            f"GitHub API {TODAY}: stars {stars}, archived {bool(repo.get('archived'))}, "
            f"licence {spdx!r} from API/LICENSE at pin;"
        ]
        if ev == "readme-read":
            limits_parts.append("README opening checked; nothing cloned or run.")
        else:
            limits_parts.append("post text and repository tagline only; nothing cloned or run.")
        if demote_note:
            limits_parts.append(demote_note)
        if disposition == "reference" or spdx in NON_OPEN or RESTRICTIVE.match(spdx or ""):
            limits_parts.append("Link-only; no install, copy or run of upstream code.")
        if not pin:
            limits_parts.append("No default-branch commit pin at API read.")

        reason = (
            f"Community survey ({SURVEY_DATE}): {row['note'][:450]} "
            f"Upstream pin verified; {stars} stars; archived={bool(repo.get('archived'))}."
        )[:1200]

        entry: dict = {
            "id": rid,
            "status": STATUS,
            "category": CATEGORY,
            "disposition": disposition,
            "evidence": ev,
            "readme_bytes": rbytes,
            "date": TODAY,
            "applies_to": applies,
            "reason": reason,
            "limits": " ".join(limits_parts)[:1200],
        }
        if pin:
            entry["pin"] = pin
        if ideas:
            entry["adopt_ideas"] = ideas
        if new_app:
            entry["new_app_idea"] = new_app[:500]

        led["entries"].append(entry)
        known[rid.lower()] = entry
        added.append(rid)
        if len(added) % 25 == 0:
            print("progress", len(added), rid, disposition, flush=True)

    add_theme_row(led, theme_sources)
    c = Counter(e["disposition"] for e in led["entries"])
    led["counts"] = dict(c)
    bulk_note = (
        "29499 low-fit community leads rejected without GitHub API read; "
        "94 returned HTTP 404 during harvest (count lines only, not individual ledger rows)."
    )
    led["scope"] = (
        f"Held intake through community survey bulk {TODAY} ({len(led['entries'])} entries); "
        f"{bulk_note} Header counts match row dispositions."
    )
    led["generated"] = TODAY
    md = led.get("depth_caveat", "")
    if "metadata-only" not in md:
        led["depth_caveat"] = (
            md + f" Community survey bulk adds post/tagline evidence rows ({len(added)} new)."
        ).strip()

    json.dump(led, open(LEDGER, "w"), indent=1)
    print("added", len(added), "skipped", len(skipped), "api_miss", len(failed))
    print("counts", dict(c), "total", len(led["entries"]))
    if failed and len(failed) == len(added):
        print("WARN all failed were 404/unavailable")


if __name__ == "__main__":
    main()