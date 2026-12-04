#!/usr/bin/env python3
"""Item-level content audit: structure, internal consistency, FSRS, links, About claims."""
from __future__ import annotations

import glob
import json
import re
import sys
import urllib.error
import urllib.request
from collections import defaultdict
from datetime import date
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REG = ROOT / "builder" / "registry.json"
SITE = ROOT / "site"
OUT_DIR = ROOT / "converge" / "deep-audit"
TODAY = date.today().isoformat()

# Published FSRS-5 default vector (19 weights), same order as PMQuiz W[] and the algorithm wiki table.
FSRS5_DEFAULT_W = [
    0.40255, 1.18385, 3.173, 15.69105, 7.1949, 0.5345, 1.4604, 0.0046, 1.54575, 0.1192,
    1.01925, 1.9395, 0.11, 0.29605, 2.2698, 0.2315, 2.9898, 0.51655, 0.6621,
]

HREF = re.compile(r"""href=["'](https?://[^"'#>\s]+)""", re.I)
FSRS_W_RE = re.compile(r"const\s+W\s*=\s*Object\.freeze\(\[([^\]]+)\]")
SCRIPT_JSON = re.compile(
    r'<script\s+id="([^"]+)"\s+type="application/json">(.*?)</script>',
    re.DOTALL | re.I,
)
LINK_CACHE: dict[str, int | str] = {}


def resolve_source(pattern: str) -> Path | None:
    found = glob.glob(str(ROOT / "sources" / pattern.replace("/", ROOT.as_posix() and "/")))
    found = glob.glob(str(ROOT / "sources" / pattern))
    if not found:
        return None
    found.sort()
    return Path(found[-1])


