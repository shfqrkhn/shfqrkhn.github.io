#!/usr/bin/env python3
"""Deep FOSS survey: README, docs, tree, and key source files per app + hub (evidence paths)."""
from __future__ import annotations

import base64
import json
import os
import re
import subprocess
import textwrap
import time
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REG = ROOT / "builder" / "registry.json"
GOALS = ROOT / "converge" / "app-goals.json"
MATRIX = ROOT / "converge" / "reporadar-fit-matrix.json"
LEDGER = ROOT / "converge" / "reporadar-ledger.json"
OUT = ROOT / "converge" / "omnevum-app-survey-2026-12-03.md"
CACHE = ROOT / "converge" / ".omnevum-survey-cache.json"
API = "https://api.github.com"
TODAY = date.today().isoformat()
RESTRICTIVE = re.compile(r"^(GPL|AGPL|LGPL)", re.I)
PERMISSIVE = frozenset(
    {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "MPL-2.0", "CC0-1.0", "Unlicense", "OFL-1.1", "Zlib"}
)
MAX_FILE_BYTES = 32000
MAX_TREE = 600
MAX_FILES_PER_REPO = 6
SIGNAL_PATTERNS = [
    ("pwa", re.compile(r"serviceWorker|service-worker|workbox|precache|skipWaiting|clients\.claim", re.I)),
    ("storage", re.compile(r"indexedDB|idb-keyval|dexie|localforage|openDB|persistentStorage", re.I)),
    ("worker", re.compile(r"new Worker\(|Worker\(|postMessage\(|OffscreenCanvas", re.I)),
    ("a11y", re.compile(r"aria-|role=|prefers-reduced-motion|focus-visible|screen reader", re.I)),
    ("export", re.compile(r"download\s*=\s*|Blob\(|text/csv|application/json", re.I)),
    ("crypto", re.compile(r"crypto\.subtle|AES-GCM|encrypt|decrypt|PBKDF2", re.I)),
    ("stream", re.compile(r"ReadableStream|transformStream|chunk|streaming", re.I)),
    ("chart", re.compile(r"canvas\.|getContext\(|d3\.|chart\.|plotly|uplot", re.I)),
    ("spaced", re.compile(r"spaced|interleav|sm-2|leitner|forgetting", re.I)),
    ("offline", re.compile(r"offline|navigator\.onLine|caches\.open", re.I)),
]
PATH_PRIORITIES = [
    (95, re.compile(r"(^|/)service[-_]?worker\.(js|ts)$", re.I)),
    (90, re.compile(r"(^|/)sw\.js$", re.I)),
    (88, re.compile(r"manifest\.json$", re.I)),
    (85, re.compile(r"workbox.*\.(js|ts)$", re.I)),
    (82, re.compile(r"worker\.(js|ts)$", re.I)),
    (80, re.compile(r"(store|storage|db|database|persist)\.(js|ts)$", re.I)),
    (78, re.compile(r"(schema|model)s?\.(json|ts|js)$", re.I)),
    (75, re.compile(r"package\.json$")),
    (72, re.compile(r"^docs?/", re.I)),
    (70, re.compile(r"(^|/)src/(main|index|app)\.(js|ts|tsx)$", re.I)),
    (65, re.compile(r"(^|/)src/.+\.(js|ts|tsx)$", re.I)),
    (50, re.compile(r"README", re.I)),
]
NOISE = frozenset({"awesome", "tutorial", "interview", "leetcode", "bootcamp", "course", "homework"})
LOGIN_BLOCK = re.compile(
    r"\b(api[_ -]?key|oauth|sign[- ]?in required|login required|bearer token|AWS_SECRET)\b", re.I
)

