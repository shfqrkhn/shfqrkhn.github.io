"""Omnevum update: run build gates, SourceSifter refresh, then scouting. Every update includes sourcesifter_refresh.

Usage (repository root): python converge/omnevum_update.py [--skip-build] [--radar-out PATH] [--scout-out PATH]
Reports only; does not commit findings. Needs GITHUB_TOKEN for API limits (never printed)."""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, "builder", "build.py")
SIFTER = os.path.join(ROOT, "converge", "sourcesifter_refresh.py")
SCOUT = os.path.join(ROOT, "converge", "scout_cycle.py")
SIFTER_OUT = os.path.join(ROOT, "converge", "receipts", "sourcesifter-report.md")
SCOUT_OUT = os.path.join(ROOT, "converge", "receipts", "scout-report.md")


def run(label, cmd):
    print("== %s ==" % label, flush=True)
    return subprocess.call(cmd, cwd=ROOT)


def main():
    skip_build = "--skip-build" in sys.argv[1:]
    sifter_out = SIFTER_OUT
    scout_out = SCOUT_OUT
    args = sys.argv[1:]
    if "--radar-out" in args:
        sifter_out = args[args.index("--radar-out") + 1]
    if "--scout-out" in args:
        scout_out = args[args.index("--scout-out") + 1]
    code = 0
    if not skip_build:
        if run("build", [sys.executable, BUILD]) != 0:
            return 1
    if run("sourcesifter", [sys.executable, SIFTER, "--out", sifter_out]) not in (0, 2):
        code = 1
    if run("scout", [sys.executable, SCOUT, "--out", scout_out]) != 0:
        code = 1
    print("Omnevum update finished (reports only; nothing committed).", flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())