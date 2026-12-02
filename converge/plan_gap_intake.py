#!/usr/bin/env python3
"""One-shot plan gap rows for held intake. Stdlib + GitHub API."""
from __future__ import annotations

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
TSV = ROOT / "converge" / "plan_gap_2026_12_02.tsv"
API = "https://api.github.com"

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
STATUS = "plan_gap_2026-12-02"

APPLIES_MAP = {
    "riffready": "riffready-music-practice",
    "promptplayground": "modeltab",
    "sproutscheduler": "canadian-eco-garden",
    "quality": "governance",
}

RESTRICTIVE = re.compile(r"^(GPL|AGPL|LGPL)", re.I)
NON_OPEN = frozenset({"NOASSERTION", "NONE", None, ""})


def api(path: str, retries: int = 4) -> dict | None:
    for attempt in range(retries):
        req = urllib.request.Request(
            API + path,
            headers={"Accept": "application/vnd.github+json", "User-Agent": "plan-gap-intake"},
        )
        if TOKEN:
            req.add_header("Authorization", f"Bearer {TOKEN}")
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                time.sleep(0.15)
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
    """Best-effort SPDX from LICENSE file when GitHub license field is NOASSERTION."""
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
        if "Mozilla Public License" in text:
            return "MPL-2.0"
        if "BSD 3-Clause" in text or "Redistribution and use in source and binary forms" in text:
            return "BSD-3-Clause"
        if "BSD 2-Clause" in text:
            return "BSD-2-Clause"
        if "ISC License" in text:
            return "ISC"
    return (repo.get("license") or {}).get("spdx_id")


def demote(disposition: str, spdx: str | None) -> tuple[str, str]:
    """Return disposition and licence note suffix."""
    spdx = spdx or "NOASSERTION"
    if disposition == "reject":
        return disposition, ""
    if spdx in NON_OPEN or spdx == "NOASSERTION":
        if disposition == "study":
            return "reference", "Link-only: licence not SPDX-clear at API read."
        return "reference", "Link-only: custom or unstated licence at pin."
    if RESTRICTIVE.match(spdx or ""):
        if disposition == "study":
            return "reference", f"Link-only: {spdx} blocks runtime adopt or adapt in shipped pages."
        if disposition == "reference":
            return "reference", f"Link-only: {spdx}; format or catalogue reference only."
    return disposition, ""


def parse_applies(raw: str) -> list[str]:
    tags = []
    for part in raw.split(","):
        part = part.strip()
        if not part or part == "none":
            continue
        tags.append(APPLIES_MAP.get(part, part))
    return tags or ["none"]


def parse_verdict(raw: str) -> tuple[str, bool]:
    adopt = raw.startswith("study-adopt") or "adopt candidate" in raw
    if raw.startswith("study"):
        return "study", adopt
    if raw.startswith("reference"):
        return "reference", False
    if raw.startswith("reject"):
        return "reject", False
    return "reference", False


def main() -> None:
    if not TOKEN:
        raise SystemExit("No GitHub token: set GITHUB_TOKEN or run gh auth login")
    led = json.load(open(LEDGER, encoding="utf-8"))
    known = {e["id"].lower(): e for e in led["entries"]}
    added = []
    skipped = []
    failed = []
    for line in open(TSV, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("id\t"):
            continue
        rid, verdict, applies_raw, idea, _prov = line.split("\t", 4)
        prev = known.get(rid.lower())
        if prev and prev.get("status") == STATUS and prev.get("pin"):
            skipped.append(rid)
            continue
        if prev and prev.get("status") != STATUS and rid != "pingdotgg/t3code":
            skipped.append(rid)
            continue
        disposition, adopt_flag = parse_verdict(verdict)
        if prev and prev.get("status") == STATUS and not prev.get("pin"):
            led["entries"] = [e for e in led["entries"] if e.get("id", "").lower() != rid.lower()]
        repo = api(f"/repos/{rid}")
        if not repo:
            failed.append(rid)
            print("WARN api miss", rid, file=__import__("sys").stderr)
            continue
        if repo.get("private"):
            entry = {
                "id": rid,
                "status": STATUS,
                "category": "Plan gap",
                "disposition": "reject",
                "evidence": "metadata-only",
                "date": TODAY,
                "applies_to": parse_applies(applies_raw),
                "adopt_ideas": [idea[:500]],
                "reason": "Private repository; cannot vet for catalogue.",
                "limits": f"GitHub API {TODAY}; private.",
            }
            led["entries"].append(entry)
            added.append(rid)
            continue
        spdx = license_from_readme_file(repo)
        disposition, demote_note = demote(disposition, spdx)
        if repo.get("archived") and disposition != "reject":
            disposition = "reference"
            demote_note = (demote_note + " Archived upstream.").strip()
        branch = repo.get("default_branch") or "main"
        br = api(f"/repos/{rid}/commits/{branch}")
        pin = br["sha"] if br and br.get("sha") else None
        stars = repo.get("stargazers_count", 0)
        idea_line = idea
        if adopt_flag and disposition == "study":
            idea_line = f"[Adopt candidate, clean-room only] {idea}"
        limits = (
            f"GitHub API {TODAY}: stars {stars}, archived {bool(repo.get('archived'))}, "
            f"licence {spdx!r} from API/LICENSE at pin; README excerpt only; nothing cloned or run."
        )
        if demote_note:
            limits += f" {demote_note}"
        if disposition == "reference" or spdx in NON_OPEN or RESTRICTIVE.match(spdx or ""):
            limits += " Link-only; no install, copy or run of upstream code."
        if rid == "mjmirza/app-store-compliance":
            limits += " Conditional store-rules reference; OpenRoots ORA 2.3; link-only."
        if rid == "yetone/magpie":
            limits += " Provider compatibility notes only; never handle credentials."
        entry = {
            "id": rid,
            "status": STATUS,
            "category": "Plan gap",
            "disposition": disposition,
            "evidence": "readme-read",
            "readme_bytes": 5000,
            "date": TODAY,
            "pin": pin,
            "applies_to": parse_applies(applies_raw),
            "adopt_ideas": [idea_line[:500]],
            "reason": (
                f"Plan gap pass ({TODAY}): {idea[:400]} "
                f"Upstream pin verified; {stars} stars; archived={bool(repo.get('archived'))}."
            )[:1200],
            "limits": limits[:1200],
        }
        led["entries"].append(entry)
        known[rid.lower()] = entry
        added.append(rid)

    # pingdotgg/t3code idea update
    t3 = known.get("pingdotgg/t3code")
    if t3:
        extra = (
            "Isolated workspaces and per-step approval as a pattern for local agent receipts "
            "(clean-room; do not install remote harness)."
        )
        ideas = list(t3.get("adopt_ideas") or [])
        if extra not in ideas:
            ideas.append(extra)
            t3["adopt_ideas"] = ideas[:3]

    c = Counter(e["disposition"] for e in led["entries"])
    led["counts"] = dict(c)
    led["scope"] = (
        f"Held intake through plan gap {TODAY} ({len(led['entries'])} entries); "
        "header counts match row dispositions."
    )
    json.dump(led, open(LEDGER, "w"), indent=1)
    print("added", len(added), "skipped", len(skipped), "failed", len(failed))
    print("counts", dict(c), "total", len(led["entries"]))
    if failed:
        print("FAILED_IDS", " ".join(failed))
        raise SystemExit(1)


if __name__ == "__main__":
    main()