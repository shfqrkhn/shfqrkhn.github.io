"""Run a selftest shard in CI with a wall-clock budget and a clear timeout exit (not a silent cancel)."""
import os
import subprocess
import sys

OM = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.dirname(OM)


def main():
    shard = os.environ.get("OMNEVUM_SELFTEST_SHARD", "")
    shards = os.environ.get("OMNEVUM_SELFTEST_SHARDS", "4")
    budget = int(os.environ.get("OMNEVUM_SELFTEST_MAX_SEC", "1200") or "1200")
    cmd = [
        sys.executable,
        "-B",
        os.path.join(OM, "selftest.py"),
        "--no-playwright",
        "--ci-skip-gate-pass",
        "--shard",
        str(shard),
        "--shards",
        str(shards),
    ]
    env = {
        **os.environ,
        "OMNEVUM_SELFTEST_MAX_SEC": str(budget),
        "OMNEVUM_CI_SITE_ARTIFACT": "1",
        "PYTHONUNBUFFERED": "1",
    }
    label = "shard %s/%s" % (shard, shards)
    try:
        proc = subprocess.run(cmd, cwd=HOME, env=env, timeout=budget)
    except subprocess.TimeoutExpired:
        print(
            "FAIL selftest %s exceeded %ss wall budget before GitHub step timeout; see job log for last PASS line"
            % (label, budget)
        )
        sys.exit(124)
    if proc.returncode == 124:
        print("FAIL selftest %s hit internal subprocess timeout" % label)
    sys.exit(proc.returncode)


if __name__ == "__main__":
    main()