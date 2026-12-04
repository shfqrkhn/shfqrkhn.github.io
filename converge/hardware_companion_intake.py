#!/usr/bin/env python3
"""Hardware-companion survey rows for held intake. Stdlib + GitHub API."""
from __future__ import annotations

import argparse
import base64
import csv
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import date
from io import StringIO
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / "converge" / "reporadar-ledger.json"
CSV_EMBED = Path(__file__).resolve().parent / "hardware_companion_survey_2026-12.csv"
API = "https://api.github.com"
STATUS = "hardware-companion-survey"
CATEGORY = "Hardware companion survey"
TODAY = date.today().isoformat()

RESTRICTIVE = re.compile(r"^(GPL|AGPL|LGPL)", re.I)
NON_OPEN = frozenset({"NOASSERTION", "NONE", None, "", "-"})

OFFENSIVE_IDS = frozenset(
    {
        "7h30th3r0n3/Raspyjack",
        "valleytechsolutions/Quartermaster",
        "BruceDevices/CardputerZero",
        "unagisan69/Zerogotchi",
        "on-my-machine-works/kali-on-cardputerzero",
    }
)

TARGET_MAP = {
    "none": ["none"],
    "WidgetWhisperer Care Guides": ["gear-guardian"],
    "StepSleuth Step Counter": ["stepsleuth-steps"],
    "ChartChomp Charts": ["ts-dash"],
}


def load_token() -> str:
    import subprocess

    r = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, timeout=15)
    if r.returncode == 0 and r.stdout.strip():
        return r.stdout.strip()
    for key in ("GITHUB_TOKEN", "GH_TOKEN"):
        if os.environ.get(key):
            return os.environ[key]
    return ""


TOKEN = load_token()