PC_CANDIDATES = [
    "ahujasid/mcp-for-blender",
    "ollama/ollama",
    "ggerganov/llama.cpp",
    "modelcontextprotocol/python-sdk",
]
CACHE_VERSION = 4
MIN_RELEVANCE = 1
FILL_RELEVANCE = 0
SIGNAL_WANT: dict[str, frozenset[str]] = {
    "hub": frozenset({"pwa", "offline", "worker", "storage"}),
    "ts-dash": frozenset({"chart", "worker", "stream"}),
    "strength-tracker": frozenset({"storage", "offline", "export"}),
    "done-depot": frozenset({"pwa", "offline", "storage"}),
    "frugal-ferret": frozenset({"storage", "crypto", "export"}),
    "modeltab": frozenset({"stream", "storage", "worker"}),
    "noodle-nudge": frozenset({"storage", "export", "offline"}),
    "pmquiz": frozenset({"spaced", "storage", "offline"}),
    "humhaven-radio": frozenset({"offline", "storage", "a11y"}),
    "riffready-music-practice": frozenset({"worker", "offline", "stream"}),
    "sourcesifter-github-catalogue": frozenset({"export", "offline", "storage"}),
    "builder": frozenset({"a11y", "export"}),
    "balance-buddy": frozenset({"export", "storage"}),
    "blueprint-buddy": frozenset({"offline"}),
    "cash-crunch": frozenset({"chart", "export"}),
    "deal-dojo": frozenset({"offline"}),
    "global-gambit": frozenset({"chart"}),
    "lead-lantern": frozenset({"offline"}),
    "moral-map": frozenset({"offline"}),
    "process-pilot": frozenset({"export"}),
    "stat-safari": frozenset({"chart", "stream"}),
    "support-scout": frozenset({"export"}),
    "system-sage": frozenset({"storage", "export"}),
    "watt-watcher": frozenset({"offline", "export"}),
    "config-compass": frozenset({"export"}),
    "debt-dial": frozenset({"chart", "export"}),
    "canadian-eco-garden": frozenset({"offline"}),
    "scope-scribe": frozenset({"export", "offline"}),
}
CURATED: dict[str, list[str]] = {
    "hub": ["GoogleChrome/workbox", "vite-pwa/vite-plugin-pwa", "GoogleChrome/lighthouse"],
    "ts-dash": ["mholt/PapaParse", "leeoniya/uPlot", "rawgraphs/rawgraphs-app"],
    "pmquiz": ["ankidroid/Anki-Android", "open-spaced-repetition/fsrs4anki", "stefanhaustein/termlib"],
    "humhaven-radio": ["juliomauro/zerotrola", "offline-music-player/offline-music-player.github.io"],
    "noodle-nudge": ["Eplisium/omega-journal", "intrepidkarthi/dailyvox"],
    "frugal-ferret": ["actualbudget/actual"],
    "sourcesifter-github-catalogue": ["sindresorhus/awesome", "jaywcjlove/awesome-mac"],
    "builder": ["paragonie/csp-builder", "GoogleChrome/lighthouse", "pytest-dev/pytest"],
    "done-depot": ["tastejs/todomvc", "HabitRPG/habitica"],
    "balance-buddy": ["openbq-org/OpenBB", "ledger/ledger", "QuantConnect/Lean"],
    "blueprint-buddy": ["donnemartin/system-design-primer", "shashank88/system_design", "DovAmir/awesome-design-patterns"],
    "cash-crunch": ["openbq-org/OpenBB", "Valdecy/pyDecision", "QuantConnect/Lean"],
    "deal-dojo": ["willdurand/Negotiation", "vinid/NegotiationArena", "charlax/professional-programming"],
    "global-gambit": ["gnurio/porter-strategy-skills", "ethen8181/Business-Analytics", "shashank88/system_design"],
    "lead-lantern": ["charlax/professional-programming", "thoughtbot/guides", "kubernetes/community"],
    "moral-map": ["charlax/professional-programming", "thoughtbot/guides", "DovAmir/awesome-design-patterns"],
    "process-pilot": ["bpmn-io/bpmn-js", "bpmn-io/bpmn-moddle", "kubernetes/community"],
    "stat-safari": ["scikit-learn/scikit-learn", "williamtroup/Heat.js", "jupyter/nbviewer"],
    "support-scout": ["Valdecy/pyDecision", "charlax/professional-programming", "bpmn-io/bpmn-js"],
    "system-sage": ["jupyter/nbviewer", "scikit-learn/scikit-learn", "kubernetes/community"],
    "watt-watcher": ["home-assistant/core", "williamtroup/Heat.js", "bpmn-io/bpmn-js"],
    "config-compass": ["kubernetes/community", "hashicorp/terraform", "bpmn-io/bpmn-js"],
    "debt-dial": ["openbq-org/OpenBB", "QuantConnect/Lean", "Valdecy/pyDecision"],
    "canadian-eco-garden": ["bozp-pzob/digital-gardener", "kubernetes/community", "jupyter/nbviewer"],
    "scope-scribe": ["doorstop-dev/doorstop", "tractorjuice/arc-kit", "json-schema-org/json-schema-spec"],
    "apex-egg-salad": ["JulietaUlanovsky/open-recipes", "andrewda/node-surfrider", "cooklang/Cooklang"],
    "codex-ludus": ["codenicely/bga-notes", "tsss23/boardgame_recommender", "jakepruitt/boardgame"],
    "gear-guardian": ["justjake/rog-ally-docs", "ValveSoftware/SteamOS", "FrameworkComputer/Framework-Laptop-13"],
    "hades-eris-protocol": ["hades2mods/Hades2-Data", "weebl2000/HadesGuides", "Mini-ghost/Hades-II-Boon-Tracker"],
    "modeltab": ["nutlope/llamacoder", "Mintplex-Labs/anything-llm", "google/generative-ai-docs"],
    "riffready-music-practice": ["coderline/alphatab", "coderline/alphatex", "opensheetmusicdisplay/opensheetmusicdisplay"],
    "strength-tracker": ["gzalo/gym-tracker", "wger-project/wger", "brettcannon/setuptools"],
    "youtube-subscriptions": ["TeamNewPipe/NewPipe", "ytdl-org/youtube-dl", "zotify-org/zotify"],
}
SEARCH_OVERRIDES: dict[str, list[str]] = {
    "hub": [
        "workbox pwa offline language:JavaScript stars:>800",
        "vite-plugin-pwa stars:>600 archived:false",
    ],
    "builder": [
        "python static site generator accessibility stars:>700",
        "content-security-policy builder stars:>200",
    ],
    "ts-dash": ["uplot chart csv offline language:JavaScript stars:>350"],
    "pmquiz": ["spaced repetition flashcards offline language:JavaScript stars:>350"],
    "noodle-nudge": ["gratitude journal indexeddb offline language:JavaScript stars:>200"],
    "done-depot": ["todo list offline pwa language:JavaScript stars:>400"],
    "blueprint-buddy": ["system design template checklist stars:>500"],
    "cash-crunch": ["financial ratio calculator javascript stars:>200"],
    "deal-dojo": ["negotiation practice scenario stars:>200"],
    "config-compass": ["configuration management checklist stars:>300"],
    "scope-scribe": ["requirements traceability stars:>400"],
    "stat-safari": ["statistics simulation javascript stars:>400"],
    "humhaven-radio": ["ambient sound player offline language:JavaScript stars:>150"],
    "apex-egg-salad": ["recipe timer kitchen javascript stars:>200"],
    "canadian-eco-garden": ["planting calendar garden javascript stars:>200"],
    "gear-guardian": ["appliance maintenance guide stars:>200"],
    "sourcesifter-github-catalogue": ["awesome list static catalogue stars:>800"],
    "youtube-subscriptions": ["youtube subscription manager offline stars:>150"],
    "watt-watcher": ["home energy audit checklist stars:>150"],
    "global-gambit": ["business strategy case study stars:>400"],
    "debt-dial": ["capital structure visualization stars:>150"],
    "support-scout": ["equipment maintenance decision stars:>150"],
    "process-pilot": ["process mapping workflow stars:>400"],
    "system-sage": ["information systems case study stars:>300"],
    "moral-map": ["ethics case study learning stars:>300"],
    "lead-lantern": ["leadership scenario practice stars:>200"],
    "balance-buddy": [
        "double entry accounting stars:>500",
        "financial accounting education stars:>200",
    ],
    "debt-dial": ["capital structure finance visualization stars:>200"],
}


