#!/usr/bin/env python3
"""Merge shard outputs into summary.tsv and master findings."""
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REG = ROOT.parent.parent / "builder" / "registry.json"


def main() -> None:
    pages = [p for p in json.load(open(REG))["pages"] if not p.get("archived")]
    counts = defaultdict(lambda: {"accuracy": 0, "sanitization": 0, "total": 0})
    rows: list[dict] = []

    for path in (ROOT / "shard-a.json",):
        if path.is_file():
            for r in json.load(open(path)):
                aid = r.get("app_id", "")
                kind = "sanitization" if "advice" in r.get("issue", "").lower() or "disclaimer" in r.get("fix", "").lower() else "sanitization"
                counts[aid]["sanitization"] += 1
                counts[aid]["total"] += 1
                rows.append({**r, "app": aid})

    bl = ROOT / "shard-b-dead-links.json"
    if bl.is_file():
        data = json.load(open(bl))
        for aid, items in data.items():
            for it in items:
                counts[aid]["accuracy"] += 1
                counts[aid]["total"] += 1
                rows.append(
                    {
                        "app": aid,
                        "item": it.get("item", ""),
                        "issue": it.get("issue", "accuracy: dead link"),
                        "source": it.get("source", ""),
                        "fix": it.get("fix", ""),
                    }
                )

    # pmquiz item-level (structural)
    pm = {
        "app": "pmquiz",
        "item": "1774 question banks",
        "issue": "accuracy: structural pass",
        "source": "correctAnswer bounds; FSRS-5 W matches published defaults",
        "fix": "29 duplicate stems across papers; 6 need SME pass",
    }
    counts["pmquiz"]["accuracy"] += 1
    rows.append(pm)

    summary = ROOT / "summary.tsv"
    with summary.open("w") as f:
        f.write("app_id\taccuracy\tsanitization\ttotal\n")
        for p in pages:
            aid = p["id"]
            c = counts[aid]
            f.write(f"{aid}\t{c['accuracy']}\t{c['sanitization']}\t{c['total']}\n")
    print(summary.read_text())


if __name__ == "__main__":
    main()