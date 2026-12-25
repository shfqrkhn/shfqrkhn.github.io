"""A mode is a page inside its host (plan P3.0): built from a source page, with no registry entry and no home tile.

builder/modes.json maps the mode's address to host, source, title, keys (the old app id, so saved data stays where it
is), kind, topic, blurb and optionally keywords and former_names."""
import glob
import json
import os
import re
from pathlib import Path

try:
    from builder.search_index import KINDS
except ImportError:  # run from build.py, where this folder is the import path
    from search_index import KINDS

TABLE = Path(__file__).with_name("modes.json")
FIELDS = ("host", "source", "title", "keys", "kind", "topic", "blurb")
RESERVED = {"index", *KINDS.values()}  # folders the Library already writes


def load(path=TABLE):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _files(sources, pattern):
    return glob.glob(os.path.join(glob.escape(str(sources)), *pattern.split("/")))


def problems(table, hosts, sources, taken=()):
    out = []
    names = [a.rsplit("/", 1)[-1] for a in list(table) + list(taken)]
    for address, mode in table.items():
        missing = [f for f in FIELDS if not mode.get(f)]
        if missing:
            out.append("%s: missing %s" % (address, ", ".join(missing)))
            continue
        host, name = mode["host"], address.rsplit("/", 1)[-1]
        if host not in hosts:
            out.append("%s: unknown host %s" % (address, host))
        elif address != host + "/" + name or not re.fullmatch(r"[a-z0-9-]+", name):
            out.append("%s: the address is not %s/<name>" % (address, host))
        elif address in taken or (host == "library" and name in RESERVED):
            out.append("%s: collides with a page or folder that is already there" % address)
        elif names.count(name) > 1:  # the worker tells caches apart by this name
            out.append("%s: another page already uses the name %s" % (address, name))
        elif not _files(sources, mode["source"]):
            out.append("%s: no source file matches %s" % (address, mode["source"]))
    return out


def uses(table, path, sources):
    """True when some mode is built from this source file."""
    wanted = os.path.normcase(os.path.abspath(path))
    return any(os.path.normcase(os.path.abspath(f)) == wanted
               for mode in table.values() for f in _files(sources, mode["source"]))


def rows(table):
    """The modes as search entries, shaped like build.py's apps."""
    return [{"title": m["title"], "dir": address, "kind": m["kind"], "former_names": m.get("former_names", []),
             "aliases": [], "blurb": m["blurb"], "keywords": m.get("keywords", ""), "tagline": "",
             "archived": False, "sensitive": False} for address, m in table.items()]


def deepen(body, levels):
    """A framed page reaches the site root with "../../"; add one "../" for each folder a mode sits below that."""
    return body.replace(b'="../../', b'="' + b"../" * levels + b"../../") if levels else body


def home_link(body, label):
    """Point the page's home link at its host instead of the home page."""
    found = re.search(rb'<a\b[^>]*\bid="back-to-hub"[^>]*>', body)
    assert found and b'href="../../"' in found.group(0), "a mode's source needs the home link with id back-to-hub"
    tag = found.group(0).replace(b'href="../../"', b'href="../"')
    text = ("Back to " + label).encode("utf-8")
    tag = re.sub(rb'\b(aria-label|title)="[^"]*"', lambda m: m.group(1) + b'="' + text + b'"', tag)
    return body[:found.start()] + tag + body[found.end():]
