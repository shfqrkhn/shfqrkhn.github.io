"""Compressed bytes per route, and the first-open rule: a page may request its own folder, its parent routes and the
shared root files, never another route's files (another course, a directory). Library only: no build step calls it.

    python builder/route_report.py [site folder]     prints gzip bytes per route
"""
import gzip
import sys
from pathlib import Path
from urllib.parse import urlsplit


def routes(site):
    """Folders (posix, '' for the root) that hold an index.html."""
    site = Path(site)
    return sorted(("" if p.parent == site else p.parent.relative_to(site).as_posix()) for p in site.rglob("index.html"))


def owner(found, rel):
    """The deepest route folder that holds the site-relative path `rel`."""
    best = ""
    for r in found:
        if r and (rel == r or rel.startswith(r + "/")) and len(r) > len(best):
            best = r
    return best


def foreign(site, route, urls):
    """The urls a first open of `route` should not have requested."""
    found, bad = routes(site), []
    for u in urls:
        rel = urlsplit(u).path.strip("/")
        o = owner(found, rel)
        if o in ("", route) or route.startswith(o + "/"):
            continue
        bad.append(u)
    return bad


def course_routes(site):
    return [r for r in routes(site) if r.startswith("courses/") and r.count("/") == 1]


def report(site):
    """[(route, gzip bytes of every file that route holds directly)], by route."""
    site, found, sizes = Path(site), None, {}
    found = routes(site)
    for f in sorted(p for p in site.rglob("*") if p.is_file()):
        rel = f.relative_to(site).as_posix()
        o = owner(found, rel)
        sizes[o] = sizes.get(o, 0) + len(gzip.compress(f.read_bytes(), 9, mtime=0))
    return sorted(sizes.items())


def main(argv):
    site = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parents[1] / "site"
    rows = report(site)
    for route, n in rows:
        print("%9d  /%s" % (n, route + "/" if route else ""))
    print("%9d  total" % sum(n for _, n in rows))


if __name__ == "__main__":
    main(sys.argv)
