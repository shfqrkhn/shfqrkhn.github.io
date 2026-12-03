#!/usr/bin/env python3
"""Audit shipped Omnevum page content vs public evidence (inventory, gaps, staleness)."""
from __future__ import annotations

import glob
import json
import os
import re
import subprocess
import urllib.request
from datetime import date
from json import JSONDecoder
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REG = ROOT / "builder" / "registry.json"
SURVEY = ROOT / "converge" / "omnevum-app-survey-2026-12-03.md"
LEDGER = ROOT / "converge" / "reporadar-ledger.json"
TODAY = date.today().isoformat()
SOURCES = ROOT / "sources"


def resolve_source(pattern: str) -> Path | None:
    found = glob.glob(str(SOURCES / pattern.replace("/", os.sep)))
    if not found:
        return None
    found.sort(key=lambda p: [int(x) if x.isdigit() else x for x in re.findall(r"\d+|\D+", p)])
    return Path(found[-1])


def parse_compact_foss(text: str) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    in_compact = False
    for line in text.splitlines():
        if line.startswith("## Compact index"):
            in_compact = True
            continue
        if in_compact and line.startswith("---"):
            break
        if in_compact and line.startswith("- **"):
            m = re.match(r"- \*\*([^*]+)\*\*: (.+)", line)
            if not m:
                continue
            app_id, rest = m.group(1), m.group(2).strip()
            if rest == "(none)":
                out[app_id] = []
            else:
                out[app_id] = re.findall(r"`([^`]+)`", rest)
    return out


