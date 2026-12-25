"""Mechanical sanitization gate: forbidden tracked files and sensitive URL query shapes.
Standard library only. Run from anywhere: python site/scripts/check_secrets.py [--root <folder>]

This gate does not load the private name list (that runs in check_privacy.py when PRIVACY_NAMES is set). A green result here is not proof the name list ran;
see docs/PRIVACY.md. Personal-data patterns and credentials in file bodies are handled by
check_privacy.py in the build (sources, generated output, and staged root files).
"""
import gzip
import zlib
import os
import re
import subprocess
import sys

HOME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if "--root" in sys.argv:
    i = sys.argv.index("--root") + 1
    if i >= len(sys.argv) or sys.argv[i].startswith("--"):
        print("usage: check_secrets.py [--root <folder>]"); sys.exit(2)
    ROOT = os.path.abspath(sys.argv[i])
else:
    ROOT = HOME

FORBIDDEN_TRACKED = re.compile(
    r"(?:^|/)(?:converge/private-skip\.txt|converge/receipts/(?!\.gitkeep$).+)"
    r"|handover"
    r"|(?:^|/)\.env(?:\.[A-Za-z0-9._-]+)?$"
    r"|(?:^|/)[^/]+\.(?:pem|key|p12|pfx)$"
    r"|(?:^|/)(?:credentials|secrets)\.json$"
    r"|(?:^|/)[^/]+\.(?:sourcemap|map)$",
    re.I,
)
SENSITIVE_QUERY = re.compile(
    r'(?:\?|&)(?:prompt|score|api[_-]?key|token|budget|secret)=[^"\'\s&<>#]+',
    re.I,
)
CONN_STRING = re.compile(
    r"(?:mongodb(?:\+srv)?|postgres(?:ql)?|mysql|redis|amqp):\/\/[^\s\"'<>]+:[^\s\"'<>]+@",
    re.I,
)
DOTENV_ASSIGN = re.compile(
    r"(?m)^(?:export\s+)?(?:[A-Z][A-Z0-9_]*(?:_KEY|_SECRET|_TOKEN|_PASSWORD)|(?:API|PRIVATE)_KEY)\s*=\s*(?![\w.]+\()(?![\w.]+\[)[^\s#;]{8,}\s*$",
)
URL = re.compile(r'https?://[^\s"\'<>]+', re.I)
SKIP_DIRS = {".git", "__pycache__", "node_modules"}
SKIP_REL_SEGMENTS = (
    "nesteggninja/src/bundle/",
    "sources/nesteggninja/src/bundle/",
)
TEXT_EXT = {
    ".gz",
    ".html", ".js", ".json", ".md", ".txt", ".py", ".css", ".xml", ".yml", ".yaml", ".toml", ".sh", ".svg",
}


def tracked_files():
    try:
        r = subprocess.run(
            ["git", "ls-files", "-z"],
            cwd=ROOT,
            capture_output=True,
            check=False,
        )
    except OSError:
        return []
    if r.returncode != 0:
        return []
    return [p.decode("utf-8", errors="replace") for p in r.stdout.split(b"\0") if p]


def walk_text_files():
    for dp, dn, fn in os.walk(ROOT):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        for f in fn:
            if f.endswith(".pyc"):
                continue
            ext = os.path.splitext(f)[1].lower()
            if ext in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".woff", ".woff2", ".ico", ".wasm"}:
                continue
            yield os.path.join(dp, f)


def skip_body_scan(rel):
    rel = rel.replace("\\", "/")
    if rel.endswith("builder/selftest.py"):
        return True
    return any(s in rel for s in SKIP_REL_SEGMENTS)


def body_problems(text, rel):
    out = []
    if skip_body_scan(rel):
        return out
    ext = os.path.splitext(rel)[1].lower()
    if ext and ext not in TEXT_EXT and ext not in ("",):
        return out
    for m in CONN_STRING.finditer(text):
        out.append("%s: body carries a credential-bearing connection URI" % rel)
    for m in DOTENV_ASSIGN.finditer(text):
        line = m.group(0).strip()
        if "omnevum_selftest_" in line.lower():
            continue
        out.append("%s: body looks like a secret env assignment %r" % (rel, line[:48]))
    return out


def main():
    problems = []
    for rel in tracked_files():
        rel = rel.replace("\\", "/")
        if FORBIDDEN_TRACKED.search(rel):
            problems.append("forbidden tracked file: %s (local-only or private material must not be committed)" % rel)
    for path in walk_text_files():
        rel = os.path.relpath(path, ROOT).replace("\\", "/")
        if skip_body_scan(rel):
            continue
        if FORBIDDEN_TRACKED.search(rel):
            problems.append(
                "forbidden path or file name: %s (local-only or private material must not be committed)" % rel
            )
        try:
            raw = open(path, "rb").read()
        except OSError:
            continue
        if raw[:2] == bytes([31, 139]):  # gzip: scan what it holds
            try:
                raw = gzip.decompress(raw)
            except (OSError, EOFError, zlib.error):
                problems.append("%s: a gzip file that cannot be unpacked cannot be checked" % rel)
                continue
        text = raw.decode("utf-8", errors="replace")
        for um in URL.finditer(text):
            u = um.group(0)
            if SENSITIVE_QUERY.search(u):
                problems.append("%s: URL carries a private query field %r" % (rel, u[:80]))
        problems.extend(body_problems(text, rel))
    if problems:
        print("\n".join("FAIL " + x for x in problems[:40]))
        print("secrets gate: %d problem(s)" % len(problems))
        return 1
    mode = "tracked files + URL queries"
    print("secrets gate: OK (%s; pattern-only)" % mode)
    return 0


if __name__ == "__main__":
    sys.exit(main())