def api(path: str, retries: int = 4) -> dict | list | None:
    for attempt in range(retries):
        req = urllib.request.Request(
            API + path,
            headers={"Accept": "application/vnd.github+json", "User-Agent": "hardware-companion-intake"},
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


def license_spdx(repo: dict, rid: str) -> tuple[str, str]:
    lic = api(f"/repos/{rid}/license")
    if lic and lic.get("license", {}).get("spdx_id") not in NON_OPEN:
        return lic["license"]["spdx_id"], "API licence endpoint"
    for path in ("LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING"):
        raw = api(f"/repos/{rid}/contents/{path}")
        if not raw or raw.get("encoding") != "base64":
            continue
        try:
            text = base64.b64decode(raw["content"]).decode("utf-8", errors="replace")[:8000]
        except Exception:
            continue
        if "MIT License" in text or "Permission is hereby granted" in text:
            return "MIT", f"LICENSE file {path}"
        if "Apache License" in text and "Version 2.0" in text:
            return "Apache-2.0", f"LICENSE file {path}"
        if "GNU GENERAL PUBLIC LICENSE" in text and "Version 3" in text:
            return "GPL-3.0", f"LICENSE file {path}"
        if "GNU AFFERO GENERAL PUBLIC LICENSE" in text:
            return "AGPL-3.0", f"LICENSE file {path}"
        if "Creative Commons Zero" in text or "CC0 1.0" in text:
            return "CC0-1.0", f"LICENSE file {path}"
    spdx = (repo.get("license") or {}).get("spdx_id")
    if spdx and spdx not in NON_OPEN:
        return spdx, "repository metadata"
    return "-", "no SPDX at API read"


def resolve_pin(rid: str) -> tuple[str | None, str]:
    rel = api(f"/repos/{rid}/releases/latest")
    if rel and rel.get("tag_name"):
        tag = rel["tag_name"]
        commit = rel.get("target_commitish")
        if commit and re.fullmatch(r"[0-9a-f]{40}", commit):
            return commit, f"release {tag}"
        br = api(f"/repos/{rid}/commits/{tag}")
        if br and br.get("sha"):
            return br["sha"], f"release {tag}"
    repo = api(f"/repos/{rid}")
    if not repo:
        return None, "lookup failed"
    branch = repo.get("default_branch") or "main"
    br = api(f"/repos/{rid}/commits/{branch}")
    if br and br.get("sha"):
        return br["sha"], f"default branch {branch}"
    return None, "no pin"


def enforce_verdict(row: dict, spdx: str, rid: str) -> str:
    verdict = row["verdict"].strip().lower()
    if rid in OFFENSIVE_IDS or RESTRICTIVE.match(spdx or "") or spdx in ("-", "NOASSERTION", "none"):
        return "reference"
    return verdict if verdict in ("reject", "reference", "study", "adapt", "adopt") else "reference"


def load_csv(path: Path) -> list[dict[str, str]]:
    text = path.read_text(encoding="utf-8")
    # strip markdown fence if present
    if "```" in text:
        text = re.sub(r"^```\w*\n", "", text)
        text = re.sub(r"\n```\s*$", "", text.strip())
    rows = list(csv.DictReader(StringIO(text)))
    return rows


def add_theme(ledger: dict, source_ids: list[str]) -> None:
    matrix = ledger.setdefault("matrix", [])
    theme = {
        "theme": (
            "Phone-to-hardware companion patterns "
            "(transport abstraction with a simulated backend, animated QR transfer, "
            "optional sound transfer, action-bound confirmation)"
        ),
        "sources": sorted(set(source_ids)),
        "target": "existing apps and the framework, never a new hub app",
        "status": "held",
    }
    for m in matrix:
        if m.get("theme", "").startswith("Phone-to-hardware companion"):
            m.update(theme)
            return
    matrix.append(theme)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", type=Path, default=CSV_EMBED)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    if not TOKEN and not args.dry_run:
        raise SystemExit("No GitHub token")

    rows = load_csv(args.csv)
    led = json.load(open(LEDGER, encoding="utf-8"))
    known = {e["id"].lower(): e for e in led["entries"]}

    import subprocess

    try:
        main_led = json.loads(
            subprocess.check_output(["git", "show", "origin/main:converge/reporadar-ledger.json"])
        )
        main_known = {e["id"].lower() for e in main_led["entries"]}
    except Exception:
        main_known = set()

    skipped: list[str] = []
    added: list[str] = []
    failed: list[str] = []

    for row in rows:
        rid = row["repo"].strip()
        low = rid.lower()
        if low in known or low in main_known:
            skipped.append(rid)
            continue
        if args.dry_run:
            added.append(rid)
            continue

        repo = api(f"/repos/{rid}")
        lookup_note = ""
        if not repo:
            failed.append(rid)
            entry = {
                "id": rid,
                "status": STATUS,
                "category": CATEGORY,
                "disposition": "unavailable",
                "evidence": "metadata-only",
                "readme_bytes": 0,
                "date": TODAY,
                "applies_to": TARGET_MAP.get(row["target"].strip(), ["none"]),
                "adopt_ideas": [row["adopt_ideas"].strip() or "pattern only"],
                "reason": f"Hardware companion survey: repository lookup failed at {TODAY}.",
                "limits": f"GitHub API {TODAY}; no repository metadata; pin -.",
            }
            if row.get("new_app_idea", "none").strip().lower() != "none":
                entry["new_app_idea"] = row["new_app_idea"].strip()[:500]
            led["entries"].append(entry)
            added.append(rid)
            continue

        spdx, lic_src = license_spdx(repo, rid)
        pin, pin_src = resolve_pin(rid)
        if not pin:
            lookup_note = " Pin lookup failed; pin omitted."
            failed.append(rid)

        disposition = enforce_verdict(row, spdx, rid)

        target = row["target"].strip()
        applies = TARGET_MAP.get(target, ["none"])

        adopt = row["adopt_ideas"].strip() or "pattern only"
        if disposition == "reference" and rid in OFFENSIVE_IDS:
            adopt = "pattern only"
        if RESTRICTIVE.match(spdx or "") or spdx == "-":
            adopt = "pattern only"
            disposition = "reference"
        elif disposition == "study":
            adopt = row["adopt_ideas"].strip() or "pattern only"

        ideas = [adopt[:500]]
        new_app = row.get("new_app_idea", "none").strip()
        if new_app.lower() == "none":
            new_app = ""

        stars = repo.get("stargazers_count", 0)
        archived = bool(repo.get("archived"))

        note = row["note"].strip()
        if spdx == "-":
            note = (note + f" Licence not resolved at {TODAY} API read.").strip()
        reason = (
            f"Hardware companion survey ({TODAY}): {note[:500]} "
            f"Stars {stars}; archived={archived}."
        )[:1200]

        limits = [
            f"GitHub API {TODAY}: stars {stars}, archived {archived}, "
            f"licence {spdx!r} ({lic_src}); pin from {pin_src}; survey note only; nothing cloned or run.",
        ]
        if disposition == "reference" or RESTRICTIVE.match(spdx or "") or spdx == "-":
            limits.append("Link-only; no install, copy or run of upstream code.")
        if rid in OFFENSIVE_IDS:
            limits.append("Offensive-security tooling; reference only; no study or adoption.")
        if lookup_note:
            limits.append(lookup_note.strip())
        limits_str = " ".join(limits)[:1200]

        entry: dict = {
            "id": rid,
            "status": STATUS,
            "category": CATEGORY,
            "disposition": disposition,
            "evidence": "metadata-only",
            "readme_bytes": 0,
            "date": TODAY,
            "applies_to": applies,
            "adopt_ideas": ideas,
            "reason": reason,
            "limits": limits_str,
        }
        if pin:
            entry["pin"] = pin
        if new_app:
            entry["new_app_idea"] = new_app[:500]

        led["entries"].append(entry)
        known[low] = entry
        added.append(rid)

    if not args.dry_run and added:
        add_theme(led, added)
        c = Counter(e["disposition"] for e in led["entries"])
        led["counts"] = dict(c)
        led["generated"] = TODAY
        prev = led.get("scope", "")
        if "hardware companion" not in prev.lower():
            led["scope"] = (
                prev.rstrip(".")
                + f"; hardware companion survey {TODAY} (+{len(added)} rows). "
                "Header counts match row dispositions."
            )
        json.dump(led, open(LEDGER, "w"), indent=1)

    print("added", len(added), "skipped", len(skipped), "failed_lookups", len(failed))
    if skipped:
        print("skipped_ids", " ".join(skipped))
    if failed:
        print("lookup_failed", " ".join(failed))


if __name__ == "__main__":
    main()