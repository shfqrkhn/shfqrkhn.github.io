#!/usr/bin/env python3
"""BlipBridge device companion survey rows for held intake. Stdlib + GitHub API."""
from __future__ import annotations

import argparse
import base64
import csv
import json
import re
import subprocess
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import date
from io import StringIO
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / "converge" / "reporadar-ledger.json"
CSV_DEFAULT = ROOT / "converge" / "blipbridge_survey_2026-12.csv"
API = "https://api.github.com"
STATUS = "blipbridge-survey"
CATEGORY = "BlipBridge survey"
TODAY = date.today().isoformat()
SURVEY = "2026-12-03"

UPDATE_IDS = frozenset({"ggerganov/ggwave", "lucaslhm/flipper-irdb"})
RESTRICTIVE = re.compile(r"^(GPL|AGPL|LGPL)", re.I)
COPYLEFT = re.compile(r"^(GPL|AGPL|LGPL|MPL)", re.I)
NON_OPEN = frozenset({"NOASSERTION", "NONE", None, "", "-"})
OFFENSIVE = frozenset(
    {
        "justcallmekoko/ESP32Marauder",
        "7h30th3r0n3/Evil-M5Project",
    }
)
STRICT_RANK = {"reject": 5, "unavailable": 4, "reference": 3, "study": 2, "adapt": 1, "adopt": 0}

TARGET_MAP = {
    "none": ["none"],
    "BlipBridge Device Companion": ["blipbridge-device-companion"],
    "WidgetWhisperer Care Guides": ["gear-guardian"],
    "ChartChomp Charts": ["ts-dash"],
}


def load_token() -> str:
    r = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, timeout=15)
    if r.returncode == 0 and r.stdout.strip():
        return r.stdout.strip()
    return ""


TOKEN = load_token()


