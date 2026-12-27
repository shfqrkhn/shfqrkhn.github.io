"""Library directory and public search files (plan: a compact title index plus lazy shards).

Only the fields named here reach a file, so answers, notes and private apps stay out.
titles.json rows: [title, href, type, language, subjects, former names, archived].
words-<type>-<language>.json: {href: descriptive words}.
"""
import base64
import hashlib
import html
import json
import re
import shutil
import unicodedata
from collections import Counter
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[1] / "sources" / "engine"
SCRIPTS = {"search.js": "ENGN-Search.js", "directory.js": "ENGN-Library-Directory.js", "shelf.js": "ENGN-Library-Shelf.js",
           "kd-due.js": "ENGN-KD-Due.js", "fsrs.js": "ENGN-FSRS-5.js"}
TYPES = {"tools": "Tool", "games": "Game", "guides": "Guide", "recipes": "Recipe", "courses": "Course",
         "references": "Reference", "apps": "App", "notes": "Note", "userscripts": "Userscript",
         "bookmarklets": "Bookmarklet", "quizzes": "Quiz", "tables": "Table"}
KINDS = {"recipe": "recipes", "note": "notes", "userscript": "userscripts", "bookmarklet": "bookmarklets",
         "guide": "guides", "quiz": "quizzes", "table": "tables"}  # a Library record kind -> the type it is listed under
RECORD_HOME = {"spoonspool-recipes": "library/cook/#recipe/%s"}
SUBJECT_CHOICES = 60
LATIN = str.maketrans({"œ": "oe", "æ": "ae", "ø": "o", "ł": "l", "đ": "d", "ß": "ss"})


def fold(text):
    """Search key: lower case, Latin ligatures spelled out, accents removed, letters and digits of any script only.
    Mirrors fold() in sources/engine/ENGN-Search.js; test_search_index checks that the two agree."""
    text = str(text).lower().translate(LATIN)
    text = re.sub("[\u0300-\u036f]", "", unicodedata.normalize("NFD", text))
    return " ".join(re.findall(r"[^\W_]+", text))


def item_path(record):
    """A text item's own page, relative to the site root."""
    return "library/%s/%s/" % (KINDS[record["kind"]], record["id"])


def record_words(record, folder=None):
    """Descriptive words for a Library record. Quiz answers and explanations stay out."""
    words = [record.get("summary") or ""]
    if record.get("renderer") != "pack":
        return " ".join(words)
    import catalogue
    folder = Path(folder) if folder is not None else catalogue.LIBRARY / record["kind"] / record["id"]
    try:
        data = catalogue.pack_data(record, folder)
    except ValueError:
        return " ".join(words)
    if record["kind"] == "guide":
        for section in data["sections"]:
            if section["title"] != "Sources and rights":  # the legal block names other guides' subjects
                words += [section["title"], section["text"]]
        words += [source["title"] for source in data.get("sources") or []]
    elif record["kind"] == "table":  # column names and row names, not every cell
        words += [column["title"] for column in data["columns"]]
        key = next((i for i, c in enumerate(data["columns"]) if c.get("key")), None)
        name = next((i for i, c in enumerate(data["columns"]) if c.get("list")), key)
        if name is not None:
            words += [row[name] for row in data["rows"] if isinstance(row[name], str)]
        words += [source["title"] for source in data.get("sources") or []]
    else:
        for question in data["questions"]:
            words.append(question["prompt"])
            words += [option["text"] for option in question.get("options") or []]
    return " ".join(words)


def entries(apps, records):
    """(title row, descriptive words) for every public app and record."""
    out = []
    for a in apps:
        address = a.get("url") if a.get("form") == "remote" else a["dir"] + "/" if a.get("dir") else None
        if a.get("sensitive") or not address:
            continue
        old = list(a.get("former_names") or []) + [x.split("/")[-1] for x in a.get("aliases") or []]
        words = " ".join(a.get(k) or "" for k in ("blurb", "keywords", "tagline"))
        out.append(([a["title"], address, a["kind"], "en", [], old, int(bool(a.get("archived")))], words))
    for r in records:
        if r.get("renderer") in ("text", "pack"):
            href = item_path(r)
        else:
            href = next(RECORD_HOME[x["id"]] for x in r["relations"] if x["verb"] == "uses" and x["id"] in RECORD_HOME) % r["id"]
        row = [r["title"], href, KINDS[r["kind"]], r["language"], list(r["subjects"]), [], 0]
        out.append((row, record_words(r)))
    unfindable = [row[0] for row, _ in out if not fold(row[0])]
    if unfindable:
        raise ValueError("no search can find these titles, they have no letters or digits: " + ", ".join(map(repr, unfindable)))
    hrefs = Counter(row[1] for row, _ in out)
    repeated = [h for h, n in hrefs.items() if n > 1]
    if repeated:
        raise ValueError("two entries open the same address: " + ", ".join(repeated))
    return out