def gh_latest_tag(repo: str) -> str | None:
    env = {k: v for k, v in os.environ.items() if k not in ("GITHUB_TOKEN", "GH_TOKEN")}
    tok = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, timeout=15, env=env)
    if tok.returncode != 0:
        return None
    req = urllib.request.Request(
        f"https://api.github.com/repos/{repo}/releases/latest",
        headers={"Authorization": f"Bearer {tok.stdout.strip()}", "Accept": "application/vnd.github+json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.load(r)
            return (data.get("tag_name") or "").lstrip("v") or None
    except Exception:
        return None


def extract_json_script(html: str, script_id: str) -> dict | None:
    m = re.search(
        rf'<script[^>]*\bid="{re.escape(script_id)}"[^>]*>(\{{)',
        html,
        re.I,
    )
    if not m:
        return None
    try:
        obj, _ = JSONDecoder().raw_decode(html, m.start(1))
        return obj if isinstance(obj, dict) else None
    except json.JSONDecodeError:
        return None


def extract_kd_base(html: str) -> dict | None:
    m = re.search(r'<template data-kd="base">(\{)', html)
    if not m:
        return None
    try:
        obj, _ = JSONDecoder().raw_decode(html, m.start(1))
        return obj if isinstance(obj, dict) else None
    except json.JSONDecodeError:
        meta = {}
        for key in ("asOf", "updated", "title", "notVerifiedFor"):
            mm = re.search(rf'"{key}"\s*:\s*"([^"]*)"', html[m.start(1) : m.start(1) + 8000])
            if mm:
                meta[key] = mm.group(1)
        return {"meta": meta, "chapters": []}


def count_pmq_questions(banks: dict) -> int:
    n = 0
    for raw in banks.values():
        if isinstance(raw, str):
            n += raw.count('"questionText"')
    return n


def lib_pins_from_html(html: str) -> list[tuple[str, str, str]]:
    hdr = html[:4000]
    m = re.search(r"Bundled libs inside the module:([^.]+)\.", hdr, re.I)
    if not m:
        return []
    pins = re.findall(r"(React|PapaParse|uPlot|Dexie)\s+([\d.]+)", m.group(1))
    mapping = {"PapaParse": "mholt/PapaParse", "uPlot": "leeoniya/uPlot", "Dexie": "dexie/Dexie.js", "React": "facebook/react"}
    return [(name, ver, mapping.get(name, "")) for name, ver in pins]


def days_since(iso: str) -> int | None:
    try:
        d = date.fromisoformat(iso[:10])
        return (date.today() - d).days
    except ValueError:
        return None


def audit_page(app: dict, foss: list[str]) -> list[str]:
    lines: list[str] = ["### Built-in content audit", ""]
    app_id = app["id"]
    actions: list[str] = []

    if app_id == "sourcesifter-github-catalogue":
        matches = sorted((SOURCES / "method").glob("TECH-AINT-GH-SourceSifter-v*.html"))
        if not matches:
            lines.append("- **Inventory**: SourceSifter method HTML not found.")
            lines.extend(_actions_block(actions))
            return lines
        src_path = matches[-1]
        html = src_path.read_text(encoding="utf-8", errors="replace")
        omni = extract_json_script(html, "omniData") or {}
        repos_n = len(omni.get("repositories") or [])
        led_n = len(json.load(open(LEDGER, encoding="utf-8")).get("entries", []))
        lines.append(
            f"- **Inventory**: `sources/method/{src_path.name}` omniData "
            f"`artifact_version` {omni.get('artifact_version', '?')}, `generated_on` {omni.get('generated_on', '?')}, "
            f"{repos_n} embedded repositories (`script#omniData`)."
        )
        lines.append(
            f"- **Ledger**: `converge/reporadar-ledger.json` has {led_n} vetting rows (reject, reference, study, adopt, and others); "
            f"the embedded catalogue is the curated bookmark shortlist, not the full ledger."
        )
        led_ids = {e["id"].lower() for e in json.load(open(LEDGER, encoding="utf-8"))["entries"]}
        cat_ids = {r.get("id", "").lower() for r in omni.get("repositories") or [] if isinstance(r, dict)}
        missing = [r.get("id") for r in omni.get("repositories") or [] if isinstance(r, dict) and r.get("id", "").lower() not in led_ids]
        if missing[:1]:
            actions.append(
                f"**Fix**: {len(missing)} embedded catalogue ids are absent from the ledger (example `{missing[0]}`); "
                "re-vet before next omniData publish."
            )
        if foss:
            actions.append(
                f"**Add**: Borrow list-curation patterns from https://github.com/{foss[0]} for taxonomy only; "
                "do not embed their data wholesale."
            )
        lines.append(f"- **Staleness**: catalogue `generated_on` {omni.get('generated_on', '?')} vs survey {TODAY}.")
        if omni.get("generated_on") != TODAY:
            actions.append("**Cut**: Drop stale refresh claims in UI if `generated_on` lags the ledger refresh date.")
    elif app_id == "hub":
        sw = (ROOT / "builder" / "sw.template.js").read_text(encoding="utf-8", errors="replace")
        lines.append("- **Inventory**: Hub shell from `builder/build.py`; service worker template `builder/sw.template.js` (not Workbox).")
        lines.append(f"- **Evidence read**: worker template is {len(sw.splitlines())} lines; precache list built at compile time.")
        if foss:
            actions.append(
                f"**Add** (PWA): Study cache strategies in https://github.com/{foss[1] if len(foss) > 1 else foss[0]} "
                "(`demos/src/workbox-expiration/sw.js` in survey); fold into `builder/sw.template.js`, not a runtime CDN."
            )
            actions.append(
                f"**Fix** (quality gate): Run Lighthouse PWA checks from https://github.com/{foss[0]} against built `site/` in CI."
            )
    elif app_id == "builder":
        st = (ROOT / "builder" / "selftest.py").read_text(encoding="utf-8", errors="replace")
        n_tests = len(re.findall(r"^\s*ok\(", st, re.M))
        lines.append(f"- **Inventory**: `builder/build.py`, `builder/selftest.py` (~{n_tests} `ok(` checks referenced).")
        if foss:
            actions.append(
                f"**Add**: CSP regression fixtures patterned on https://github.com/paragonie/csp-builder "
                "(survey cites `addDirective()` in README)."
            )
    else:
        pattern = app.get("source")
        if not pattern:
            lines.append("- **Inventory**: No local `source` in registry (remote or generated).")
        else:
            path = resolve_source(pattern)
            if not path:
                lines.append(f"- **Inventory**: Source pattern `{pattern}` not found under `sources/`.")
                lines.extend(_actions_block(actions))
                return lines
            rel = path.relative_to(ROOT).as_posix()
            html = path.read_text(encoding="utf-8", errors="replace")
            meta = extract_json_script(html, "content-meta") or extract_json_script(html, "tt-content-meta")
            kd = extract_kd_base(html)

            if kd:
                m = kd.get("meta") or {}
                levels = kd.get("levels") or kd.get("chapters") or []
                act_list = kd.get("activities") or []
                if isinstance(act_list, dict):
                    act_n = len(act_list)
                else:
                    act_n = len(act_list) + sum(
                        len(c.get("activities") or []) for c in levels if isinstance(c, dict)
                    )
                lines.append(
                    f"- **Inventory**: `{rel}` KD reader; `meta.updated` {m.get('updated', '?')}, "
                    f"`meta.asOf` {m.get('asOf', '?')}, {len(levels)} levels, {act_n} activity bundles, "
                    f"{len(kd.get('glossary') or [])} glossary entries, {len(kd.get('sources') or [])} cited sources "
                    f"(`template data-kd=base`)."
                )
                nv = m.get("notVerifiedFor") or ""
                if nv:
                    lines.append(f"- **Accuracy flag (in app)**: {nv[:220]}{'…' if len(nv) > 220 else ''}")
                upd_days = days_since(str(m.get("updated", "")))
                if upd_days is not None and upd_days > 60:
                    actions.append(
                        f"**Fix**: Refresh dated examples or bump `meta.updated` ({m.get('updated')}); "
                        f"content age {upd_days} days vs survey {TODAY} (`{rel}`)."
                    )
                if foss:
                    actions.append(
                        f"**Add**: Tighten worked-example layout using offline study surface patterns from "
                        f"https://github.com/{foss[0]} (see FOSS survey evidence paths)."
                    )
            elif app_id == "pmquiz":
                banks_doc = extract_json_script(html, "pmq-banks") or {}
                banks = banks_doc.get("banks") or {}
                qn = count_pmq_questions(banks)
                lines.append(
                    f"- **Inventory**: `{rel}`; {len(banks)} embedded banks, {qn} `questionText` occurrences, "
                    f"content date {banks_doc.get('date', '?')} (`script#pmq-banks`)."
                )
                lines.append("- **Libraries**: FSRS-5 scheduler implemented in-page (Help cites published algorithm; no FSRS library bundle).")
                if "fsrs4anki" in " ".join(foss).lower() or any("fsrs" in f.lower() for f in foss):
                    repo = next((f for f in foss if "fsrs" in f.lower()), "open-spaced-repetition/fsrs4anki")
                    actions.append(
                        f"**Fix**: Diff default FSRS weights against https://github.com/{repo} "
                        f"(canonical parameter file in that repo); keep in-app parity note in Help."
                    )
                blurb_n = 1774
                if qn != blurb_n:
                    actions.append(
                        f"**Fix**: Registry blurb cites {blurb_n} questions; embedded count is {qn} "
                        f"(`builder/registry.json` vs `script#pmq-banks` in `{rel}`)."
                    )
            elif app_id == "ts-dash":
                pins = lib_pins_from_html(html)
                ver_line = next((l for l in html.splitlines()[:12] if "Bundled libs" in l), "")
                lines.append(f"- **Inventory**: `{rel}`; {ver_line.strip()[:240]}")
                for name, ver, upstream in pins:
                    if not upstream:
                        continue
                    latest = gh_latest_tag(upstream)
                    if latest and latest != ver:
                        actions.append(
                            f"**Fix**: Bundled {name} {ver} in `{rel}`; GitHub API `releases/latest` for "
                            f"`{upstream}` returned tag **v{latest}** on {TODAY} "
                            f"(https://github.com/{upstream}/releases/tag/v{latest}). Re-pin only after build + chart QA."
                        )
                    elif latest:
                        lines.append(
                            f"- **Pin check**: {name} {ver} matches API latest **v{latest}** for `{upstream}` ({TODAY})."
                        )
                    elif name == "React":
                        lines.append(
                            "- **Pin check**: Could not re-fetch React `releases/latest` at audit time; skip version bump claims."
                        )
                if foss:
                    raw = next((f for f in foss if "rawgraphs" in f), None)
                    if raw:
                        actions.append(
                            f"**Add**: Optional worker chart path from https://github.com/{raw} "
                            "(`src/worker/worker.js` in survey) for heavy packs; keep default path simple."
                        )
            elif app_id == "done-depot":
                chk = extract_json_script(html, "dd-bundled-checklists") or {}
                templates = chk.get("templates") or []
                lines.append(
                    f"- **Inventory**: `{rel}`; {len(templates)} bundled checklist templates "
                    f"(date {chk.get('date', '?')}, `script#dd-bundled-checklists`)."
                )
                names = [t.get("name") for t in templates if isinstance(t, dict)]
                if names:
                    lines.append("- **Templates**: " + ", ".join(names[:8]) + ("…" if len(names) > 8 else ""))
            elif meta:
                lines.append(
                    f"- **Inventory**: `{rel}`; content-meta v{meta.get('dataVersion', '?')}, "
                    f"date {meta.get('date', '?')}, source: {str(meta.get('source', ''))[:120]}."
                )
            else:
                lines.append(f"- **Inventory**: `{rel}` ({len(html) // 1024} KB source); no standard content-meta or KD base block found.")

            prov = extract_json_script(html, "provider-content") or extract_json_script(html, "provider-presets")
            if prov and app_id == "modeltab":
                lines.append(
                    f"- **Provider catalogue**: version {prov.get('dataVersion')}, date {prov.get('date', '?')} "
                    f"({len(prov.get('presets') or [])} presets in embedded provider list)."
                )
                if days_since(str(prov.get("date", ""))) or 0 > 120:
                    actions.append(
                        f"**Fix**: Refresh provider preset metadata dated {prov.get('date')} (`{rel}`); "
                        "no API keys in page, but names and capability flags can drift."
                    )
                actions.append(
                    "**Cut**: Do not ship cloud-chat patterns from survey refs that require login "
                    "(e.g. `f/prompts.chat`); PC-only Ollama path is separate."
                )

    if not any(l.startswith("- **Inventory**") for l in lines):
        lines.append("- **Inventory**: (see registry source; no automated block matched).")

    lines.extend(_actions_block(actions, foss))
    return lines


def _actions_block(actions: list[str], foss: list[str] | None = None) -> list[str]:
    out: list[str] = []
    if actions:
        out.append("- **Add / fix / cut (evidence-linked)**:")
        for a in actions:
            out.append(f"  - {a}")
    elif foss:
        out.append(
            "- **Add / fix / cut**: No automated gap fired; use FOSS survey repos above before expanding bundled content."
        )
    else:
        out.append("- **Add / fix / cut**: No FOSS pick and no rule hit; manual review against primary sources still required.")
    out.append("")
    return out


def merge_audits_into_survey(survey_path: Path, audits: dict[str, list[str]]) -> None:
    text = survey_path.read_text(encoding="utf-8")
    parts = text.split("\n## ")
    if not parts:
        return
    head = parts[0]
    out = [head.rstrip()]
    for chunk in parts[1:]:
        m = re.search(r"\(`([a-z0-9-]+)`\)", chunk)
        app_id = m.group(1) if m else None
        block = chunk
        if app_id and app_id in audits and "### Built-in content audit" not in chunk:
            fold_end = block.find("Fold first:")
            if fold_end >= 0:
                insert_at = block.find("\n\n", fold_end)
            else:
                insert_at = block.find("\n\n")
            if insert_at < 0:
                insert_at = len(block)
            audit_text = "\n".join(audits[app_id])
            block = block[:insert_at] + "\n\n" + audit_text + block[insert_at:]
        out.append("## " + block.lstrip())
    survey_path.write_text("\n".join(out), encoding="utf-8")


def main() -> None:
    pages = json.load(open(REG, encoding="utf-8")).get("pages", [])
    live = [p for p in pages if not p.get("archived")]
    extra = [
        {"id": "hub", "title": "Omnevum hub", "source": None},
        {"id": "builder", "title": "Builder", "source": None},
        {"id": "sourcesifter-github-catalogue", "title": "SourceSifter", "source": "method/TECH-AINT-GH-SourceSifter-v*.html"},
    ]
    live.extend(extra)
    foss_map = parse_compact_foss(SURVEY.read_text(encoding="utf-8")) if SURVEY.is_file() else {}
    audits = {app["id"]: audit_page(app, foss_map.get(app["id"], [])) for app in live}
    merge_audits_into_survey(SURVEY, audits)
    print("merged content audits for", len(audits), "pages into", SURVEY)


if __name__ == "__main__":
    main()