def token() -> str:
    env = {k: v for k, v in os.environ.items() if k not in ("GITHUB_TOKEN", "GH_TOKEN")}
    r = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, timeout=15, env=env)
    return r.stdout.strip() if r.returncode == 0 else ""


TOKEN = token()


def api(path: str, accept: str | None = None) -> dict | list | str | None:
    headers = {"Accept": accept or "application/vnd.github+json", "User-Agent": "omnevum-deep-survey"}
    req = urllib.request.Request(API + path, headers=headers)
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            time.sleep(0.13)
            raw = r.read()
            if accept and "raw" in accept:
                return raw.decode("utf-8", errors="replace")
            return json.loads(raw)
    except Exception:
        return None


def verify_repo(rid: str, *, pc_ok_copyleft: bool = False) -> dict | None:
    repo = api(f"/repos/{rid}")
    if not repo or repo.get("private") or repo.get("archived"):
        return None
    spdx = (repo.get("license") or {}).get("spdx_id") or "NOASSERTION"
    if RESTRICTIVE.match(spdx or "") and spdx not in PERMISSIVE:
        if not (pc_ok_copyleft and RESTRICTIVE.match(spdx or "")):
            return None
    return repo


def decode_content(blob: dict) -> str:
    if blob.get("encoding") == "base64":
        return base64.b64decode(blob.get("content") or "").decode("utf-8", errors="replace")
    return blob.get("content") or ""


