"""site/scripts/rebuild/demo-mode.js must match sources/engine/demo-mode.js after rebuild_assets.emit."""
import hashlib
import os
import sys

OM = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(OM, "..")
SYS, ENG = (
    os.path.join(ROOT, "site", "scripts", "rebuild", "demo-mode.js"),
    os.path.join(ROOT, "sources", "engine", "demo-mode.js"),
)


def norm_sha(path):
    b = open(path, "rb").read().replace(b"\r\n", b"\n")
    return hashlib.sha256(b).hexdigest()


def main():
    if not os.path.isfile(ENG):
        print("FAIL missing sources/engine/demo-mode.js")
        sys.exit(1)
    if not os.path.isfile(SYS):
        print("FAIL missing built demo-mode.js (run build)")
        sys.exit(1)
    if norm_sha(SYS) != norm_sha(ENG):
        print("FAIL demo-mode.js out of sync with sources/engine/demo-mode.js")
        sys.exit(1)
    print("test_demo_mode_sync: OK")


if __name__ == "__main__":
    main()