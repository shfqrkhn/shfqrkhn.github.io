"""One-shot: split v1.4.28 monolith into sources/pennyplanner/scripts/. Run after editing the legacy page."""
from __future__ import annotations
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MONO = os.path.join(ROOT, "sources", "apps", "APPS-FINA-PennyPlanner-v1.4.28.html")
OUT = os.path.join(os.path.dirname(__file__), "scripts")


def main() -> int:
    text = open(MONO, encoding="utf-8").read()
    styles = re.search(r"<style>(.*?)</style>", text, re.S)
    if not styles:
        raise SystemExit("no style block")
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, "legacy-styles.css"), "w", encoding="utf-8", newline="\n").write(
        styles.group(1).replace("\r\n", "\n")
    )
    scripts = re.findall(r"<script(?:\s[^>]*)?>(.*?)</script>", text, re.S)
    names = ["look.js", "app-bundle.js", "categories.json", "content-meta.json", "content-meta-boot.js", "retire-boot.js"]
    if len(scripts) != len(names):
        raise SystemExit("unexpected script count %d" % len(scripts))
    for name, body in zip(names, scripts):
        path = os.path.join(OUT, name)
        open(path, "w", encoding="utf-8", newline="\n").write(body.replace("\r\n", "\n"))
    body_m = re.search(r"</style>\s*(.*?)<script", text, re.S)
    if body_m:
        open(os.path.join(OUT, "body-inner.html"), "w", encoding="utf-8", newline="\n").write(
            body_m.group(1).replace("\r\n", "\n")
        )
    print("Wrote", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())