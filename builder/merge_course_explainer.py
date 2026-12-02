"""Merge a course-diagram embed into a course chapter explainer field (single-file source)."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        print(
            "usage: merge_course_explainer.py <diagram-slug> <course-html> <chapter-id>",
            file=sys.stderr,
        )
        return 2
    slug, course_name, chapter_id = argv[1], argv[2], argv[3]
    embed_path = ROOT / "sources" / "course-diagrams" / slug / "embed.json"
    course_path = ROOT / "sources" / "apps" / course_name
    if not embed_path.is_file() or not course_path.is_file():
        print("FAIL missing embed or course file", file=sys.stderr)
        return 1
    emb = json.loads(embed_path.read_text(encoding="utf-8"))
    raw = course_path.read_text(encoding="utf-8")
    m = re.search(r'(<template data-kd="base">)(.*?)(</template>)', raw, re.S)
    if not m:
        print("FAIL no base template", file=sys.stderr)
        return 1
    data = json.loads(m.group(2))
    explainer = {
        "title": emb["meta"]["title"],
        "alt": (
            "A single unit of work arrives in the input queue, waits in the process stage while it is "
            "transformed, then leaves as finished output on the right. The moving dot shows where the "
            "unit is along the line at each moment."
        ),
        "duration": 6000,
        "beats": [{"t": i * 1500, "text": s["caption"]} for i, s in enumerate(emb["steps"])],
        "visualize": emb["pin"],
        "scene": slug,
        "steps": [
            {"viewBox": s.get("viewBox") or "0 0 400 100", "svg": s["svg"]} for s in emb["steps"]
        ],
        "voice": False,
    }
    found = False
    for lv in data.get("levels", []):
        for ch in lv.get("chapters", []):
            if ch.get("id") == chapter_id:
                ch["explainer"] = explainer
                found = True
    if not found:
        print("FAIL chapter not found:", chapter_id, file=sys.stderr)
        return 1
    new_json = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    out = raw[: m.start(2)] + new_json + raw[m.end(2) :]
    course_path.write_text(out, encoding="utf-8", newline="\n")
    print("merged explainer into", course_name, "chapter", chapter_id)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))