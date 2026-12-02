"""Build-time checks and optional Visualize export for course diagram scenes."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIAG = ROOT / "sources" / "course-diagrams"
REMOTE = re.compile(r"https?://", re.I)
FORBIDDEN_SVG = re.compile(r"<(script|foreignObject|image)\b", re.I)


def fail(msg: str) -> int:
    print("FAIL", msg)
    return 1


def ok(msg: str) -> None:
    print("PASS", msg)


def run_node(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable.replace("python", "node") if False else "node", *args],
        capture_output=True,
        text=True,
        cwd=cwd,
    )


def validate_embed(slug: str) -> int:
    d = DIAG / slug
    for name in ("visualize-pin.json", "model.mjs", "model.test.mjs", "scene.mjs", "embed.json"):
        if not (d / name).is_file():
            return fail(f"missing {slug}/{name}")
    pin = json.loads((d / "visualize-pin.json").read_text(encoding="utf-8"))
    if pin.get("commit") != "4d04e0f976496e0272e3a07557ba179815957b9e":
        return fail("visualize pin commit must match release v3.1.0 API SHA")
    t = run_node(["--test", "model.test.mjs"], d)
    if t.returncode:
        return fail("model tests: " + (t.stderr or t.stdout)[-400:])
    ok(f"{slug} model tests")
    emb = json.loads((d / "embed.json").read_text(encoding="utf-8"))
    steps = emb.get("steps") or []
    if len(steps) < 2:
        return fail(f"{slug} embed needs at least 2 steps")
    total = 0
    for i, st in enumerate(steps):
        svg = st.get("svg") or ""
        total += len(svg)
        if REMOTE.search(svg):
            return fail(f"step {i} svg must not contain external URLs")
        if FORBIDDEN_SVG.search(svg):
            return fail(f"step {i} svg forbidden tag")
    ok(f"{slug} embed offline-safe ({len(steps)} steps, {total} svg bytes)")
    return 0


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("usage: course_diagram_visualize.py <slug>", file=sys.stderr)
        return 2
    slug = argv[1]
    root_vis = os.environ.get("VISUALIZE_ROOT", "")
    if root_vis:
        print("NOTE: VISUALIZE_ROOT set; copy scene into Visualize examples and export SVG there, then refresh embed.json")
    return validate_embed(slug)


if __name__ == "__main__":
    sys.exit(main(sys.argv))