"""Prove CI shell steps use pipefail when a pipeline must surface the left command exit code."""
import os
import shutil
import subprocess
import sys

def find_bash():
    # Windows System32/bash.exe is a WSL launcher and may have no distro.
    if os.name == "nt" and shutil.which("git"):
        # git.exe can sit at <root>/cmd, /bin or /ucrt64/bin, so walk up to <root>.
        root = os.path.dirname(shutil.which("git"))
        for _ in range(3):
            root = os.path.dirname(root)
            candidate = os.path.join(root, "bin", "bash.exe")
            if os.path.isfile(candidate):
                return candidate
    return "bash"


def bash(cmd):
    return subprocess.run([find_bash(), "--noprofile", "--norc", "-c", cmd, "ci-probe", sys.executable], capture_output=True, text=True)


def main():
    # Without pipefail, tee can hide a failing upstream command.
    r = bash("set +o pipefail; false | tee /dev/null")
    if r.returncode != 0:
        print("unexpected: default shell without pipefail should exit 0 here")
        return 1
    r = bash("set -o pipefail; false | tee /dev/null")
    if r.returncode != 1:
        print("FAIL: pipefail must propagate exit code through tee")
        return 1
    # Simulate protected-path step shape.
    r = bash(
        "set -euo pipefail; "
        "log=$(mktemp); trap 'rm -f \"$log\"' EXIT; "
        "\"$1\" -c 'import sys; sys.exit(1)' | tee \"$log\"; "
        "grep -q OWNER_NOTICE \"$log\" || true"
    )
    if r.returncode != 1:
        print("FAIL: protected-path style step must fail when the python command fails")
        return 1
    # Deploy workflow: cache key covers site inputs; gitleaks is verified before extraction.
    deploy = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".github", "workflows", "deploy.yml")
    with open(deploy, encoding="utf-8") as fh:
        text = fh.read()
    key_lines = [line for line in text.splitlines() if "omnevum-site-" in line and "hashFiles(" in line]
    if len(key_lines) != 1:
        print("FAIL: expected exactly one site cache key line in deploy.yml")
        return 1
    for pattern in ("'site/content/**'", "'site/robots.txt'"):
        if pattern not in key_lines[0]:
            print("FAIL: site cache key hashFiles must include %s" % pattern)
            return 1
    lines = text.splitlines()
    start = next((i for i, line in enumerate(lines) if line.strip() == "- name: Install gitleaks"), None)
    if start is None:
        print("FAIL: deploy.yml has no 'Install gitleaks' step")
        return 1
    end = next((i for i in range(start + 1, len(lines)) if lines[i].lstrip().startswith("- ")), len(lines))
    step = "\n".join(lines[start:end])
    if "sha256sum -c" not in step:
        print("FAIL: gitleaks install must verify the archive with sha256sum -c")
        return 1
    if "| tar" in step:
        print("FAIL: gitleaks install must not pipe curl straight into tar")
        return 1
    # SHA-256 of gitleaks_8.21.2_linux_x64.tar.gz from the official v8.21.2 checksums file.
    if "5bc41815076e6ed6ef8fbecc9d9b75bcae31f39029ceb55da08086315316e3ba" not in step:
        print("FAIL: gitleaks install must pin the official v8.21.2 linux_x64 SHA-256")
        return 1
    # A hung built-page module must be named and stopped before the job limit does it silently.
    start = next((i for i, line in enumerate(lines) if line.strip().startswith("- name: Built-page tests")), None)
    if start is None:
        print("FAIL: deploy.yml has no 'Built-page tests' step")
        return 1
    end = next((i for i in range(start + 1, len(lines)) if lines[i].lstrip().startswith("- ")), len(lines))
    step = "\n".join(lines[start:end])
    if 'timeout --kill-after=10 180 python -m unittest "builder.$module"' not in step:
        print("FAIL: each built-page test module needs its own timeout")
        return 1
    print("OK ci shell pipefail")
    return 0


if __name__ == "__main__":
    sys.exit(main())