def _json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


SECTIONS = (("guides", "Guides", ("guides", "quizzes", "tables")), ("prompts", "Prompts and notes", ("notes",)),
            ("scripts", "Scripts and bookmarklets", ("userscripts", "bookmarklets")), ("recipes", "Recipes", ("recipes",)),
            ("references", "References", ("references",)))


def _link(href, title, note="", language="en"):
    outside = href.startswith("https:")  # hosted elsewhere
    return '<li><a href="%s"%s%s>%s</a>%s</li>' % (
        html.escape(href if outside else "../" + href), ' target="_blank" rel="noopener noreferrer"' if outside else "",
        ' lang="%s"' % html.escape(language) if language != "en" else "", html.escape(title),
        "<span>%s</span>" % html.escape(note) if note else "")


def _heading(ident, title, body):
    return '<section id="%s"><h2>%s</h2>%s</section>' % (ident, title, body)


def _shelves(found, courses, shelves, xref):
    """Courses by shelf, then the other things to read. Recipe records stay search-only: there can be thousands."""
    out = []
    if courses:
        by_id = {c["id"]: c for c in courses}
        parts = []
        for ident, title, ids in shelves:
            links = [_link(by_id[i]["href"], by_id[i]["title"]) for i in ids if i in by_id]
            links += [_link(by_id[i]["href"], by_id[i]["title"], "also relevant") for i in xref.get(ident, ()) if i in by_id]
            if links:
                parts.append('<section id="shelf-%s"><h3>%s</h3><ul class="lib-list">%s</ul></section>'
                             % (ident, html.escape(title), "".join(links)))
        shelved = {by_id[i]["href"] for ident, _, ids in shelves for i in (*ids, *xref.get(ident, ())) if i in by_id}
        more = [_link(r[1], r[0], "archived" if r[6] else "") for r, _ in found if r[2] == "courses" and r[1] not in shelved]
        if more:
            parts.append('<section id="shelf-more"><h3>More</h3><ul class="lib-list">%s</ul></section>' % "".join(more))
        out.append(_heading("courses", "Courses", "".join(parts)))
    for ident, title, types in SECTIONS:
        rows = sorted((r for r, _ in found if r[2] in types and "#" not in r[1]), key=lambda r: (r[6], fold(r[0])))
        if rows:
            out.append(_heading(ident, title, '<ul class="lib-list">%s</ul>'
                                % "".join(_link(r[1], r[0], "archived" if r[6] else "", r[3]) for r in rows)))

    # Pages that live in the Library itself but are not something to read.
    rows = sorted((r for r, _ in found if r[2] in ("apps", "tools", "games") and re.fullmatch("library/[a-z]+/", r[1])), key=lambda r: fold(r[0]))
    if rows:
        out.append(_heading("toys", "Tools and toys", '<ul class="lib-list">%s</ul>' % "".join(_link(r[1], r[0]) for r in rows)))
    return "".join(out)


