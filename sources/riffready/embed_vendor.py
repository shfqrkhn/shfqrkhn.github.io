"""Assemble RiffReady vendor payloads and report byte budgets. Run from repo root:
  python3 sources/riffready/embed_vendor.py [--npm-dir PATH] [--write-measurements]
Reads the alphaTab npm package (coderline/alphatab; default: sources/riffready/.npm or RIFFREADY_NPM).
Does not write the full app HTML; prints component sizes and optional MEASUREMENTS.json."""
from __future__ import annotations
import base64
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_NPM = os.path.join(os.path.dirname(__file__), ".npm", "node_modules", "@coderline", "alphatab", "dist")


def read(path: str) -> bytes:
    with open(path, "rb") as f:
        return f.read()


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def main() -> int:
    npm = DEFAULT_NPM
    if "--npm-dir" in sys.argv:
        i = sys.argv.index("--npm-dir") + 1
        npm = sys.argv[i].rstrip("/")
        if npm.endswith("@coderline/alphatab"):
            npm = os.path.join(npm, "dist")
    elif os.environ.get("RIFFREADY_NPM"):
        npm = os.environ["RIFFREADY_NPM"]
    elif not os.path.isdir(npm):
        npm = "/tmp/riffready-vendor/node_modules/@coderline/alphatab/dist"

    parts = {
        "core_js": os.path.join(npm, "alphaTab.core.min.mjs"),
        "worker_js": os.path.join(npm, "alphaTab.worker.min.mjs"),
        "worklet_js": os.path.join(npm, "alphaTab.worklet.min.mjs"),
        "soundfont_sf3": os.path.join(npm, "soundfont", "sonivox.sf3"),
        "font_woff2": os.path.join(npm, "font", "Bravura.woff2"),
    }
    missing = [k for k, p in parts.items() if not os.path.isfile(p)]
    if missing:
        print("Missing vendor files (%s). npm install @coderline/alphatab first." % ", ".join(missing))
        return 2

    sizes = {k: len(read(p)) for k, p in parts.items()}
    sf3_b64_len = len(b64(read(parts["soundfont_sf3"])))
    font_b64_len = len(b64(read(parts["font_woff2"])))
    engine_tab_only = (
        sizes["core_js"]
        + sizes["worker_js"]
        + sizes["worklet_js"]
        + sf3_b64_len
        + 200_000
    )
    engine_with_font = engine_tab_only + font_b64_len
    report = {
        "alphatab_version": "1.9.0",
        "raw_bytes": sizes,
        "base64_payload_bytes": {"soundfont_sf3": sf3_b64_len, "font_woff2": font_b64_len},
        "estimated_single_file_engine_tab_only_html": engine_tab_only,
        "estimated_single_file_engine_with_font_html": engine_with_font,
        "app_budget_bytes": 3_000_000,
        "fits_tab_only_engine_estimate": engine_tab_only <= 3_000_000,
        "fits_full_notation_estimate": engine_with_font <= 3_000_000,
        "license": "MPL-2.0",
    }
    print(json.dumps(report, indent=2))
    if "--write-measurements" in sys.argv:
        out = os.path.join(os.path.dirname(__file__), "MEASUREMENTS.json")
        with open(out, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)
            f.write("\n")
        print("Wrote " + out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())