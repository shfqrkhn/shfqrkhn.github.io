"""Rule gate (proposed): one home per rule, every reference resolves, every gate named exists.

Standard library only. Run from the repository root: python site/scripts/check_rules.py
  - a rule ID (P-01, M-05, V-03 ...) is defined in exactly one row of docs/FRAMEWORK.md or docs/PRIVACY.md
  - each rule row has a non-empty "Enforced by" cell
  - every rule ID cited anywhere in the docs, AGENTS.md or the PR template is defined
  - every check_*.py, test_*.py or *.yml named in an "Enforced by" cell exists, unless the cell marks it
    "(proposed)" or names the open PR that adds it ("(#23)")
Errors fail the check."""
import os, re, sys

HOME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if len(sys.argv) > 2 and sys.argv[1] == "--root":
    HOME = os.path.abspath(sys.argv[2])
HOMES = ["docs/FRAMEWORK.md", "docs/PRIVACY.md"]
CITERS = ["AGENTS.md", "README.md", "CONTRIBUTING.md", "SECURITY.md", ".github/pull_request_template.md"]
ID = re.compile(r"\b([FPNSTBGRMDOXWV])-(\d{2})\b")
ROW = re.compile(r"^\|\s*([FPNSTBGRMDOXWV]-\d{2})\s*\|(.*)\|\s*$")
TOOL = re.compile(r"`?([\w./-]*?(?:check_\w+|test_\w+|selftest|build|ship|publish|archive|rename)\.py|[\w-]+\.yml)`?")
errors, defined = [], {}


def read(rel):
    p = os.path.join(HOME, rel)
    return open(p, encoding="utf-8").read() if os.path.isfile(p) else None


def exists(name):
    base = os.path.basename(name)
    for d in ("site/scripts", "builder", "converge", ".github/workflows", ".github", "."):
        if os.path.isfile(os.path.join(HOME, d, base)):
            return True
    return False


for rel in HOMES:
    text = read(rel)
    if text is None:
        errors.append("%s: missing" % rel)
        continue
    for n, line in enumerate(text.split("\n"), 1):
        m = ROW.match(line)
        if not m:
            continue
        rid, cells = m.group(1), [c.strip() for c in m.group(2).split("|")]
        if rid in defined:
            errors.append("%s:%d: %s is already defined at %s (one home per rule)" % (rel, n, rid, defined[rid]))
        defined[rid] = "%s:%d" % (rel, n)
        enforced = cells[-1] if len(cells) >= 2 else ""
        if not enforced:
            errors.append("%s:%d: %s has no 'Enforced by' cell" % (rel, n, rid))
        for part in re.split(r"[;,]", enforced):
            if "(proposed" in part or re.search(r"\(#\d+", part):
                continue
            for t in TOOL.findall(part):
                if not exists(t):
                    errors.append("%s:%d: %s names %s, which does not exist (mark it proposed or fix the name)" % (rel, n, rid, t))

cited = 0
for rel in HOMES + CITERS + ["docs/HOWTO.md", "docs/STAGE0-OWNER.md", "docs/STAGE0-ROLLBACK.md", "docs/STAGE0-BASELINE.md", "docs/BACKLOG.md", "converge/RADAR.md"]:
    text = read(rel)
    if text is None:
        continue
    for n, line in enumerate(text.split("\n"), 1):
        for m in ID.finditer(line):
            rid = m.group(0)
            if rid.startswith(("CR-", "AC-")):
                continue
            cited += 1
            if rid not in defined:
                errors.append("%s:%d: cites %s, which no rule defines" % (rel, n, rid))

if errors:
    print("rules gate: %d problem(s)" % len(errors))
    for e in errors[:60]:
        print("  FAIL " + e)
    sys.exit(1)
print("rules gate: OK (%d rules, %d citations)" % (len(defined), cited))
