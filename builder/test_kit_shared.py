"""A stylesheet block that two or more source pages share lives once in sources/kit/ (/* @@KIT-CSS:<Name>@@ */), not as copies."""
import collections, glob, os, re, sys
from paths import V

BLOCK = re.compile(rb"/\* OMNEVUM KIT:BEGIN \*/.*?/\* OMNEVUM KIT:END \*/", re.S)

seen = collections.defaultdict(list)
for f in sorted(glob.glob(os.path.join(V, "**", "*.html"), recursive=True)):
    with open(f, "rb") as h:
        for block in BLOCK.findall(h.read().replace(b"\r\n", b"\n")):
            seen[block].append(os.path.basename(f))
copies = [names for names in seen.values() if len(names) > 1]
if copies:
    print("test_kit_shared: FAIL", "; ".join("%d pages share one inline block, e.g. %s" % (len(n), n[0]) for n in copies))
    sys.exit(1)
print("test_kit_shared: OK")
