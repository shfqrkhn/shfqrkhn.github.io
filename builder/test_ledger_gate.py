"""Planted-defect tests for site/scripts/check_ledger.py (G-05)."""
import collections
import json
import os
import subprocess
import sys
import tempfile

OM = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(OM)
CHK = os.path.join(ROOT, "site", "scripts", "check_ledger.py")
BASE = os.path.join(ROOT, "converge", "reporadar-ledger.json")


def run_led(path, extra=None):
    cmd = [sys.executable, "-B", CHK, "--ledger", path]
    if extra:
        cmd.extend(extra)
    return subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)


def main():
    bad = []
    data = json.load(open(BASE, encoding="utf-8"))
    with tempfile.TemporaryDirectory() as t:
        good = os.path.join(t, "good.json")
        synced = json.loads(json.dumps(data))
        for k, v in dict(collections.Counter(e["disposition"] for e in synced["entries"])).items():
            synced["counts"][k] = v
        json.dump(synced, open(good, "w", encoding="utf-8"), indent=1)
        if run_led(good).returncode != 0:
            bad.append("synthetic synced ledger must pass")

        dup = json.loads(json.dumps(data))
        dup["entries"] = dup["entries"] + [dup["entries"][0]]
        p = os.path.join(t, "dup.json")
        json.dump(dup, open(p, "w", encoding="utf-8"))
        if run_led(p).returncode == 0:
            bad.append("duplicate id must fail")

        stale = json.loads(json.dumps(data))
        stale["counts"]["reference"] = stale["counts"].get("reference", 0) - 1
        p = os.path.join(t, "stale.json")
        json.dump(stale, open(p, "w", encoding="utf-8"))
        if run_led(p).returncode == 0:
            bad.append("stale header count must fail")

        nodisp = json.loads(json.dumps(data))
        nodisp["entries"][0] = dict(nodisp["entries"][0])
        nodisp["entries"][0]["disposition"] = "bogus"
        p = os.path.join(t, "nodisp.json")
        json.dump(nodisp, open(p, "w", encoding="utf-8"))
        if run_led(p).returncode == 0:
            bad.append("missing disposition must fail")

        extra = json.loads(json.dumps(data))
        extra["entries"].append({"id": "extra/row-without-disposition"})
        p = os.path.join(t, "extra.json")
        json.dump(extra, open(p, "w", encoding="utf-8"))
        if run_led(p).returncode == 0:
            bad.append("unauthorised row must fail")

        n0 = len(data["entries"])
        delta = json.loads(json.dumps(data))
        p = os.path.join(t, "delta.json")
        json.dump(delta, open(p, "w", encoding="utf-8"))
        if run_led(p, ["--expect-delta", "2", "--baseline-entries", str(n0)]).returncode == 0:
            bad.append("wrong expect-delta must fail")

    if bad:
        print("\n".join("FAIL " + x for x in bad))
        return 1
    print("OK test_ledger_gate")
    return 0


if __name__ == "__main__":
    sys.exit(main())