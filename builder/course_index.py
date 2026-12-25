"""What the Library needs to know about each course, read from the course sources: ids for progress, words for search.
The id rules mirror sources/engine/ENGN-KD-App-1.6.0.js; test_course_index checks them against the built pages."""
import json
import re
import unicodedata

try:
    from search_index import fold  # build.py, with builder/ on the path
except ImportError:
    from builder.search_index import fold  # the tests

TEMPLATE = re.compile(r'<template data-kd="(base|more)"[^>]*>(.*?)</template>', re.S)
TEXT = ("title", "goal", "explain", "rule", "examples", "mistakes", "steps")  # never "check": it holds the answers
PLAIN_ID = re.compile(r"[\w-]{1,40}", re.A)
SAFE_KEY = re.compile(r"[\w-]{1,60}(:\d{1,6})?", re.A)


def _str(x):
    return x if isinstance(x, str) else (str(x) if isinstance(x, (int, float)) else "")


def _objs(x):
    return [o for o in x if isinstance(o, dict)] if isinstance(x, list) else []


def _strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, (list, dict)):
        for v in (x.values() if isinstance(x, dict) else x):
            yield from _strings(v)


def _slug(term):
    text = re.sub("[\u0300-\u036f]", "", unicodedata.normalize("NFD", term)).lower()
    return re.sub("[^a-z0-9]+", "-", text).strip("-")


def _codes(a):
    return "".join(map(chr, a)) if isinstance(a, list) and 0 < len(a) < 80 and all(isinstance(n, int) and 32 <= n < 127 for n in a) else ""


def read_kd(source):
    """{"key", "prev", "prevCh", "lessons": [[id, title]], "cards": [id], "words": {id: folded words}} from a course source."""
    data = None
    for kind, body in TEMPLATE.findall(source):
        assert kind == "base" and data is None, "a course split into chunks needs the engine's merge here too"
        data = json.loads(body)
    meta = data["meta"]
    key, prev, ch = _str(meta.get("id")), _codes(meta.get("prevId")), meta.get("prevCh")
    assert PLAIN_ID.fullmatch(key), ("a course needs a plain meta.id", key)
    prev_ch = [_codes(ch[0]), _str(ch[1])] if isinstance(ch, list) and len(ch) == 2 else None
    lessons, cards, words, used = [], [], {}, set()
    for level in _objs(data.get("levels")):
        for c in _objs(level.get("chapters")):
            raw = _str(c.get("id"))
            base = raw if PLAIN_ID.fullmatch(raw) and raw != "__proto__" else "x%d" % len(lessons)
            cid, n = base, 2
            while cid in used:
                cid, n = "%s-%d" % (base[:40], n), n + 1
            used.add(cid)
            lessons.append([cid, _str(c.get("title")) or cid])
            cards += ["%s:%d" % (cid, k) for k in range(len(_objs(c.get("check"))))]
            found = dict.fromkeys(fold(" ".join(s for f in TEXT for s in _strings(c.get(f)))).split())
            # Bare three-digit groups are dropped: side by side they read as phone or ID numbers to the privacy gate.
            words[cid] = " ".join(w for w in found if not (len(w) == 3 and w.isdigit()))
    seen = set()
    for g in _objs(data.get("glossary")):
        term = _str(g.get("term"))
        s = _slug(term)[:56]
        if term.strip() and s and _str(g.get("def")).strip() and s not in seen and SAFE_KEY.fullmatch("gl-" + s):
            seen.add(s)
            cards += ["gl-" + s, "glr-" + s]
    return {"key": key, "prev": prev if prev != key else "", "prevCh": prev_ch, "lessons": lessons, "cards": cards, "words": words}


def build(apps, shelves):
    """(courses, lesson rows) for every live course. A lesson row is [href, lesson title, course title, words]."""
    courses, rows = [], []
    for a in apps:
        if a["kind"] != "courses" or a["archived"] or a["sensitive"]:
            continue
        with open(a["path"], encoding="utf-8") as f:
            source = f.read()
        href = a["dir"] + "/"
        entry = {"id": a["id"], "kind": "pmq", "key": "pmquiz", "prev": "", "prevCh": None, "title": a["title"], "href": href,
                 "shelf": next((sid for sid, _, ids in shelves if a["id"] in ids), "more"), "lessons": [], "cards": []}
        if '<template data-kd="base"' in source:
            kd = read_kd(source)
            words = kd.pop("words")
            entry.update(kd, kind="kd")
            rows += [["%s#c-%s" % (href, cid), title, a["title"], words[cid]] for cid, title in kd["lessons"]]
        else:
            assert a["id"] == "pmquiz", ("the Library cannot read progress for this course", a["id"])
        courses.append(entry)
    return sorted(courses, key=lambda c: c["title"].lower()), rows
