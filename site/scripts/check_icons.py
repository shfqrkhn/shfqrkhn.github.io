"""Fail when hand-built sources still use the superseded Phosphor chrome grid (256 x 256 viewBox).
Run from anywhere: python site/scripts/check_icons.py
Checks sources/apps, sources/method, and sources/engine. Vendored third-party bundles may still mention 256 in path data; the gate matches viewBox only."""
import argparse, os, re, sys

_DEFAULT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PHOS = re.compile(r"viewBox\s*=\s*['\"]0\s+0\s+256\s+256['\"]", re.I)
errors = []
SCAN = (
    ("sources/apps", (".html",)),
    ("sources/method", (".html",)),
    ("sources/engine", (".html", ".js")),
    ("sources/nesteggninja", (".html", ".js")),
)
EXTRA = ("builder/app-starter.html",)


def _scan_file(path, rel):
    try:
        raw = open(path, encoding="utf-8", errors="replace").read()
    except OSError:
        return
    if PHOS.search(raw):
        errors.append(
            "%s: still uses Phosphor chrome (viewBox 0 0 256 256); use Tabler via builder/convert_phosphor_tabler.py or map_phosphor_chrome.json"
            % rel
        )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=_DEFAULT, help="repository root (default: parent of site/)")
    args = ap.parse_args()
    home = os.path.abspath(args.root)
    global errors
    errors = []
    for folder, exts in SCAN:
        base = os.path.join(home, folder)
        if not os.path.isdir(base):
            continue
        for dirpath, _, files in os.walk(base):
            for fn in files:
                if not fn.endswith(exts):
                    continue
                path = os.path.join(dirpath, fn)
                rel = os.path.relpath(path, home).replace(os.sep, "/")
                _scan_file(path, rel)

    for rel in EXTRA:
        path = os.path.join(home, rel.replace("/", os.sep))
        if os.path.isfile(path):
            _scan_file(path, rel)

    if errors:
        print("\n".join(errors))
        sys.exit(1)
    print("check_icons: ok (no Phosphor chrome viewBox in app sources)")


if __name__ == "__main__":
    main()