def fetch_file(rid: str, path: str) -> str | None:
    enc = urllib.parse.quote(path, safe="")
    blob = api(f"/repos/{rid}/contents/{enc}")
    if not blob or not isinstance(blob, dict) or blob.get("type") != "file":
        return None
    if (blob.get("size") or 0) > MAX_FILE_BYTES:
        return None
    text = decode_content(blob)
    return text[:MAX_FILE_BYTES]


def fetch_readme(rid: str) -> str:
    raw = api(f"/repos/{rid}/readme", accept="application/vnd.github.raw")
    if isinstance(raw, str) and raw.strip():
        return raw[:48000]
    meta = api(f"/repos/{rid}/readme")
    if isinstance(meta, dict):
        return decode_content(meta)[:48000]
    return ""


def list_tree_paths(rid: str, branch: str) -> list[str]:
    ref = api(f"/repos/{rid}/git/ref/heads/{branch}")
    if not ref or not isinstance(ref, dict):
        ref = api(f"/repos/{rid}/git/refs/heads/{branch}")
    sha = (ref or {}).get("object", {}).get("sha")
    if not sha:
        repo = api(f"/repos/{rid}")
        sha = (repo or {}).get("node_id")  # fallback useless
        br = (repo or {}).get("default_branch") or "main"
        ref = api(f"/repos/{rid}/git/ref/heads/{br}")
        sha = (ref or {}).get("object", {}).get("sha")
    if not sha:
        return []
    tree = api(f"/repos/{rid}/git/trees/{sha}?recursive=1")
    if not tree or not isinstance(tree, dict):
        return []
    out: list[str] = []
    for t in tree.get("tree") or []:
        if t.get("type") != "blob":
            continue
        p = t.get("path") or ""
        if len(p) > 120:
            continue
        low = p.lower()
        if any(x in low for x in ("/node_modules/", "/dist/", "/.git/", "/vendor/", "__pycache__")):
            continue
        out.append(p)
        if len(out) >= MAX_TREE:
            break
    return out


def score_path(path: str, goal_text: str) -> int:
    s = 0
    for pri, pat in PATH_PRIORITIES:
        if pat.search(path):
            s = max(s, pri)
    gt = goal_text.lower()
    for word in re.findall(r"[a-z]{5,}", path.lower()):
        if word in gt:
            s += 3
    return s


def pick_paths(paths: list[str], goal_text: str) -> list[str]:
    ranked = sorted(paths, key=lambda p: -score_path(p, goal_text))
    chosen: list[str] = []
    for p in ranked:
        if p.lower().endswith("readme.md"):
            continue
        if score_path(p, goal_text) < 48:
            continue
        if p in chosen:
            continue
        chosen.append(p)
        if len(chosen) >= MAX_FILES_PER_REPO - 1:
            break
    return chosen


def readme_sections(text: str) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {}
    current = "intro"
    sections[current] = []
    for line in text.splitlines():
        m = re.match(r"^(#{1,3})\s+(.+)", line.strip())
        if m:
            current = m.group(2).strip().lower()[:60]
            sections.setdefault(current, [])
            continue
        if line.strip().startswith(("- ", "* ", "• ")):
            bullet = line.strip()[:200]
            if len(bullet) > 8 and not re.match(r"^[-*•]\s+\S{1,3}\s*$", bullet):
                sections.setdefault(current, []).append(bullet)
    return sections


