"""Validate proposed Library records (sources/library/<type>/<id>/record.json).

A record holds metadata only. Its payload stays in the app source that already owns it, so each
field has one editable copy. build.py stops on any problem found here.
"""
import gzip
import io
import json
import re
import zlib
from collections import Counter
from pathlib import Path

try:
    from builder import modes
except ImportError:  # build.py runs with builder/ on the path
    import modes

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
PACK_KINDS = {"guide": ".json", "quiz": ".json", "table": ".json.gz"}
PACK_LIMIT = 200 * 1024
TABLE_LIMIT = 1024 * 1024  # of the gzipped file a table page downloads
TABLE_UNPACKED = 16 * 1024 * 1024
LICENCES = ("MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "CC0-1.0", "CC-BY-4.0", "CC-BY-SA-3.0", "CC-BY-SA-4.0", "OGL-Canada-2.0")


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


def pack_file(record, folder):
    """The pack's JSON file beside its record, or None when it is absent or not named for the id."""
    ref = record["payload"] if isinstance(record.get("payload"), dict) else {}
    found = inside(folder, ref.get("file"))
    return found if found and found.name == record["id"] + PACK_KINDS.get(record.get("kind"), "?") else None


def _closed(row, allowed, required):
    return isinstance(row, dict) and set(row) <= set(allowed) and all(row.get(k) not in (None, "") for k in required)


def _plain(value):
    return isinstance(value, str) and value.strip() != ""


def pack_data(record, folder):
    """The pack JSON, or ValueError with a short reason the build can print."""
    file = pack_file(record, folder)
    if file is None:
        raise ValueError("no file named %s%s" % (record["id"], PACK_KINDS.get(record.get("kind"), ".json")))
    table = record.get("kind") == "table"
    if file.stat().st_size > (TABLE_LIMIT if table else PACK_LIMIT):
        raise ValueError("file over 1 MiB" if table else "file over 200 KiB")
    try:
        raw = file.read_bytes()
        if table:
            raw = gzip.GzipFile(fileobj=io.BytesIO(raw)).read(TABLE_UNPACKED + 1)
            if len(raw) > TABLE_UNPACKED:
                raise ValueError("unpacked table over 16 MiB")
        data = json.loads(raw.decode("utf-8"))
    except (OSError, EOFError, zlib.error, UnicodeError, json.JSONDecodeError) as error:
        raise ValueError("pack is not JSON") from error
    if not isinstance(data, dict) or data.get("schemaVersion") != 1:
        raise ValueError("pack schema")
    if record["kind"] == "guide":
        extra = set(data) - {"schemaVersion", "sections", "sources"}
        if extra:
            raise ValueError("unknown key")
        sections = data.get("sections")
        if not isinstance(sections, list) or not sections:
            raise ValueError("guide needs sections")
        seen = set()
        for section in sections:
            if not _closed(section, ("id", "title", "text"), ("id", "title", "text")):
                raise ValueError("bad section")
            if not SLUG.fullmatch(section["id"]) or section["id"] in seen or not _plain(section["title"]) or not _plain(section["text"]):
                raise ValueError("bad section")
            seen.add(section["id"])
        sources = data.get("sources", [])
        if sources is None:
            sources = []
        if not isinstance(sources, list):
            raise ValueError("bad source")
        for source in sources:
            if not _closed(source, ("title", "href"), ("title",)):
                raise ValueError("bad source")
            href = source.get("href")
            if href is not None and not (isinstance(href, str) and href.startswith("https://")):
                raise ValueError("bad source")
        return data
    if table:
        return table_data(data)
    if record["kind"] != "quiz":
        raise ValueError("kind and renderer do not match")
    extra = set(data) - {"schemaVersion", "questions"}
    if extra:
        raise ValueError("unknown key")
    questions = data.get("questions")
    if not isinstance(questions, list) or not questions:
        raise ValueError("quiz needs questions")
    seen = set()
    for question in questions:
        if not isinstance(question, dict) or question.get("id") in seen or not SLUG.fullmatch(str(question.get("id") or "")):
            raise ValueError("bad question")
        seen.add(question["id"])
        kind = question.get("type")
        if kind == "choice":
            if not _closed(question, ("id", "type", "prompt", "options", "answer", "explanation"),
                           ("id", "type", "prompt", "options", "answer")):
                raise ValueError("bad question")
            options = question["options"]
            if not isinstance(options, list) or len(options) < 2:
                raise ValueError("bad question")
            ids = []
            for option in options:
                if not _closed(option, ("id", "text"), ("id", "text")) or not SLUG.fullmatch(option["id"]) or not _plain(option["text"]):
                    raise ValueError("bad question")
                ids.append(option["id"])
            if len(ids) != len(set(ids)) or question["answer"] not in ids or not _plain(question["prompt"]):
                raise ValueError("bad question")
        elif kind == "open":
            if not _closed(question, ("id", "type", "prompt", "answer", "explanation"),
                           ("id", "type", "prompt", "answer")):
                raise ValueError("bad question")
            if not _plain(question["prompt"]) or not _plain(question["answer"]):
                raise ValueError("bad question")
        else:
            raise ValueError("bad question")
        if "explanation" in question and not _plain(question["explanation"]):
            raise ValueError("bad question")
    return data


def _cell(value, kind):
    """One table cell: empty, a plain value of the column's type, or a list of those."""
    if isinstance(value, list):
        return all(not isinstance(v, list) and _cell(v, kind) for v in value)
    if value is None:
        return True
    if kind == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if kind == "text":
        return isinstance(value, (str, bool))
    if kind == "date":
        return isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value) is not None
    return isinstance(value, str) and value.startswith("https://")


