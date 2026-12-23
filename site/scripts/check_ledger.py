"""RepoRadar ledger invariants (O-05). Live counts must match row data; no frozen totals."""
import argparse
import collections
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT = os.path.join(ROOT, "converge", "reporadar-ledger.json")
KNOWN_DISPOSITIONS = frozenset({"reject", "reference", "study", "adapt", "adopt", "unavailable"})
OPTIONAL_ENTRY_KEYS = frozenset({"date", "pin", "recheck"})


def load(path):
    return json.load(open(path, encoding="utf-8"))


def check_led(data, expect_delta=0, baseline_entries=None):
    errors = []
    ents = data.get("entries")
    if not isinstance(ents, list):
        return ["entries: must be a list"]
    ids = [str(e.get("id", "")).strip() for e in ents if isinstance(e, dict)]
    if len(ids) != len(set(ids)):
        dup = [i for i, c in collections.Counter(ids).items() if c > 1]
        errors.append("duplicate ledger ids: %s" % ", ".join(dup[:5]))
    for i, e in enumerate(ents):
        if not isinstance(e, dict):
            errors.append("entry %d: not an object" % i)
            continue
        if not str(e.get("id", "")).strip():
            errors.append("entry %d: missing id" % i)
        disp = e.get("disposition")
        if disp not in KNOWN_DISPOSITIONS:
            errors.append("entry %d (%s): missing or unknown disposition" % (i, e.get("id", "?")))
        extra = set(e) - OPTIONAL_ENTRY_KEYS - {
            "id", "status", "category", "disposition", "evidence", "applies_to", "reason", "limits",
            "readme_bytes", "stars", "license", "pushed", "name", "url", "notes",
        }
        if extra and "id" in e and not str(e["id"]).startswith("_test"):
            pass  # allow extended rows; only strict on disposition and id
    cnt = collections.Counter(e.get("disposition") for e in ents if isinstance(e, dict) and e.get("disposition"))
    header = data.get("counts")
    if not isinstance(header, dict):
        errors.append("counts: missing header object")
    else:
        for k in cnt:
            if k not in KNOWN_DISPOSITIONS:
                errors.append("unknown disposition in rows: %s" % k)
        for k in KNOWN_DISPOSITIONS:
            if header.get(k, 0) != cnt.get(k, 0):
                errors.append(
                    "counts header does not match rows (header %s, derived %s)"
                    % (header, dict(cnt))
                )
                break
    if expect_delta and baseline_entries is not None:
        if len(ents) != baseline_entries + expect_delta:
            errors.append(
                "entry count delta: expected %+d from %d, got %d"
                % (expect_delta, baseline_entries, len(ents))
            )
    return errors


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ledger", default=DEFAULT)
    ap.add_argument("--expect-delta", type=int, default=0)
    ap.add_argument("--baseline-entries", type=int, default=0)
    args = ap.parse_args()
    if not os.path.isfile(args.ledger):
        print("FAIL ledger file missing: %s" % args.ledger)
        return 1
    errs = check_led(load(args.ledger), args.expect_delta, args.baseline_entries or None)
    if errs:
        for e in errs:
            print("FAIL", e)
        return 1
    n = len(load(args.ledger).get("entries", []))
    print("check_ledger: OK (%d entries, counts match header)" % n)
    return 0


if __name__ == "__main__":
    sys.exit(main())