def excerpt_bullets(sections: dict[str, list[str]], keys: tuple[str, ...], limit: int = 4) -> list[str]:
    out: list[str] = []
    for k, items in sections.items():
        if not any(h in k for h in keys):
            continue
        out.extend(items[:limit])
        if len(out) >= limit:
            break
    if not out:
        for items in sections.values():
            out.extend(items[:2])
            if len(out) >= limit:
                break
    return out[:limit]


def scan_signals(path: str, text: str) -> list[tuple[str, str]]:
    hits: list[tuple[str, str]] = []
    lines = text.splitlines()
    for label, pat in SIGNAL_PATTERNS:
        for i, line in enumerate(lines[:400]):
            if pat.search(line):
                snippet = line.strip()[:140]
                hits.append((label, f"`{path}` L{i + 1}: {snippet}"))
                break
    return hits


def red_team_repo(rid: str, readme: str, repo: dict) -> list[str]:
    notes: list[str] = []
    if LOGIN_BLOCK.search(readme[:12000]):
        notes.append("README mentions API keys or mandatory login; not for shipped Omnevum pages.")
    spdx = (repo.get("license") or {}).get("spdx_id") or "?"
    if RESTRICTIVE.match(spdx):
        notes.append(f"Copyleft licence ({spdx}); study only, no paste-in.")
    if (repo.get("stargazers_count") or 0) < 300:
        notes.append("Low star count; treat as niche reference.")
    if readme and len(readme) < 400:
        notes.append("Thin README; lean on code paths below.")
    return notes


def domain_tokens(app: dict) -> set[str]:
    bits = [app.get("topic") or "", app.get("keywords") or "", app.get("blurb") or ""]
    return {w for w in re.findall(r"[a-z]{5,}", " ".join(bits).lower()) if w not in NOISE}


def domain_overlap(app: dict, profile: dict) -> bool:
    blob = " ".join(
        [
            profile.get("description") or "",
            profile.get("rid") or "",
            " ".join(profile.get("features") or []),
            " ".join(profile.get("usage") or []),
        ]
    ).lower()
    return any(w in blob for w in domain_tokens(app))


def relevance(profile: dict, app_id: str, goal_text: str) -> int:
    if not profile.get("ok"):
        return 0
    rt = " ".join(profile.get("red_team") or [])
    if "mandatory login" in rt or "API keys" in rt:
        return 0
    words = set(re.findall(r"[a-z]{5,}", goal_text.lower()))
    blob = " ".join(
        [profile.get("description") or ""]
        + profile.get("features", [])
        + profile.get("usage", [])
        + profile.get("arch", [])
        + [ev for _, ev in profile.get("signals", [])]
        + [profile.get("rid", "")]
    ).lower()
    hits = sum(1 for w in words if w in blob)
    labels = {a for a, _ in profile.get("signals", [])}
    want = SIGNAL_WANT.get(app_id, frozenset())
    hits += len(labels & want) * 2
    if (profile.get("stars") or 0) >= 5000 and labels & (want or {"pwa", "offline", "chart", "storage"}):
        hits += 1
    return hits