def api(path: str, retries: int = 4) -> dict | list | None:
    for attempt in range(retries):
        req = urllib.request.Request(
            API + path,
            headers={"Accept": "application/vnd.github+json", "User-Agent": "blipbridge-intake"},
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
    custom_hint = ""
    for path in ("LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING", "UNLICENSE"):
        raw = api(f"/repos/{rid}/contents/{path}")
        if not raw or raw.get("encoding") != "base64":
            continue
        try:
            text = base64.b64decode(raw["content"]).decode("utf-8", errors="replace")[:12000]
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
        if "GNU LESSER GENERAL PUBLIC LICENSE" in text:
            if "Version 3" in text:
                return "LGPL-3.0", f"LICENSE file {path}"
            return "LGPL-2.1", f"LICENSE file {path}"
        if "Mozilla Public License" in text:
            return "MPL-2.0", f"LICENSE file {path}"
        if "Creative Commons Zero" in text or "CC0 1.0" in text:
            return "CC0-1.0", f"LICENSE file {path}"
        if "BSD 3-Clause" in text:
            return "BSD-3-Clause", f"LICENSE file {path}"
        custom_hint = f"custom or unclear text in {path}"
    spdx = (repo.get("license") or {}).get("spdx_id")
    if spdx and spdx not in NON_OPEN:
        return spdx, "repository metadata"
    if custom_hint:
        return "CUSTOM", custom_hint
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


def parse_target(raw: str) -> list[str]:
    tags: list[str] = []
    for part in re.split(r"\s*;\s*", raw.strip()):
        part = part.strip()
        if not part:
            continue
        mapped = TARGET_MAP.get(part)
        if mapped:
            for t in mapped:
                if t not in tags:
                    tags.append(t)
        elif part.lower() == "none":
            if "none" not in tags:
                tags.append("none")
        else:
            slug = part.lower().replace(" ", "-")
            if slug not in tags:
                tags.append(slug)
    return tags or ["none"]


def apply_verdict_rules(brief: str, spdx: str, rid: str) -> tuple[str, str | None]:
    v = brief.strip().lower()
    if rid in OFFENSIVE:
        return "reference", "offensive-security tooling"
    if spdx == "CUSTOM":
        if v in ("adopt", "adapt", "study"):
            return "reference", "custom licence terms"
        return v if v in ("reject", "reference") else "reference", None
    if spdx == "-" or spdx in ("NOASSERTION", "none"):
        if v in ("adopt", "adapt"):
            return "reference", "no detectable SPDX licence"
    if COPYLEFT.match(spdx or ""):
        if v in ("adopt", "adapt"):
            return "study", f"{spdx} blocks adopt or adapt in shipped MIT pages"
        out = v if v in ("reject", "reference", "study") else "reference"
        return out, None
    out = v if v in ("reject", "reference", "study", "adapt", "adopt") else "reference"
    return out, None


def adopt_ideas_for(disposition: str, raw: str, rid: str) -> list[str]:
    raw = (raw or "").strip()
    if disposition == "reference" and (rid in OFFENSIVE or raw.lower() == "pattern only"):
        return ["pattern only"]
    if raw.lower() in ("", "none"):
        return ["pattern only"] if disposition in ("reject", "reference") else []
    if raw.lower() == "pattern only":
        return ["pattern only"]
    ideas: list[str] = []
    for part in re.split(r",\s*", raw):
        part = part.strip()
        if part and part.lower() != "none":
            ideas.append(part[:500])
    if not ideas and disposition in ("reject", "reference"):
        return ["pattern only"]
    return ideas[:2]


def evidence_for(note: str) -> tuple[str, int]:
    if "readme read" in note.lower():
        return "readme-read", 5000
    return "metadata-only", 0


def load_csv(path: Path) -> list[dict[str, str]]:
    text = path.read_text(encoding="utf-8")
    return list(csv.DictReader(StringIO(text)))


def should_skip(low: str, known: dict, main_known: set) -> bool:
    if low in UPDATE_IDS:
        return False
    if low in known:
        return True
    if low in main_known:
        return True
    return False


def build_entry(row: dict, repo: dict | None) -> tuple[dict, bool, tuple[str, str, str] | None]:
    rid = row["repo"].strip()
    brief_verdict = row["verdict"].strip().lower()
    note = row["note"].strip()
    verdict_change: tuple[str, str, str] | None = None
    failed = False

    if not repo:
        adopt = adopt_ideas_for("unavailable", row["adopt_ideas"], rid)
        entry = {
            "id": rid,
            "status": STATUS,
            "category": CATEGORY,
            "disposition": "unavailable",
            "evidence": "metadata-only",
            "readme_bytes": 0,
            "date": TODAY,
            "applies_to": parse_target(row["target"]),
            "adopt_ideas": adopt or ["pattern only"],
            "reason": f"BlipBridge survey ({SURVEY}): {note[:450]} GitHub API lookup failed at {TODAY}.",
            "limits": f"GitHub API {TODAY}; repository not loaded; pin -.",
        }
        failed = True
        return entry, failed, verdict_change

    spdx, lic_src = license_spdx(repo, rid)
    pin, pin_src = resolve_pin(rid)
    if not pin:
        failed = True

    disposition, rule_reason = apply_verdict_rules(brief_verdict, spdx, rid)
    if disposition != brief_verdict:
        verdict_change = (rid, brief_verdict, disposition, rule_reason or "licence rule")

    ideas = adopt_ideas_for(disposition, row["adopt_ideas"], rid)
    if not ideas:
        ideas = ["pattern only"]

    ev, rbytes = evidence_for(note)
    stars = repo.get("stargazers_count", 0)
    archived = bool(repo.get("archived"))

    limits = [
        f"GitHub API {TODAY}: stars {stars}, archived {archived}, "
        f"licence {spdx!r} ({lic_src}); pin from {pin_src}; survey note; nothing cloned or run.",
    ]
    if disposition in ("reference", "reject") or COPYLEFT.match(spdx or "") or spdx in ("-", "CUSTOM"):
        if disposition != "study":
            limits.append("Link-only; no install, copy or run of upstream code.")
    if rid in OFFENSIVE:
        limits.append("Offensive-security tooling; reference only; neutral wording.")
    if rule_reason:
        limits.append(f"Verdict set to {disposition} because {rule_reason}.")
    if not pin:
        limits.append("Pin not resolved at API read.")

    reason = (
        f"BlipBridge survey ({SURVEY}): {note[:480]} "
        f"Upstream verified {TODAY}; {stars} stars; archived={archived}."
    )[:1200]

    entry: dict = {
        "id": rid,
        "status": STATUS,
        "category": CATEGORY,
        "disposition": disposition,
        "evidence": ev,
        "readme_bytes": rbytes,
        "date": TODAY,
        "applies_to": parse_target(row["target"]),
        "adopt_ideas": ideas,
        "reason": reason,
        "limits": " ".join(limits)[:1200],
    }
    if pin:
        entry["pin"] = pin
    new_app = row.get("new_app_idea", "none").strip()
    if new_app.lower() != "none" and new_app:
        entry["new_app_idea"] = new_app[:500]
    return entry, failed, verdict_change


def add_library_theme(ledger: dict, source_ids: list[str]) -> None:
    matrix = ledger.setdefault("matrix", [])
    theme = {
        "theme": (
            "Phone-to-device companion libraries "
            "(QR and animated QR, sound transfer, authenticated channel, IR data, mesh clients)"
        ),
        "sources": sorted(set(source_ids))[:30],
        "target": "BlipBridge Device Companion and existing apps",
        "status": "held",
    }
    for m in matrix:
        if m.get("theme", "").startswith("Phone-to-device companion libraries"):
            m.update(theme)
            return
    matrix.append(theme)


def replace_entry(entries: list, rid: str, entry: dict) -> None:
    low = rid.lower()
    for i, e in enumerate(entries):
        if e.get("id", "").lower() == low:
            entries[i] = entry
            return
    entries.append(entry)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", type=Path, default=CSV_DEFAULT)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    if not TOKEN and not args.dry_run:
        raise SystemExit("No GitHub token (gh auth login)")

    rows = load_csv(args.csv)
    led = json.load(open(LEDGER, encoding="utf-8"))
    entries = led["entries"]
    known = {e["id"].lower(): e for e in entries}
    try:
        main_led = json.loads(
            subprocess.check_output(["git", "show", "origin/main:converge/reporadar-ledger.json"])
        )
        main_known = {e["id"].lower() for e in main_led["entries"]}
    except Exception:
        main_known = set()

    skipped: list[str] = []
    added: list[str] = []
    updated: list[str] = []
    failed: list[str] = []
    verdict_changes: list[tuple] = []
    theme_sources: list[str] = []

    for row in rows:
        rid = row["repo"].strip()
        low = rid.lower()
        if should_skip(low, known, main_known):
            skipped.append(rid)
            continue
        if args.dry_run:
            if low in UPDATE_IDS:
                updated.append(rid)
            else:
                added.append(rid)
            continue

        repo = api(f"/repos/{rid}")
        entry, lookup_fail, vc = build_entry(row, repo)
        if lookup_fail:
            failed.append(rid)
        if vc:
            verdict_changes.append(vc)

        if low in UPDATE_IDS:
            old = known.get(low, {})
            updated.append(rid)
            replace_entry(entries, rid, entry)
            known[low] = entry
        else:
            entries.append(entry)
            known[low] = entry
            added.append(rid)
        theme_sources.append(rid)
        if len(added) % 20 == 0 and added:
            print("progress", len(added), rid, entry["disposition"], flush=True)

    if not args.dry_run and (added or updated):
        add_library_theme(led, theme_sources)
        c = Counter(e["disposition"] for e in entries)
        led["counts"] = dict(c)
        led["generated"] = TODAY
        prev = led.get("scope", "")
        if "blipbridge" not in prev.lower():
            led["scope"] = (
                prev.rstrip(".")
                + f"; BlipBridge survey {TODAY} (+{len(added)} rows, {len(updated)} updated). "
                "Header counts match row dispositions."
            )
        json.dump(led, open(LEDGER, "w"), indent=1)

    print("added", len(added), "updated", len(updated), "skipped", len(skipped), "failed", len(failed))
    if skipped:
        print("skipped_ids", " ".join(skipped))
    if updated:
        print("updated_ids", " ".join(updated))
    if failed:
        print("lookup_failed", " ".join(failed))
    for vc in verdict_changes:
        print("verdict_change", vc[0], vc[1], "->", vc[2], vc[3])
    if not args.dry_run and (added or updated):
        print("total", len(entries))


if __name__ == "__main__":
    main()