def table_data(data):
    """{schemaVersion, columns, rows, details?, sources?}; see specs/pack-format.md."""
    if set(data) - {"schemaVersion", "columns", "rows", "details", "sources"}:
        raise ValueError("unknown key")
    columns, rows = data.get("columns"), data.get("rows")
    if not isinstance(columns, list) or not columns or not isinstance(rows, list) or not rows:
        raise ValueError("table needs columns and rows")
    seen = set()
    for column in columns:
        if (not _closed(column, ("id", "title", "type", "filter", "list", "key", "group", "order", "sum"), ("id", "title", "type"))
                or column["type"] not in ("text", "number", "date", "link") or not _plain(column["title"])
                or not isinstance(column["id"], str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9]*", column["id"])
                or column["id"] in seen or not isinstance(column.get("filter"), bool)
                or any(not isinstance(column.get(k, False), bool) for k in ("list", "key", "sum"))
                or not isinstance(column.get("group", ""), str) or not isinstance(column.get("order", []), list)
                or not all(isinstance(v, str) for v in column.get("order", []))):
            raise ValueError("bad column")
        seen.add(column["id"])
    if sum(c.get("key", False) for c in columns) > 1:
        raise ValueError("bad column: one key column at most")
    summed = [c for c in columns if c.get("sum")]
    if summed and (len(summed) > 1 or summed[0]["type"] != "number"
                   or not any(c["id"] == "qty" and c["type"] == "number" for c in columns)):
        raise ValueError("bad column: one summed number column, beside a number column named qty")
    for number, row in enumerate(rows, 1):
        if not isinstance(row, list) or len(row) != len(columns):
            raise ValueError("row %d needs %d cells" % (number, len(columns)))
        for value, column in zip(row, columns):
            if not _cell(value, column["type"]):
                raise ValueError("row %d: bad %s cell in %s" % (number, column["type"], column["id"]))
    if not isinstance(data.get("details", {}), dict):
        raise ValueError("bad details")
    sources = data.get("sources", [])
    if not isinstance(sources, list):
        raise ValueError("bad source")
    for source in sources:
        href = source.get("href") if isinstance(source, dict) else None
        if not _closed(source, ("title", "href"), ("title",)) or href is not None and not (
                isinstance(href, str) and href.startswith("https://")):
            raise ValueError("bad source")
    return data


def pack_problem(record, folder, taken):
    if record["id"] in taken:
        return "the id is already a page"
    rights = record["rights"] if isinstance(record["rights"], dict) else {}
    if rights.get("basis") not in LICENCES:
        return "licence %r is not one of %s" % (rights.get("basis"), ", ".join(LICENCES))
    try:
        pack_data(record, folder)
    except ValueError as error:
        return str(error)
    return None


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
    ids = Counter(r["id"] for r, _ in found if isinstance(r.get("id"), str))
    out += ["duplicate slug %s" % i for i, n in ids.items() if n > 1]
    pages = registry_ids()
    pages |= {m["keys"] for m in modes.load().values()}  # a retired page's records and relations live on in its mode
    known = set(ids) | pages
    for record, folder in found:
        name = record.get("id")
        say = lambda text: out.append("%s: %s" % (name, text))
        if name is not None and not isinstance(name, str):
            say("id is not text")
            continue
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
        if record["renderer"] == "pack" or record["kind"] in PACK_KINDS:
            problem = (pack_problem(record, folder, pages) if record["renderer"] == "pack" and record["kind"] in PACK_KINDS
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