def deep_profile(rid: str, goal_text: str, cache: dict, *, pc_ok_copyleft: bool = False) -> dict:
    key = f"v{CACHE_VERSION}:{rid.lower()}"
    if key in cache:
        cached = cache[key]
        if cached.get("ok") is False and pc_ok_copyleft:
            pass
        elif cached.get("ok") is not False:
            return cached
    repo = verify_repo(rid, pc_ok_copyleft=pc_ok_copyleft)
    if not repo:
        out = {"ok": False, "rid": rid}
        cache[key] = out
        return out
    branch = repo.get("default_branch") or "main"
    readme = fetch_readme(rid)
    paths = list_tree_paths(rid, branch)
    picked = pick_paths(paths, goal_text)
    files: dict[str, str] = {}
    for p in picked:
        body = fetch_file(rid, p)
        if body:
            files[p] = body
    sections = readme_sections(readme)
    features = excerpt_bullets(sections, ("feature", "highlight", "what", "capabilit"))
    usage = excerpt_bullets(sections, ("usage", "getting started", "quick start", "workflow", "how to"), 3)
    arch = excerpt_bullets(sections, ("architect", "design", "data", "model", "structure"), 3)
    signals: list[tuple[str, str]] = []
    for p, body in files.items():
        signals.extend(scan_signals(p, body))
    if readme:
        signals.extend(scan_signals("README.md", readme))
    structure = sorted({p.split("/")[0] for p in paths[:80] if "/" not in p or p.count("/") <= 2})[:12]
    if not structure:
        structure = sorted({p.split("/")[0] for p in paths[:30]})[:10]
    profile = {
        "ok": True,
        "rid": rid,
        "relevance": 0,
        "stars": repo.get("stargazers_count"),
        "spdx": (repo.get("license") or {}).get("spdx_id") or "?",
        "description": (repo.get("description") or "")[:500],
        "pushed": (repo.get("pushed_at") or "")[:10],
        "features": features,
        "usage": usage,
        "arch": arch,
        "signals": signals[:12],
        "paths_sampled": list(files.keys()),
        "tree_roots": structure,
        "red_team": red_team_repo(rid, readme, repo),
    }
    cache[key] = profile
    return profile


def load_matrix_picks() -> dict[str, list[dict]]:
    data = json.load(open(MATRIX, encoding="utf-8"))
    ledger = {e["id"]: e for e in json.load(open(LEDGER, encoding="utf-8"))["entries"]}
    by_app: dict[str, list[dict]] = defaultdict(list)
    disp_rank = {"adopt": 4, "adapt": 3, "study": 2, "reference": 1, "reject": 0}
    for cell in data.get("cells") or []:
        if cell.get("verdict") not in ("adopt", "adapt", "study"):
            continue
        rid = cell.get("resource")
        app = cell.get("app")
        if not rid or not app:
            continue
        led = ledger.get(rid, {})
        ld = led.get("disposition", "reference")
        if ld == "reject" and cell.get("score", 0) < 12:
            continue
        by_app[app].append(
            {
                "rid": rid,
                "score": cell.get("score", 0),
                "verdict": cell.get("verdict"),
                "ledger": ld,
                "rank": cell.get("score", 0) + disp_rank.get(ld, 0) * 5,
            }
        )
    for app, rows in by_app.items():
        rows.sort(key=lambda r: -r["rank"])
    return by_app


def search_queries(app: dict) -> list[str]:
    app_id = app.get("id") or ""
    out = list(SEARCH_OVERRIDES.get(app_id, []))
    kw = (app.get("keywords") or "").split()[:5]
    topic = app.get("topic") or ""
    bits = [w for w in kw if len(w) > 3 and w.lower() not in NOISE][:4]
    if topic and topic not in bits:
        bits.insert(0, topic)
    min_stars = 150 if app.get("kind") == "courses" else 300
    q = " ".join(bits) + f" stars:>={min_stars} archived:false"
    if app.get("kind") in ("tools", "apps") and app.get("id") not in ("pmquiz",):
        q += " language:JavaScript"
    out.append(q)
    if app.get("kind") == "courses" and topic:
        out.append(f"topic:{topic} education stars:>={min_stars} archived:false")
    return out


def search_fallback(app: dict, seen: set[str]) -> list[str]:
    found: list[str] = []
    for q in search_queries(app):
        res = api("/search/repositories?" + urllib.parse.urlencode({"q": q, "sort": "stars", "per_page": 20}))
        for r in (res or {}).get("items") or []:
            rid = r.get("full_name")
            if not rid or rid.lower() in seen or rid.lower() in {x.lower() for x in found}:
                continue
            found.append(rid)
    return found[:24]


