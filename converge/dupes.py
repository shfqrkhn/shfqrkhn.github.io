"""Read-only report of code that several page sources repeat (CR-24-3 step 1).

Usage (repository root): python converge/dupes.py [--near] [--min BYTES] [--window TOKENS]
  default  exact inline <script>/<style> blocks of --min bytes or more (default 512) shared by two or more pages
  --near   drifted clones: runs of --window (default 60) normalised JS/CSS tokens (names, numbers and strings blanked)
           that two pages share; one row per page pair, largest first, top 40 only. Windows found in more than 8 pages
           are left out as boilerplate. Catches forks that differ only in names or values.
Reads authored sources as they are: code behind a build marker (@@NAME@@, KIT-CSS, KD-ENGINE) is already shared, so it is
not counted. Writes nothing, installs nothing, always exits 0.
"""
import argparse
import collections
import glob
import hashlib
import itertools
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
ap.add_argument("--near", action="store_true")
ap.add_argument("--min", type=int, default=512)
ap.add_argument("--window", type=int, default=60)
a = ap.parse_args()

reg = json.load(open(os.path.join(ROOT, "builder", "registry.json"), encoding="utf-8"))
pages = reg["pages"] if isinstance(reg, dict) else reg
BLOCK = re.compile(rb"<(script|style)\b[^>]*>(.*?)</\1>", re.S | re.I)
# Comments come first and are dropped; '...' and "..." stop at a line end, so an apostrophe in prose cannot swallow code.
# Regex literals are not parsed (a quote inside one may still cut a window short). CSS names keep their dashes.
TOKEN = re.compile(r"""\s*(?:(/\*.*?\*/|//[^\n]*)|("(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`)|(\d[\w.]*)|([A-Za-z_$][\w$]*(?:-[A-Za-z_$][\w$]*)*)|(\S))""", re.S)


def blocks():
    """Yield (page label, kind, body bytes) for every inline block of every registered page source."""
    for p in pages:
        src = p.get("source")
        if not src or "*" in src and not src.endswith(".html"):
            continue
        label = "%s/%s" % (p.get("kind", "?"), p.get("slug", p.get("id", "?")))
        for f in glob.glob(os.path.join(ROOT, "sources", src.replace("/", os.sep))):
            for m in BLOCK.finditer(open(f, "rb").read().replace(b"\r\n", b"\n")):
                yield label, m.group(1).decode().lower(), m.group(2)


def norm_tokens(text):
    """Token stream with every string S, number N and name I, so renamed or re-valued forks still match."""
    out = []
    for c, s, n, name, other in TOKEN.findall(text):
        if not c:
            out.append("S" if s else "N" if n else "I" if name else other)
    return out


if not a.near:
    groups = collections.defaultdict(set)
    for label, kind, body in blocks():
        if len(body) >= a.min:
            groups[(kind, hashlib.sha256(body).hexdigest()[:10], len(body))].add(label)
    rows = sorted(((k, sorted(v)) for k, v in groups.items() if len(v) > 1), key=lambda r: -r[0][2] * len(r[1]))
    print("%-7s %-10s %8s %6s  pages" % ("block", "hash", "bytes", "copies"))
    for (kind, h, size), v in rows:
        print("%-7s %-10s %8d %6d  %s" % (kind, h, size, len(v), ", ".join(v)))
    if not rows:
        print("no exact block of %d bytes or more is shared by two or more pages" % a.min)
    sys.exit(0)

W = a.window
seen = collections.defaultdict(set)    # window hash -> pages holding it
per_page = collections.Counter()       # page -> windows it has
for label, kind, body in blocks():
    toks = norm_tokens(body.decode("utf-8", "replace"))
    hs = {hashlib.blake2b(" ".join(toks[i:i + W]).encode(), digest_size=8).digest() for i in range(0, max(0, len(toks) - W + 1))}
    for h in hs:
        seen[h].add(label)
    per_page[label] += len(hs)
pairs = collections.Counter()
for h, ps in seen.items():
    if 1 < len(ps) <= 8:               # code in more than 8 pages is framework boilerplate, reported by the exact mode
        for x, y in itertools.combinations(sorted(ps), 2):
            pairs[(x, y)] += 1
print("%7s %6s  %s" % ("shared", "of-min", "page pair (shared %d-token windows; of-min = share of the smaller page)" % W))
for (x, y), n in pairs.most_common(40):
    print("%7d %5.0f%%  %s ~ %s" % (n, 100.0 * n / max(1, min(per_page[x], per_page[y])), x, y))
if not pairs:
    print("no %d-token run is shared by two pages" % W)
sys.exit(0)
