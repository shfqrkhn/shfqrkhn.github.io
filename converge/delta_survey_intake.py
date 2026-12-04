#!/usr/bin/env python3
"""Lean delta survey: refresh actionable ledger rows and add Pareto new leads. Held intake only."""
from __future__ import annotations

import base64
import json
import re
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / "converge" / "reporadar-ledger.json"
LOG_MD = ROOT / "converge" / "delta-survey-2026-12-03.md"
QUERIES = ROOT / "converge" / "radar-queries.json"
API = "https://api.github.com"
TODAY = date.today().isoformat()
STATUS = "delta_survey_2026-12-03"
CATEGORY = "Delta survey"
RESTRICTIVE = re.compile(r"^(GPL|AGPL|LGPL)", re.I)
PERMISSIVE = frozenset(
    {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "MPL-2.0", "CC0-1.0", "Unlicense"}
)
MAX_NEW = 18
MAX_GROUP_SEARCH = 10
STALE_DAYS = 548

GROUP_SEARCH = [
    ("Health and Habits", "pwa meditation journal offline language:JavaScript", "health-habits apps"),
    ("Health and Habits", "topic:fitness topic:workout language:JavaScript stars:>600", "FlexxFiles, StepSleuth"),
    ("Home and Gear", "topic:home-automation offline language:JavaScript stars:>500", "Home and Gear apps"),
    ("Home and Gear", "topic:embedded stars:>800 pushed:>2025-06-01", "blipbridge-device-companion"),
    ("Learning", "topic:spaced-repetition language:JavaScript stars:>400", "study readers, pmquiz"),
    ("Learning", "topic:flashcards offline stars:>300", "Learning apps"),
    ("AI and Tools", "topic:local-llm stars:>1500 pushed:>2025-09-01", "modeltab"),
    ("AI and Tools", "topic:content-security-policy stars:>200", "hub CSP gates"),
    ("Hub and framework", "static site generator python stars:>2000 pushed:>2025-01-01", "builder, hub"),
    ("Hub and framework", "topic:pwa topic:offline-first stars:>800", "hub service worker"),
]


def token() -> str:
    r = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, timeout=15)
    if r.returncode == 0 and r.stdout.strip():
        return r.stdout.strip()
    return ""


TOKEN = token()
calls = {"ok": 0, "fail": 0}


def api(path: str) -> dict | list | None:
    for attempt in range(3):
        req = urllib.request.Request(
            API + path,
            headers={"Accept": "application/vnd.github+json", "User-Agent": "delta-survey-intake"},
        )
        if TOKEN:
            req.add_header("Authorization", f"Bearer {TOKEN}")
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                time.sleep(0.11)
                calls["ok"] += 1
                return json.load(r)
        except urllib.error.HTTPError as exc:
            calls["fail"] += 1
            if exc.code in (403, 429) and attempt < 2:
                time.sleep(8 * (attempt + 1))
                continue
            return None
        except Exception:
            calls["fail"] += 1
            if attempt < 2:
                time.sleep(1)
                continue
            return None
    return None


def spdx_for(rid: str, repo: dict) -> str:
    lic = api(f"/repos/{rid}/license")
    if lic and lic.get("license", {}).get("spdx_id") not in (None, "NOASSERTION"):
        return lic["license"]["spdx_id"]
    spdx = (repo.get("license") or {}).get("spdx_id") or "NOASSERTION"
    return spdx


def head_pin(rid: str) -> tuple[str | None, str]:
    rel = api(f"/repos/{rid}/releases/latest")
    if rel and rel.get("tag_name"):
        tag = rel["tag_name"]
        br = api(f"/repos/{rid}/commits/{tag}")
        if br and br.get("sha"):
            return br["sha"], f"release {tag}"
    repo = api(f"/repos/{rid}")
    if not repo:
        return None, "missing"
    br = api(f"/repos/{rid}/commits/{repo.get('default_branch') or 'main'}")
    if br and br.get("sha"):
        return br["sha"], "default branch"
    return None, "no pin"


