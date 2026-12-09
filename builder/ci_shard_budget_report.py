"""Agent rule 7: print elapsed minutes vs configured budget; warn above 80%."""
import argparse
import json
import os
import sys

OM = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.join(OM, "ci_shard_budgets.json")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", required=True)
    ap.add_argument("--start-epoch", type=int, required=True, help="UNIX seconds at job start")
    args = ap.parse_args()
    if not os.path.isfile(CFG):
        print("WARN ci budget: missing ci_shard_budgets.json")
        return 0
    data = json.load(open(CFG, encoding="utf-8"))
    jobs = data.get("jobs") or {}
    budget_min = jobs.get(args.job)
    if budget_min is None:
        print("WARN ci budget: no budget for job %s" % args.job)
        return 0
    import time

    elapsed_min = max(0, time.time() - args.start_epoch) / 60.0
    ratio = elapsed_min / budget_min if budget_min else 0
    line = "ci budget %s: %.1f / %d min (%.0f%%)" % (args.job, elapsed_min, budget_min, ratio * 100)
    print(line)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as out:
            out.write("\n## CI shard timing (rule 7)\n\n- %s\n" % line)
    warn_ratio = float(data.get("warn_ratio", 0.8))
    if ratio > warn_ratio:
        print("WARN rule 7: %s over %.0f%% of time budget" % (args.job, warn_ratio * 100))
    return 0


if __name__ == "__main__":
    sys.exit(main())