def collect_profiles(
    app: dict,
    goal_text: str,
    candidates: list[str],
    curated: list[str],
    cache: dict,
    *,
    min_rel: int,
) -> list[dict]:
    scored: list[tuple[int, dict]] = []
    for rid in candidates[:45]:
        profile = deep_profile(rid, goal_text, cache)
        if not profile.get("ok"):
            continue
        rel = relevance(profile, app["id"], goal_text)
        if rid in curated:
            rel = max(rel, MIN_RELEVANCE)
        profile["relevance"] = rel
        if rel < min_rel and not (min_rel == FILL_RELEVANCE and domain_overlap(app, profile)):
            continue
        boost = 50 if rid in curated else 0
        scored.append((rel + boost + (profile.get("stars") or 0) // 2000, profile))
    scored.sort(key=lambda x: -x[0])
    profiles: list[dict] = []
    picked_ids: set[str] = set()
    for _, profile in scored:
        rid_lower = profile["rid"].lower()
        if rid_lower in picked_ids:
            continue
        picked_ids.add(rid_lower)
        profiles.append(profile)
        if len(profiles) >= 3:
            break
    return profiles


def fold_for_app(app_id: str, goals: dict) -> list[str]:
    g = goals.get(app_id, {})
    folds: list[str] = []
    for check in g.get("stable_edge_checks") or []:
        folds.append(f"Measure: {check}")
    if app_id == "hub":
        folds.append("Fold PWA install/update and offline shell into hub before new apps")
    return folds[:4]


def write_repo_block(profile: dict, i: int) -> list[str]:
    lines: list[str] = []
    if not profile.get("ok"):
        lines.append(f"{i}. `{profile.get('rid')}`: failed public verification at survey time.")
        return lines
    lines.append(
        f"{i}. **`{profile['rid']}`** ({profile.get('stars')} stars, {profile.get('spdx')}, "
        f"push {profile.get('pushed')}, relevance {profile.get('relevance', '?')})"
    )
    if profile.get("tree_roots"):
        lines.append(f"   - Layout roots: {', '.join('`' + x + '`' for x in profile['tree_roots'][:8])}")
    if profile.get("features"):
        lines.append("   - README features / claims:")
        for b in profile["features"][:3]:
            lines.append(f"     - {b[:180]}")
    if profile.get("usage"):
        lines.append("   - UX / flow hints (README):")
        for b in profile["usage"][:2]:
            lines.append(f"     - {b[:180]}")
    if profile.get("arch"):
        lines.append("   - Data / architecture notes:")
        for b in profile["arch"][:2]:
            lines.append(f"     - {b[:180]}")
    if profile.get("signals"):
        lines.append("   - Techniques (code evidence):")
        for _, ev in profile["signals"][:6]:
            lines.append(f"     - {ev}")
    if profile.get("paths_sampled"):
        lines.append("   - Files read: " + ", ".join(f"`{p}`" for p in profile["paths_sampled"]))
    for note in profile.get("red_team") or []:
        lines.append(f"   - Red team: {note}")
    return lines


def main() -> None:
    if not TOKEN:
        raise SystemExit("gh auth required")
    cache: dict = {}
    if CACHE.is_file():
        try:
            cache = json.load(open(CACHE, encoding="utf-8"))
        except json.JSONDecodeError:
            cache = {}

    pages = json.load(open(REG, encoding="utf-8")).get("pages", [])
    goals_list = json.load(open(GOALS, encoding="utf-8")).get("apps", [])
    goals = {g["id"]: g for g in goals_list}
    live = [p for p in pages if not p.get("archived")]
    extra = [
        {"id": "hub", "title": "Omnevum hub", "keywords": "pwa offline service worker installable", "topic": "hub", "kind": "hub"},
        {"id": "builder", "title": "Builder and gates", "keywords": "static site accessibility csp privacy testing", "topic": "hub", "kind": "builder"},
        {"id": "sourcesifter-github-catalogue", "title": "SourceSifter", "keywords": "catalogue github search ledger offline", "topic": "method", "kind": "tools"},
    ]
    for e in extra:
        goals.setdefault(e["id"], {"stable_edge_checks": e["keywords"].split(), "goal": e["title"]})
        if e["id"] not in {p["id"] for p in live}:
            live.append(e)

    matrix_picks = load_matrix_picks()
    seen_global: set[str] = set()
    compact: list[str] = []

    header = [
        "# Omnevum per-app FOSS survey (deep, %s)" % TODAY,
        "",
        "Method: **content-level** pass on each pick: README sections, repository tree, and up to "
        f"{MAX_FILES_PER_REPO} key source files via the GitHub API. Each item lists concrete features, "
        "UX flows, data or architecture notes, and **file paths as evidence**. "
        "Candidates come from the Reporadar fit matrix (study or adopt) with GitHub search fallback; "
        "repos are re-verified (public, not archived, no copyleft block). "
        "Pareto cap: **3 repos per page**. Fold into existing apps first; **no login or API keys** in shipped pages. "
        "Each page also has a **built-in content audit** (shipped HTML/templates/catalogues vs the same evidence).",
        "",
        "Output is public-safe (no private box). PC-only tooling is separated at the end.",
        "",
    ]
    body: list[str] = []

    for app in sorted(live, key=lambda x: x["id"]):
        g = goals.get(app["id"], {})
        goal_text = " ".join(
            [
                app.get("keywords") or "",
                app.get("blurb") or "",
                g.get("goal") or "",
                " ".join(g.get("stable_edge_checks") or []),
            ]
        )
        candidates: list[str] = []
        curated = CURATED.get(app["id"], [])
        for rid in curated:
            if rid not in candidates:
                candidates.append(rid)
        for rid in search_fallback(app, seen_global):
            if rid not in candidates:
                candidates.append(rid)
        for row in matrix_picks.get(app["id"], [])[:35]:
            rid = row["rid"]
            if rid not in candidates:
                candidates.append(rid)

        profiles = collect_profiles(app, goal_text, candidates, curated, cache, min_rel=MIN_RELEVANCE)
        if len(profiles) < 3:
            extra = search_fallback(app, seen_global | {p["rid"].lower() for p in profiles})
            merged = candidates + [r for r in extra if r not in candidates]
            more = collect_profiles(app, goal_text, merged, curated, cache, min_rel=FILL_RELEVANCE)
            seen_ids = {p["rid"].lower() for p in profiles}
            for p in more:
                if p["rid"].lower() not in seen_ids:
                    profiles.append(p)
                    seen_ids.add(p["rid"].lower())
                if len(profiles) >= 3:
                    break
        for p in profiles:
            seen_global.add(p["rid"].lower())

        body.append(f"## {app.get('title', app['id'])} (`{app['id']}`)")
        body.append("")
        body.append(f"Goal: {g.get('goal', '(see registry)')}")
        folds = fold_for_app(app["id"], goals)
        if folds:
            body.append("Fold first: " + "; ".join(folds[:3]))
        body.append("")

        if not profiles:
            body.append("_No repo passed verification and depth bar this pass; widen matrix or search._")
            body.append("")
            compact.append(f"- **{app['id']}**: (none)")
            continue

        top_names = [p["rid"] for p in profiles]
        compact.append(f"- **{app['id']}**: " + ", ".join(f"`{x}`" for x in top_names))

        for i, profile in enumerate(profiles, 1):
            body.extend(write_repo_block(profile, i))
            body.append("")

    body.extend(["", "## PC-only (optional; owner workstation)", ""])
    pc_compact: list[str] = []
    blender_done = False
    for rid in PC_CANDIDATES:
        if blender_done and "blender" in rid.lower():
            continue
        profile = deep_profile(rid, "mcp local llm blender agent", cache, pc_ok_copyleft=True)
        if not profile.get("ok"):
            continue
        if "blender" in rid.lower():
            blender_done = True
        pc_compact.append(profile["rid"])
        body.append(f"### `{profile['rid']}`")
        body.extend(write_repo_block(profile, 0)[1:])
        body.append("")

    lines = (
        header
        + ["## Compact index (top 3 per page)", ""]
        + compact
        + [
            "",
            "**PC:** " + (", ".join(f"`{x}`" for x in pc_compact) if pc_compact else "(see section)"),
            "",
            "---",
            "",
        ]
        + body
    )

    CACHE.write_text(json.dumps(cache, indent=0)[:2_000_000], encoding="utf-8")
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print("wrote", OUT, "apps", len(live), "cache keys", len(cache))
    import subprocess as _sp

    _sp.run([sys.executable, str(ROOT / "converge" / "omnevum_content_audit.py")], check=False)


if __name__ == "__main__":
    import sys

    main()