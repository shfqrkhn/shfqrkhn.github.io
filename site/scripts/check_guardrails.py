"""Guardrails gate: CI and build checks must not be removed, skipped, or widened without a baseline update.
Baseline: builder/guardrails_baseline.json (CODEOWNERS). Run: python site/scripts/check_guardrails.py"""
import json
import os
import re
import sys

HOME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASELINE = os.path.join(HOME, "builder", "guardrails_baseline.json")
BUILD = os.path.join(HOME, "builder", "build.py")
WF_DIR = os.path.join(HOME, ".github", "workflows")

WRITE_RANK = {"read": 0, "none": 0, "write": 1, "read-all": 0}
USE_PIN = re.compile(r"^\s*uses:\s*(\S+)\s*$", re.M)
USE_UNPINNED = re.compile(r"@[vV]\d")
SHA_PIN = re.compile(r"@[0-9a-f]{40}\b", re.I)
GATE_STEP = re.compile(r"(builder/build\.py|check_[a-z_]+\.py|selftest\.py|gitleaks detect)", re.I)


def load_baseline():
    if not os.path.isfile(BASELINE):
        return None, ["missing baseline file: builder/guardrails_baseline.json"]
    raw = open(BASELINE, encoding="utf-8").read()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        return None, ["baseline JSON invalid: %s" % e]
    problems = []
    for key in ("version", "build_gates", "required_ci_commands", "workflow_permissions_ceiling"):
        if key not in data:
            problems.append("baseline missing key %r" % key)
    return data, problems


def build_gates_from_source():
    text = open(BUILD, encoding="utf-8").read()
    m = re.search(r"_POST_BUILD_FULL\s*=\s*\((.*?)\)", text, re.S)
    if not m:
        m = re.search(r"for _chk in \(([^)]+)\)", text)
    if not m:
        return None, "cannot find gate list in builder/build.py"
    inner = m.group(1)
    gates = [x.strip().strip('"').strip("'") for x in inner.split(",") if x.strip()]
    return gates, None


def check_build_gates(baseline, problems):
    gates, err = build_gates_from_source()
    if err:
        problems.append(err)
        return
    missing = [g for g in baseline["build_gates"] if g not in gates]
    if missing:
        problems.append("build.py gate list dropped: %s" % ", ".join(missing))
    if "check_guardrails.py" not in gates:
        problems.append("check_guardrails.py must stay wired in builder/build.py")


def parse_permissions(block):
    perms = {}
    if not block:
        return perms
    for line in block.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        perms[k.strip()] = v.strip()
    return perms


def permission_widen(before, after):
    bad = []
    for k, v in after.items():
        if k not in before:
            bad.append("%s:%s (new permission)" % (k, v))
        elif WRITE_RANK.get(v, 0) > WRITE_RANK.get(before[k], 0):
            bad.append("%s widened from %s to %s" % (k, before[k], v))
    return bad


def check_workflow(path, rel, baseline_entry, problems):
    text = open(path, encoding="utf-8").read()
    if "pull_request_target" in text.split("on:", 1)[0] if "on:" in text else text[:500]:
        problems.append("%s: forbidden trigger pull_request_target" % rel)
    if re.search(r"\bon:\s*[\s\S]*pull_request_target", text):
        problems.append("%s: uses pull_request_target" % rel)
    for m in USE_PIN.finditer(text):
        use = m.group(1)
        if USE_UNPINNED.search(use) or not SHA_PIN.search(use):
            problems.append("%s: action not pinned by commit SHA: %s" % (rel, use))
    for m in re.finditer(r"(?ms)^\s{2,6}(\w[\w-]*):\s*\n((?:\s{4,8}.+\n)*)", text):
        block = m.group(2)
        if "continue-on-error: true" in block and GATE_STEP.search(block):
            problems.append("%s job %s: continue-on-error on a gate step" % (rel, m.group(1)))
        if re.search(r"if:\s*false", block) and GATE_STEP.search(block):
            problems.append("%s job %s: if:false on a gate step" % (rel, m.group(1)))
    wf_perms = ""
    m = re.search(r"(?m)^permissions:\s*\n((?:\s+.+\n)*)", text)
    if m:
        wf_perms = parse_permissions(m.group(1))
    ceiling = baseline_entry.get("workflow", {})
    bad = permission_widen(ceiling, wf_perms)
    for b in bad:
        problems.append("%s workflow permissions: %s" % (rel, b))
    for jm in re.finditer(r"(?m)^  (\w[\w-]*):\s*\n", text):
        job = jm.group(1)
        key = "job:" + job
        if key not in baseline_entry:
            continue
        start = jm.end()
        sub = text[start : text.find("\n  ", start)]
        jm2 = re.search(r"(?m)^    permissions:\s*\n((?:\s{6,8}.+\n)*)", sub)
        if not jm2:
            continue
        job_perms = parse_permissions(jm2.group(1))
        bad = permission_widen(baseline_entry[key], job_perms)
        for b in bad:
            problems.append("%s job %s permissions: %s" % (rel, job, b))


ISSUES_PERM = re.compile(r"(?m)^\s*issues\s*:", re.I)
GH_ISSUE = re.compile(r"\bgh\s+issue\b", re.I)


def check_no_issues_workflows(problems):
    """O-08: Issues are off; workflows must not request issues scope or call gh issue."""
    wdir = os.path.join(HOME, ".github", "workflows")
    if not os.path.isdir(wdir):
        return
    for name in sorted(os.listdir(wdir)):
        if not name.endswith((".yml", ".yaml")):
            continue
        rel = ".github/workflows/" + name
        text = open(os.path.join(wdir, name), encoding="utf-8").read()
        if ISSUES_PERM.search(text):
            problems.append("%s: O-08 forbids issues permission (Issues is off)" % rel)
        if GH_ISSUE.search(text):
            problems.append("%s: O-08 forbids gh issue calls (use the run summary)" % rel)


def check_deploy_commands(baseline, problems):
    deploy = os.path.join(WF_DIR, "deploy.yml")
    if not os.path.isfile(deploy):
        problems.append("missing deploy.yml")
        return
    text = open(deploy, encoding="utf-8").read()
    for cmd in baseline["required_ci_commands"]:
        if cmd not in text:
            problems.append("deploy.yml missing required command: %s" % cmd)


def main():
    baseline, bprob = load_baseline()
    problems = list(bprob)
    if not baseline:
        print("\n".join("FAIL " + p for p in problems))
        return 1
    check_build_gates(baseline, problems)
    check_no_issues_workflows(problems)
    check_deploy_commands(baseline, problems)
    for rel, entry in baseline["workflow_permissions_ceiling"].items():
        path = os.path.join(HOME, rel.replace("/", os.sep))
        if os.path.isfile(path):
            check_workflow(path, rel, entry, problems)
        elif rel.startswith(".github/workflows/"):
            problems.append("baseline names missing workflow: %s" % rel)
    if problems:
        print("\n".join("FAIL " + p for p in problems))
        print("guardrails gate: %d problem(s)" % len(problems))
        return 1
    print("guardrails gate: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())