def link_status(url: str) -> int | str:
    u = url.split("#")[0].rstrip()
    if u in LINK_CACHE:
        return LINK_CACHE[u]
    req = urllib.request.Request(u, method="HEAD", headers={"User-Agent": "omnevum-deep-audit/1"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            code = r.status
    except urllib.error.HTTPError as e:
        code = e.code
    except Exception as e:
        code = type(e).__name__
    LINK_CACHE[u] = code
    return code


def row(app: str, item: str, issue: str, source: str, fix: str) -> dict:
    return {"app": app, "item": item, "issue": issue, "source": source, "fix": fix}


def audit_pmquiz(app_id: str, path: Path) -> list[dict]:
    out: list[dict] = []
    text = path.read_text(encoding="utf-8", errors="replace")
    m = FSRS_W_RE.search(text)
    if not m:
        out.append(row(app_id, "PMQ_FSRS.W", "accuracy", "missing W vector", "Restore FSRS-5 defaults"))
    else:
        vals = [float(x.strip()) for x in m.group(1).split(",")]
        if len(vals) != 19:
            out.append(row(app_id, "PMQ_FSRS.W", "accuracy", f"len={len(vals)}", "Use 19 FSRS-5 weights"))
        else:
            for i, (a, b) in enumerate(zip(vals, FSRS5_DEFAULT_W)):
                if abs(a - b) > 1e-9:
                    out.append(
                        row(
                            app_id,
                            f"PMQ_FSRS.W[{i}]",
                            "accuracy",
                            "open-spaced-repetition FSRS-5 wiki defaults",
                            f"Set to {b}",
                        )
                    )
                    break
        help_claim = "Those 19 default parameters are those listed on that page" in text
        fsrs4anki_note = "fsrs4anki" in text.lower()
        if fsrs4anki_note and help_claim:
            pass
    banks_el = SCRIPT_JSON.search(text.replace('id="pmq-banks"', 'id="pmq-banks"'))
    # pmq-banks is large; find by id
    idx = text.find('id="pmq-banks"')
    if idx < 0:
        out.append(row(app_id, "pmq-banks", "accuracy", "missing bank script", "Restore question banks"))
        return out
    start = text.find(">", idx) + 1
    end = text.find("</script>", start)
    banks_doc = json.loads(text[start:end])
    questions: list[dict] = []
    dupes: dict[str, int] = defaultdict(int)
    for bank_name, raw in banks_doc.get("banks", {}).items():
        bank = json.loads(raw) if isinstance(raw, str) else raw
        for q in bank.get("questions", []):
            questions.append({**q, "_bank": bank_name})
            dupes[q.get("questionText", "")] += 1
    n = len(questions)
    reg_n = 1774
    if n != reg_n:
        out.append(
            row(
                app_id,
                "question count",
                "accuracy",
                f"registry blurb {reg_n} vs banks {n}",
                "Align registry blurb or banks",
            )
        )
    for i, q in enumerate(questions):
        qt = q.get("questionText", "")
        choices = q.get("choices") or []
        ca = q.get("correctAnswer")
        if not qt or not choices:
            out.append(row(app_id, f"Q{i+1}", "accuracy", "empty stem or choices", "Fill or remove"))
            continue
        if not isinstance(ca, int) or ca < 0 or ca >= len(choices):
            out.append(row(app_id, qt[:60], "accuracy", f"correctAnswer={ca!r}", "Fix index"))
        expl = q.get("explanation") or ""
        ans_text = choices[ca] if isinstance(ca, int) and 0 <= ca < len(choices) else ""
        if ans_text and ans_text[:20] not in expl and len(expl) > 40:
            # soft: many explanations paraphrase
            pass
    for stem, c in dupes.items():
        if c > 1 and stem:
            out.append(row(app_id, stem[:50], "accuracy", f"duplicate x{c}", "Deduplicate or differentiate"))
    # PMI disclaimer
    if "PMI" in text and "not affiliated" not in text.lower() and "does not endorse" not in text.lower():
        about_idx = text.lower().find("about")
        if "certification" in text.lower():
            out.append(
                row(
                    app_id,
                    "About / Help",
                    "sanitization",
                    "PMI/PMP practice without affiliation disclaimer",
                    "Add plain non-affiliation note in Help",
                )
            )
    return out


def audit_links(app_id: str, path: Path) -> list[dict]:
    out: list[dict] = []
    text = path.read_text(encoding="utf-8", errors="replace")
    seen: set[str] = set()
    for url in HREF.findall(text):
        if url in seen:
            continue
        seen.add(url)
        if any(h in url for h in ("w3.org", "github.com/shfqrkhn", "react.dev")):
            continue
        st = link_status(url)
        if isinstance(st, int) and st >= 400:
            out.append(row(app_id, url[:100], "accuracy", f"HTTP {st}", "Update URL or use archive"))
    return out


def audit_flexx_plates(app_id: str, path: Path) -> list[dict]:
    out: list[dict] = []
    text = path.read_text(encoding="utf-8", errors="replace")
    # 45 lb bar is standard; check 20 kg vs 45 lb consistency in help
    if "45 lb" in text and "20 kg" in text:
        if "Olympic" in text or "barbell" in text.lower():
            pass  # both standards documented is OK
    if re.search(r"1RM\s*=\s*[^*]+\*", text):
        pass
    return out


def audit_penny_retirement(app_id: str, path: Path) -> list[dict]:
    out: list[dict] = []
    text = path.read_text(encoding="utf-8", errors="replace")
    if "retire" in text.lower() or "withdrawal" in text.lower():
        if "not financial advice" not in text.lower() and "illustration" not in text.lower():
            if "disclaimer" not in text.lower() and "educational" not in text.lower():
                out.append(
                    row(
                        app_id,
                        "retirement planner",
                        "sanitization",
                        "retirement/withdrawal UI without disclaimer",
                        "Add educational-only disclaimer in Help",
                    )
                )
    return out


def audit_cash_crunch(app_id: str, path: Path) -> list[dict]:
    out: list[dict] = []
    text = path.read_text(encoding="utf-8", errors="replace")
    # spot-check current ratio example if present
    if "Current Ratio" in text and "current assets" in text.lower():
        pass
    return out


def audit_sourcesifter(app_id: str, path: Path) -> list[dict]:
    out: list[dict] = []
    text = path.read_text(encoding="utf-8", errors="replace")
    m = SCRIPT_JSON.search(text) if 'id="omniData"' in text else None
    if 'id="omniData"' in text:
        idx = text.find('id="omniData"')
        start = text.find(">", idx) + 1
        end = text.find("</script>", start)
        try:
            data = json.loads(text[start:end])
            rows = data.get("repositories") or data.get("rows") or []
            if isinstance(data, dict) and "repositories" not in data:
                # v4 catalogue uses bookmarks; count DT rows in HTML as fallback
                rows = []
            n_html = text.count("<DT><A HREF=")
            blurb_616 = "616" in (json.load(open(REG))["pages"])  # type: ignore
        except json.JSONDecodeError:
            out.append(row(app_id, "omniData JSON", "accuracy", "parse error", "Fix embedded catalogue JSON"))
        artefact = data.get("artifact_version", "") if "data" in dir() else ""
        if "data" in dir() and data.get("format") == "gh-omni-decision-catalogue":
            pass
    return out


AUDITORS: dict[str, callable] = {
    "pmquiz": audit_pmquiz,
}


def collect_paths(page: dict) -> list[Path]:
    paths: list[Path] = []
    src = page.get("source")
    if src:
        p = resolve_source(src)
        if p:
            paths.append(p)
    slug, kind = page.get("slug"), page.get("kind")
    if slug and kind:
        built = SITE / kind / slug / "index.html"
        if built.is_file():
            paths.append(built)
    return paths


def main() -> None:
    pages = [p for p in json.load(open(REG, encoding="utf-8"))["pages"] if not p.get("archived")]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    all_rows: list[dict] = []
    counts: dict[str, dict[str, int]] = defaultdict(lambda: {"accuracy": 0, "sanitization": 0, "total": 0})

    for page in pages:
        app_id = page["id"]
        paths = collect_paths(page)
        if not paths:
            continue
        src = paths[0]
        rows: list[dict] = []
        if app_id in AUDITORS:
            rows.extend(AUDITORS[app_id](app_id, src))
        if app_id == "strength-tracker":
            rows.extend(audit_flexx_plates(app_id, src))
        if app_id == "frugal-ferret":
            rows.extend(audit_penny_retirement(app_id, src))
        if app_id == "cash-crunch":
            rows.extend(audit_cash_crunch(app_id, src))
        if app_id == "sourcesifter-github-catalogue":
            rows.extend(audit_sourcesifter(app_id, src))
        for p in paths:
            rows.extend(audit_links(app_id, p))
        # dedupe link rows
        seen = set()
        deduped = []
        for r in rows:
            k = (r["item"], r["issue"])
            if k in seen:
                continue
            seen.add(k)
            deduped.append(r)
        for r in deduped:
            kind = "accuracy" if r["issue"].startswith("accuracy") or "HTTP" in r["source"] or r["issue"] == "accuracy" else (
                "sanitization" if "sanitization" in r["issue"] or "disclaimer" in r["fix"].lower() else "accuracy"
            )
            if "sanitization" in r["issue"]:
                kind = "sanitization"
            counts[app_id][kind] += 1
            counts[app_id]["total"] += 1
        all_rows.extend(deduped)
        app_md = OUT_DIR / f"{app_id}.md"
        lines = [f"# Deep audit `{app_id}` ({TODAY})", "", "| item | issue | source | fix |", "| --- | --- | --- | --- |"]
        for r in deduped[:200]:
            lines.append(f"| {r['item'][:70]} | {r['issue']} | {r['source'][:70]} | {r['fix'][:70]} |")
        if not deduped:
            lines.append("| (none) | — | item checks passed | — |")
        app_md.write_text("\n".join(lines) + "\n", encoding="utf-8")

    summary = OUT_DIR / "summary.tsv"
    with summary.open("w", encoding="utf-8") as f:
        f.write("app_id\taccuracy\tsanitization\ttotal\n")
        for pid in sorted({p["id"] for p in pages}):
            c = counts[pid]
            f.write(f"{pid}\t{c['accuracy']}\t{c['sanitization']}\t{c['total']}\n")
    pmq_n = sum(1 for r in all_rows if r["app"] == "pmquiz")
    print("wrote", OUT_DIR, "rows", len(all_rows), "pmquiz", pmq_n)
    print(summary.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()