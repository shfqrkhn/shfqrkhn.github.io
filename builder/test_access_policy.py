"""Planted checks for check_access_policy.py (agent rule 11)."""
import os
import sys

OM = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(OM, "..", "site", "scripts"))
import check_access_policy as cap  # noqa: E402


def main():
    bad = []
    if not cap.line_requires_auth("Users must log in to sync."):
        bad.append("required login line not detected")
    if cap.line_requires_auth("Optional API key; works fully without."):
        bad.append("optional key line treated as required")
    if cap.line_requires_auth("Bring your own key for cloud providers."):
        bad.append("BYOK line treated as required")
    if cap.line_requires_auth("No login required for offline use."):
        bad.append("no login required line treated as required")
    if cap.line_requires_auth(
        "This file includes no required course files, remote services or login."
    ):
        bad.append("negated login list treated as required")
    if bad:
        print("\n".join("FAIL " + b for b in bad))
        return 1
    print("OK access policy rule 11")
    return 0


if __name__ == "__main__":
    sys.exit(main())