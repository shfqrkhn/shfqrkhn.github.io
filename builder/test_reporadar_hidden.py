#!/usr/bin/env python3
"""RepoRadar catalogue: [hidden] must beat component display rules (course-engine class)."""
from __future__ import annotations

import glob
import json
import os
import re
import sys

OM = os.environ.get("OMNEVUM_BUILDER") or os.path.dirname(os.path.abspath(__file__))
if OM not in sys.path:
    sys.path.insert(0, OM)
from paths import V  # noqa: E402


def main() -> int:
    reg_path = os.path.join(OM, "registry.json")
    if not os.path.isfile(reg_path):
        print("test_reporadar_hidden: SKIP (no registry)")
        return 0
    reg = json.load(open(reg_path, encoding="utf-8"))
    row = next(
        (p for p in reg.get("pages", []) if p.get("id") in ("repo-radar", "sourcesifter-github-catalogue")),
        None,
    )
    if not row:
        print("test_reporadar_hidden: SKIP (catalogue app not in registry)")
        return 0
    source = row.get("source")
    if not source:
        print("test_reporadar_hidden: SKIP (no source)")
        return 0
    rel = source.replace("/", os.sep)
    hits = sorted(glob.glob(os.path.join(V, rel)))
    if not hits:
        print("test_reporadar_hidden: SKIP (%s missing)" % source)
        return 0
    path = hits[-1]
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