def _page(found, css, home_icon, look_icon, look_js, courses=None, shelves=(), xref=None, lessons=None):
    types = Counter(row[2] for row, _ in found)
    subjects = Counter(s for row, _ in found for s in row[4])
    data = {"types": {t: TYPES[t] for t in types}}
    options = "".join('<option value="%s">%ss (%d)</option>' % (t, TYPES[t], types[t]) for t in TYPES if t in types)
    if lessons:  # their text is fetched on the first search
        data["types"]["lessons"], data["lessons"] = "Lesson", True
        options += '<option value="lessons">Lessons (%d)</option>' % len(lessons)
    subject_options = "".join('<option value="{0}">{0} ({1})</option>'.format(html.escape(s), n)
                              for s, n in sorted(subjects.most_common(SUBJECT_CHOICES)))
    sri = "sha256-" + base64.b64encode(hashlib.sha256(look_js.encode()).digest()).decode()
    style = (".lib-find{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0}.lib-find input,.lib-find select{font:inherit;"
             "min-height:44px;padding:0 10px;border:1px solid currentColor;border-radius:0;background:transparent;color:inherit}"
             ".lib-find input{flex:1 1 100%}.lib-find select{flex:1 1 140px;min-width:0}.lib-list{list-style:none;padding:0}"
             ".lib-list li{display:flex;justify-content:space-between;gap:12px;align-items:center;min-height:44px}"
             ".lib-list a{overflow-wrap:anywhere}.lib-list span{opacity:.75;white-space:nowrap}"
             ".lib-list li.lesson span{white-space:normal;text-align:right;max-width:45%}@media(max-width:480px){.lib-list li.lesson{flex-direction:column;align-items:flex-start;gap:2px;padding:8px 0}.lib-list li.lesson span{text-align:left;max-width:none}}"
             "#continue a,#reviews a{display:inline-flex;align-items:center;min-height:44px}"
             "#example{font:inherit;min-height:44px;padding:0 14px;border:1px solid currentColor;border-radius:0;"
             "background:transparent;color:inherit}")
    return ('<!doctype html>\n<html lang="en" data-look="paper" data-omn-theme="precision-slab"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src \'self\' \'%s\'; '
            'style-src \'unsafe-inline\'; img-src \'self\' data:; connect-src \'self\'; base-uri \'none\'; form-action \'none\'">'
            '<meta name="color-scheme" content="light dark"><meta name="referrer" content="no-referrer">'
            '<meta name="description" content="Find a guide, recipe, tool or game."><title>Library - ōmnevum</title>'
            '<link rel="icon" href="../icon.svg" type="image/svg+xml"><style>%s%s</style></head><body>'
            '<main class="wrap"><div class="ph"><a class="ib" href="../" aria-label="ōmnevum home" title="ōmnevum">%s</a>'
            '<h1>Library</h1><button class="ib" id="look" type="button" aria-label="Look" title="Look">%s</button></div>'
            '<form class="lib-find" id="find" role="search" hidden>'
            '<input id="q" type="search" aria-label="Ask the Library" placeholder="Ask the Library" autocomplete="off" spellcheck="false">'
            '<select id="type" aria-label="Type"><option value="">All types</option>%s</select>'
            '<select id="subject" aria-label="Subject"><option value="">All subjects</option>%s</select></form>'
            '<p>Synonym Sniffer: a search also matches some related everyday words.</p><p id="status" role="status"></p><ul class="lib-list" id="results"></ul><div id="browse">'
            '<section id="continue" hidden><h2>Continue</h2><p><a></a></p></section>'
            '<section id="reviews" hidden><h2>Reviews due today</h2><p></p><ul class="lib-list"></ul></section>'
            '<p><button id="example" type="button" hidden>See an example</button></p>%s</div>'
            '<noscript><p>Search needs scripts. Every app is listed on the home page.</p></noscript></main>'
            '<script type="application/json" id="libraryData">%s</script>'
            '<script src="search.js"></script><script src="kd-due.js"></script><script src="fsrs.js"></script>'
            '<script src="shelf.js"></script><script src="directory.js"></script><script>%s</script></body></html>\n'
            ) % (sri, css, style, home_icon, look_icon, options, subject_options, _shelves(found, courses, shelves, xref or {}),
                 _json(data).replace("<", "\\u003c"), look_js)


def write(out, apps, records, css, home_icon, look_icon, look_js, courses=None, lessons=None, shelves=(), xref=None):
    """Replace folder `out` with the directory; returns the files it holds, relative to it."""
    out = Path(out)
    found = entries(apps, records)
    shutil.rmtree(out, ignore_errors=True)
    (out / "index").mkdir(parents=True)
    groups = {}
    for row, words in found:
        groups.setdefault((row[2], row[3]), {})[row[1]] = words
    shards = [{"file": "words-%s-%s.json" % key, "type": key[0]} for key in sorted(groups)]
    texts = {"index/titles.json": _json([row for row, _ in found]), "index/shards.json": _json(shards)}
    texts.update({"index/words-%s-%s.json" % key: _json(words) for key, words in groups.items()})
    texts.update({name: (ENGINE / source).read_text(encoding="utf-8") for name, source in SCRIPTS.items()})
    if courses is not None:
        texts.update({"index/courses.json": _json(courses), "index/lessons.json": _json(lessons)})
        quizzes = []
        import catalogue
        for record, folder in catalogue.records():
            if record.get("renderer") == "pack" and record.get("kind") == "quiz":
                data = catalogue.pack_data(record, folder)
                quizzes.append({"id": record["id"], "kind": "quiz", "title": record["title"],
                                "href": item_path(record), "questions": [q["id"] for q in data["questions"]]})
        texts["index/quizzes.json"] = _json(quizzes)
    texts["index.html"] = _page(found, css, home_icon, look_icon, look_js, courses, shelves, xref, lessons)
    for name, text in texts.items():
        (out / name).write_text(text, encoding="utf-8", newline="\n")
    return sorted(texts)
