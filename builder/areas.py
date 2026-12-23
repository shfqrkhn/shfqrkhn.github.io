"""Area-to-experience projection (plan: eight navigation areas plus the Radio companion).

A view over builder/registry.json: it creates no page, route or store, and no build step reads it yet.
"""
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIXTURE = HERE / "fixtures" / "areas.json"
AREAS = ("library", "tools", "workspace", "ai", "finance", "fitness", "music", "games")
COMPANION = "radio"


def _unique(pairs):
    keys = [k for k, _ in pairs]
    repeated = sorted(k for k, n in Counter(keys).items() if n > 1)
    if repeated:
        raise ValueError("repeated key: " + ", ".join(repeated))
    return dict(pairs)


def parse(text):
    return json.loads(text, object_pairs_hook=_unique)


def load(path):
    return parse(Path(path).read_text(encoding="utf-8"))


def registry_pages():
    return load(HERE / "registry.json")["pages"]


def path(page):
    return page["kind"] + "/" + page["slug"]


def problems(pages, table):
    """Every reason the projection cannot be trusted; empty when it can."""
    out = []
    ids = [p["id"] for p in pages]
    out += ["duplicate id " + i for i, n in Counter(ids).items() if n > 1]
    live = Counter(path(p) for p in pages)
    out += ["duplicate path " + k for k, n in live.items() if n > 1]
    out += ["alias %s of %s is a live path" % (a, p["id"])
            for p in pages for a in p.get("aliases") or () if a in live]
    primary, also = table["primary"], table["also"]
    known = AREAS + (COMPANION,)
    out += ["no area for " + i for i in ids if i not in primary]
    out += ["unknown id " + i for i in {**primary, **also} if i not in ids]
    out += ["unknown area %s for %s" % (a, i) for i, a in primary.items() if a not in known]
    for i, extra in also.items():
        if len(set(extra)) != len(extra) or primary.get(i) in extra or set(extra) - set(known):
            out.append("bad cross-list for " + i)
    return out


def project(pages, table):
    """area -> ids of active experiences, in registry order. Archived pages stay off the launcher."""
    found = problems(pages, table)
    if found:
        raise ValueError("; ".join(found))
    return {area: [p["id"] for p in pages if not p.get("archived") and table["primary"][p["id"]] == area]
            for area in AREAS + (COMPANION,)}