def days_since(iso: str | None) -> int:
    if not iso:
        return 99999
    try:
        t = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        return (datetime.now(timezone.utc) - t).days
    except Exception:
        return 99999


def extract_spdx_from_limits(lim: str) -> str | None:
    m = re.search(r"licence '([^']+)'", lim)
    return m.group(1) if m else None


def demote_if_needed(disp: str, spdx: str) -> str:
    if disp in ("adopt", "adapt") and (RESTRICTIVE.match(spdx or "") or spdx in ("NOASSERTION", "NONE", "-")):
        return "study"
    return disp


def vet_new(repo: dict) -> bool:
    if repo.get("archived"):
        return False
    if (repo.get("stargazers_count") or 0) < 800:
        return False
    if days_since(repo.get("pushed_at")) > 200:
        return False
    spdx = (repo.get("license") or {}).get("spdx_id") or "NOASSERTION"
    if spdx in ("NOASSERTION", "NONE") or RESTRICTIVE.match(spdx):
        return False
    return spdx in PERMISSIVE or spdx == "MPL-2.0"


def idea_line(repo: dict, group: str) -> str:
    desc = (repo.get("description") or "")[:200]
    return f"{group} signal: {desc or 'no description'}; clean-room study only unless adopt row."


def main() -> None:
    if not TOKEN:
        raise SystemExit("gh auth required")
    led = json.load(open(LEDGER, encoding="utf-8"))
    entries = led["entries"]
    known = {e["id"].lower(): e for e in entries}
    changes: list[str] = []
    refreshed = 0
    demotions: list[str] = []

    for e in entries:
        if e.get("disposition") not in ("adopt", "adapt", "study"):
            continue
        rid = e.get("id", "")
        if "/" not in rid:
            continue
        repo = api(f"/repos/{rid}")
        if not repo:
            if e.get("disposition") != "unavailable":
                old = e.get("disposition")
                e["disposition"] = "unavailable"
                e["limits"] = (e.get("limits", "") + f" Delta {TODAY}: GitHub 404 at re-check.").strip()[:1200]
                changes.append(f"{rid}: {old} -> unavailable (404)")
            continue
        spdx = spdx_for(rid, repo)
        old_spdx = extract_spdx_from_limits(e.get("limits", "")) or "unknown"
        pin, pin_src = head_pin(rid)
        archived = bool(repo.get("archived"))
        stale = days_since(repo.get("pushed_at")) > STALE_DAYS
        new_disp = e["disposition"]
        if archived and new_disp in ("adopt", "adapt"):
            new_disp = "reference"
            changes.append(f"{rid}: archived; adopt/adapt -> reference")
        elif archived:
            changes.append(f"{rid}: archived upstream")
        new_disp = demote_if_needed(new_disp, spdx)
        if new_disp != e["disposition"]:
            demotions.append(f"{rid}: {e['disposition']} -> {new_disp} (licence {spdx})")
            e["disposition"] = new_disp
        if spdx != old_spdx and old_spdx != "unknown":
            changes.append(f"{rid}: licence {old_spdx} -> {spdx}")
        if pin and e.get("pin") and pin != e["pin"]:
            changes.append(f"{rid}: pin updated ({pin_src})")
            e["pin"] = pin
        elif pin and not e.get("pin"):
            e["pin"] = pin
            changes.append(f"{rid}: pin set ({pin_src})")
        if stale:
            changes.append(f"{rid}: stale (no push {STALE_DAYS}+ days)")
        touched = (
            archived
            or stale
            or (spdx != old_spdx and old_spdx != "unknown")
            or (pin and pin != e.get("pin"))
        )
        if touched:
            note = f" Delta check {TODAY}: spdx={spdx}, archived={archived}, stale={stale}."
            if note not in (e.get("limits") or ""):
                e["limits"] = ((e.get("limits") or "") + note).strip()[:1200]
            e["date"] = TODAY
        refreshed += 1

    cfg = json.load(open(QUERIES, encoding="utf-8"))
    min_stars = max(cfg.get("min_stars", 500), 800)
    added: list[dict] = []
    ideas: list[dict] = []

    for group_name, q_extra, target_hint in GROUP_SEARCH[:MAX_GROUP_SEARCH]:
        if len(added) >= MAX_NEW:
            break
        q = f"{q_extra} stars:>={min_stars} archived:false"
        res = api("/search/repositories?" + urllib.parse.urlencode({"q": q, "sort": "stars", "per_page": 5}))
        for r in (res or {}).get("items") or []:
            if len(added) >= MAX_NEW:
                break
            rid = r.get("full_name")
            if not rid or rid.lower() in known:
                continue
            full = api(f"/repos/{rid}")
            if not full or not vet_new(full):
                continue
            spdx = spdx_for(rid, full)
            pin, pin_src = head_pin(rid)
            disp = "study"
            applies = ["framework"] if "framework" in target_hint or "builder" in target_hint else ["learning"]
            if "modeltab" in target_hint:
                applies = ["modeltab"]
            if "blipbridge" in target_hint:
                applies = ["blipbridge-device-companion"]
            if "health" in target_hint.lower():
                applies = ["noodle-nudge"]
            idea = idea_line(full, group_name)
            entry = {
                "id": rid,
                "status": STATUS,
                "category": CATEGORY,
                "disposition": disp,
                "evidence": "metadata-only",
                "readme_bytes": 0,
                "date": TODAY,
                "applies_to": applies,
                "adopt_ideas": [idea[:500]],
                "reason": (
                    f"Delta survey ({TODAY}): Pareto lead for {group_name} ({target_hint}). "
                    f"{(full.get('description') or '')[:300]} Stars {full.get('stargazers_count')}; "
                    f"archived={bool(full.get('archived'))}."
                )[:1200],
                "limits": (
                    f"GitHub API {TODAY}: licence {spdx!r}; pin {pin_src}; "
                    "search vetting only; nothing cloned or run."
                )[:1200],
            }
            if pin:
                entry["pin"] = pin
            entries.append(entry)
            known[rid.lower()] = entry
            added.append(entry)
            ideas.append({"resource": rid, "target": target_hint, "idea": idea, "group": group_name, "stars": full.get("stargazers_count")})
    ideas.sort(key=lambda x: -(x.get("stars") or 0))

    c = Counter(e["disposition"] for e in entries)
    led["counts"] = dict(c)
    led["generated"] = TODAY
    led["scope"] = (
        (led.get("scope") or "").rstrip(".")
        + f"; delta survey {TODAY} (+{len(added)} rows, {refreshed} actionable rows re-checked)."
    )
    json.dump(led, open(LEDGER, "w"), indent=1)

    lines = [
        f"# Delta survey log ({TODAY})",
        "",
        f"Actionable rows re-checked: **{refreshed}** (adopt, adapt, study).",
        f"New rows added: **{len(added)}** (cap {MAX_NEW}). API calls: {calls['ok']} ok, {calls['fail']} failed.",
        "",
        "## Status and licence changes (sample)",
        "",
    ]
    lines += [f"- {x}" for x in (changes + demotions)[:40]] or ["- none recorded"]
    if len(changes) + len(demotions) > 40:
        lines.append(f"- … and {len(changes) + len(demotions) - 40} more")
    lines += ["", "## Top 10 ideas (new leads)", ""]
    for row in ideas[:10]:
        lines.append(f"- `{row['resource']}` → {row['target']} ({row['group']}): {row['idea'][:160]}")
    lines += ["", "## New repo ids", ""]
    lines += [f"- `{e['id']}` ({e['disposition']})" for e in added] or ["- none"]
    LOG_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("refreshed", refreshed, "added", len(added), "changes", len(changes), "demotions", len(demotions))
    print("log", LOG_MD)


if __name__ == "__main__":
    main()