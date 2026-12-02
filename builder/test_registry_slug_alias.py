"""Slug changes must list the old kind/slug in aliases even when other aliases exist (bug hunt MED 16)."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "site", "scripts"))
import check_registry_hub as hub  # noqa: E402


def main():
    bad = []
    bp = {"slug": "old-name", "kind": "apps", "id": "demo"}
    ok = hub.old_slug_alias_message(bp, {"slug": "new-name", "kind": "apps", "id": "demo", "aliases": ["apps/old-name"]})
    if ok:
        bad.append("old slug in aliases must pass")
    miss = hub.old_slug_alias_message(
        bp,
        {"slug": "new-name", "kind": "apps", "id": "demo", "aliases": ["apps/something-else"]},
    )
    if not miss or "old-name" not in miss:
        bad.append("slug change with unrelated aliases must fail")
    if bad:
        print("\n".join("FAIL " + b for b in bad))
        return 1
    print("OK registry slug alias migration")
    return 0


if __name__ == "__main__":
    sys.exit(main())