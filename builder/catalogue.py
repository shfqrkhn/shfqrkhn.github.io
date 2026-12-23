"""Validate proposed Library records (sources/library/<type>/<id>/record.json).

A record holds metadata only. Its payload stays in the app source that already owns it, so each
field has one editable copy. build.py stops on any problem found here.
"""
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIBRARY = ROOT / "sources" / "library"
REQUIRED = ("id", "kind", "schemaVersion", "revision", "title", "language", "summary", "subjects",
            "relations", "renderer", "payload", "attribution", "rights", "reviewed", "freshness", "assets")
VERBS = ("demonstrates", "uses", "variant-of", "requires")
ASSETS = (".png", ".jpg", ".jpeg", ".webp", ".vtt", ".txt", ".md")
ASSET_LIMIT = 2 * 1024 * 1024
SLUG = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
NUMBER = r"(\d+(?:\.\d+)?|\d+/\d+)"
AMOUNT = re.compile(NUMBER + r"(?:-" + NUMBER + r")?")
MEASURES = ("cup", "teaspoon", "tablespoon", "slice", "dash", "pinch", "g", "kg", "ml", "l", "oz", "lb")  # a counted noun names its plural in "units"
UNIT = re.compile(r"[a-z][a-z -]{0,39}", re.I)
# Text items (renderer "text"): one published file each, shown as written and offered for download.
TEXT_KINDS = {"note": ".md", "userscript": ".user.js", "bookmarklet": ".js"}
TEXT_LIMIT = 100 * 1024
LICENCES = ("MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "CC0-1.0", "CC-BY-4.0", "CC-BY-SA-3.0")


def records(library=LIBRARY):
    return [(json.loads(p.read_text(encoding="utf-8")), p.parent) for p in sorted(library.glob("*/*/record.json"))]


def inside(base, relative):
    """The file a relative reference names, or None when it is not a plain path under base."""
    if not relative or ":" in relative or "\\" in relative or relative.startswith("/"):
        return None
    found = (base / relative).resolve()
    return found if found.is_relative_to(base.resolve()) and found.is_file() else None


def payload(record):
    ref = record["payload"]
    source = inside(ROOT, ref["source"])
    if source is None:
        raise ValueError("payload source")
    block = re.search(r'<script type="application/json" id="%s">(.*?)</script>' % re.escape(ref["block"]),
                      source.read_text(encoding="utf-8"), re.S)
    if block:
        for row in json.loads(block.group(1)):
            if row.get("id") == ref["id"]:
                return row
    raise ValueError("payload record")


def text_file(record, folder):
    """The item's file beside its record, or None when it is absent or not this kind's file."""
    ref = record["payload"] if isinstance(record.get("payload"), dict) else {}
    found = inside(folder, ref.get("file"))
    return found if found and found.name == record["id"] + TEXT_KINDS.get(record.get("kind"), "?") else None


def bookmarklet_code(text):
    """The script a bookmarklet source holds, without any javascript: prefix."""
    return re.sub(r"^\s*javascript:", "", text, flags=re.I).strip()


def text_problem(record, folder, taken):
    if record["id"] in taken:
        return "the id is already a page"
    rights = record["rights"] if isinstance(record["rights"], dict) else {}
    if rights.get("basis") not in LICENCES:
        return "licence %r is not one of %s" % (rights.get("basis"), ", ".join(LICENCES))
    file = text_file(record, folder)
    if file is None:
        return "no file named %s%s" % (record["id"], TEXT_KINDS[record["kind"]])
    if file.stat().st_size > TEXT_LIMIT:
        return "file over 100 KiB"
    text = file.read_text(encoding="utf-8")
    if record["kind"] == "userscript" and not re.search(r"//\s*==UserScript==.*?//\s*@name\s+\S.*?//\s*==/UserScript==", text, re.S):
        return "userscript without a metadata block that names it"
    if record["kind"] == "bookmarklet" and not bookmarklet_code(text):
        return "empty bookmarklet"
    if record["kind"] == "note" and not text.strip():
        return "empty note"
    return None


def _number(text):
    top, _, bottom = text.partition("/")
    return float(top) / float(bottom or 1) if float(bottom or 1) else 0.0


def quantity_problem(item):
    amount = item.get("amt")
    if amount is None:
        return None
    if item.get("kind") == "taste":
        return "a to-taste item has an amount"
    match = AMOUNT.fullmatch(amount)
    values = [_number(g) for g in match.groups() if g] if match else []
    if not values or values[0] <= 0 or values != sorted(set(values)):
        return "amount " + repr(amount)
    unit = item.get("unit")
    if not unit:
        return "amount without a unit"
    plural = item.get("units")
    if not isinstance(unit, str) or not UNIT.fullmatch(unit) or (plural is not None and not (isinstance(plural, str) and UNIT.fullmatch(plural))):
        return "unit " + repr(unit)
    if unit.lower() not in MEASURES and not plural:
        return "unknown unit " + repr(unit)
    return None


def asset_problems(record, folder):
    out = []
    for asset in record["assets"]:
        file = inside(folder, asset)
        if file is None or file.suffix.lower() not in ASSETS or file.stat().st_size > ASSET_LIMIT:
            out.append("unsafe or absent attachment " + asset)
    return out


def registry_ids():
    return {p["id"] for p in json.loads((ROOT / "builder" / "registry.json").read_text(encoding="utf-8"))["pages"]}


def problems(found):
    """Every reason these records cannot be published; empty when none."""
    out = []
    ids = Counter(r.get("id") for r, _ in found)
    out += ["duplicate slug %s" % i for i, n in ids.items() if n > 1]
    pages = registry_ids()
    known = set(ids) | pages
    for record, folder in found:
        name = record.get("id")
        say = lambda text: out.append("%s: %s" % (name, text))
        missing = [k for k in REQUIRED if record.get(k) in (None, "")]
        if missing:
            say("missing " + ", ".join(missing))
            continue
        if not SLUG.fullmatch(name):
            say("unsafe slug")
        relations = record["relations"] if isinstance(record["relations"], list) else None
        if relations is None:
            say("relations is not a list")
        for relation in relations or []:
            if not isinstance(relation, dict):
                say("relation is not an object %r" % (relation,))
            elif relation.get("verb") not in VERBS or relation.get("id") not in known or relation.get("id") == name:
                say("broken relation %r" % relation)
        if record["renderer"] == "text" or record["kind"] in TEXT_KINDS:
            problem = (text_problem(record, folder, pages) if record["renderer"] == "text" and record["kind"] in TEXT_KINDS
                       else "kind and renderer do not match")
            if problem:
                say(problem)
            for problem in asset_problems(record, folder):
                say(problem)
            continue
        if not isinstance(record["rights"], dict):
            say("rights is not an object")
        elif record["rights"].get("basis") in (None, "", "RIGHTS_UNKNOWN"):
            say("no redistribution basis")
        for problem in asset_problems(record, folder):
            say(problem)
        try:
            items = payload(record).get("ingredients", [])
        except (ValueError, KeyError):
            say("payload not found")
            continue
        for item in items + record.get("quantities", []):
            problem = quantity_problem(item)
            if problem:
                say("%s: %s" % (item.get("id"), problem))
    return out
