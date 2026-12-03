"""Survey P-D: static guards on user-import paths (hostile input contract).

Ensures storage apps ship a schema or version gate and JSON.parse inside try on import handlers.
Does not run browsers; pattern scan on live and archived sources only."""
from __future__ import annotations

import re
import sys
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
APPS = HOME / "sources" / "apps"
errors: list[str] = []

IMPORT_MARKERS = re.compile(
    r"(importData|commitImport|parseImport|validateImportShape|FileReader|showOpenFilePicker)",
    re.I,
)
VERSION_GATE = re.compile(
    r"(schemaVersion|dataVersion|exportVersion|wrong.version|from a different version)",
    re.I,
)
TRY_PARSE = re.compile(r"try\s*\{[^}]*JSON\.parse", re.S)


def scan(path: Path) -> None:
    text = path.read_text(encoding="utf-8", errors="replace")
    if not IMPORT_MARKERS.search(text):
        return
    rel = path.relative_to(HOME).as_posix()
    if not VERSION_GATE.search(text):
        errors.append(f"{rel}: import surface without a version or schema gate")
    if "JSON.parse" in text and not TRY_PARSE.search(text):
        errors.append(f"{rel}: JSON.parse on import without a nearby try block")


for html in sorted(APPS.glob("*.html")):
    scan(html)

if errors:
    print("import guard patterns: FAIL")
    for e in errors:
        print("  " + e)
    sys.exit(1)
print("import guard patterns: OK (%d apps scanned)" % len(list(APPS.glob("*.html"))))
sys.exit(0)