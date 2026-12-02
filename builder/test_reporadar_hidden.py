#!/usr/bin/env python3
"""RepoRadar catalogue: [hidden] must beat component display rules (course-engine class)."""
from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def main() -> int:
    reg = json.load(open(os.path.join(ROOT, "builder", "registry.json"), encoding="utf-8"))
    row = next((p for p in reg.get("pages", []) if p.get("id") == "repo-radar"), None)
    if not row:
        print("test_reporadar_hidden: SKIP (repo-radar not in registry)")
        return 0
    source = row.get("source")
    if not source:
        print("test_reporadar_hidden: SKIP (no source)")
        return 0
    import glob as globmod

    rel = source.replace("/", os.sep)
    for base in (os.path.join(ROOT, "sources"), ROOT):
        hits = sorted(globmod.glob(os.path.join(base, rel)))
        if hits:
            path = hits[-1]
            break
    else:
        path = os.path.join(ROOT, "sources", rel)
    if not os.path.isfile(path):
        print("test_reporadar_hidden: SKIP (%s missing)" % source)
        return 0
    html = open(path, encoding="utf-8").read()
    if "[hidden]{display:none!important}" not in html:
        print("FAIL reporadar hidden: missing global [hidden]{display:none!important}")
        return 1
    weak = re.findall(r"\[hidden\]\{display:none(?!!)", html)
    if weak:
        print("FAIL reporadar hidden: weak display:none without !important: %s" % len(weak))
        return 1
    toggled = {
        "curatedView",
        "exploreView",
        "libraryView",
        "agentView",
        "evidenceView",
        "listing",
        "more",
        "detailPanel",
        "detailsBackdrop",
    }
    for el_id in sorted(toggled):
        if not re.search(r'id="%s"' % re.escape(el_id), html):
            print("FAIL reporadar hidden: missing toggled id %s" % el_id)
            return 1
    print("test_reporadar_hidden: OK (%d toggled ids, global rule)" % len(toggled))
    return 0


if __name__ == "__main__":
    sys.exit(main())