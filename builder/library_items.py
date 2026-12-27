"""One page and one plain file for each text item in the Library (specs/my-library.md).

The text is shown as written and never run. Runs after search_index.write, which empties the folder.
"""
import base64
import hashlib
import html
import json
import urllib.parse
from pathlib import Path

import catalogue
import search_index

COPY_JS = """(function(){var b=document.getElementById("copy"),s=document.getElementById("copied");
b.hidden=false;b.addEventListener("click",function(){var t=document.getElementById("text").textContent;
navigator.clipboard.writeText(t).then(function(){s.textContent="Copied"},function(){s.textContent="Could not copy. Select the text instead."})})})();"""
STYLE = (".item summary{min-height:44px;padding:10px 0}.item pre{white-space:pre-wrap;overflow-wrap:anywhere;border:1px solid currentColor;padding:12px;"
         "font-size:.875rem;line-height:1.5}.item pre[id]{scroll-margin-top:7rem}.acts{display:flex;flex-wrap:wrap;gap:8px;align-items:center}"
         ".acts a,.acts button,.prac button,.prac label{display:inline-flex;align-items:center;min-height:44px;padding:0 14px;"
         "border:1px solid currentColor;border-radius:0;background:transparent;color:inherit;font:inherit;cursor:pointer}"
         ".acts [hidden],.prac [hidden]{display:none}.item .src{color:var(--mut);font-size:.875rem;overflow-wrap:anywhere}"
         ".prac{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0}.prac input[type=text]{min-height:44px;font:inherit;flex:1 1 12rem}"
         ".prac label{gap:8px;padding:0 10px}")
TABLE_STYLE = (".item [type=search]{box-sizing:border-box;width:100%;min-height:44px;font:inherit;padding:0 10px;"
               "border:1px solid currentColor;border-radius:0;background:transparent;color:inherit}"
               ".tablebox{overflow-x:auto}.item table{width:100%;border-collapse:collapse;font-size:.8125rem}"
               ".item td input{width:5.5em;min-height:44px;font:inherit;background:transparent;color:inherit;border:1px solid currentColor;border-radius:0}"
               "#totals strong{display:inline-block;margin-right:1em}"
               ".item th,.item td{text-align:left;vertical-align:top;padding:4px 3px;border-bottom:1px solid currentColor}"
               ".item th button,.item td button{font:inherit;color:inherit;background:transparent;border:0;padding:0;"
               "min-height:44px;min-width:44px;text-align:left;cursor:pointer}.item th button{font-weight:700}"
               ".item td button{text-decoration:underline}.item tr.open td{overflow-wrap:anywhere}"
               ".item dt{font-weight:700}.item dd{margin:0 0 4px 12px}.item ul ul,.item td ul{padding-left:16px}")
ENGINE = Path(__file__).resolve().parents[1] / "sources" / "engine"


def _sri(script):
    return "'sha256-%s'" % base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()


def _actions(record, name, text):
    out = ['<button id="copy" type="button" hidden>Copy</button>']
    if record["kind"] == "userscript":
        out.append('<a href="%s">Install</a>' % name)
    if record["kind"] == "bookmarklet":
        # A javascript: address whose last expression has a value replaces the page with it, so wrap.
        code = urllib.parse.quote("(function(){\n%s\n})();void 0" % catalogue.bookmarklet_code(text), safe="")
        out.append('<a href="javascript:%s">%s</a>' % (code, html.escape(record["title"])))
    out.append('<a href="%s" download>Download</a>' % name)
    return "".join(out)


def _page(record, name, text, css, home_icon, look_icon, look_js):
    kind = search_index.TYPES[search_index.KINDS[record["kind"]]]
    hint = {"userscript": "<p>Install needs a userscript manager such as Violentmonkey.</p>",
            "bookmarklet": "<p>Drag the link with the item's name to your bookmarks bar.</p>"}.get(record["kind"], "")
    esc = html.escape
    return ('<!doctype html>\n<html lang="%s" data-look="paper" data-omn-theme="precision-slab"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src %s %s; '
            'style-src \'unsafe-inline\'; img-src \'self\' data:; base-uri \'none\'; form-action \'none\'">'
            '<meta name="color-scheme" content="light dark"><meta name="referrer" content="no-referrer">'
            '<meta name="description" content="%s"><title>%s - ōmnevum</title>'
            '<link rel="icon" href="../../../icon.svg" type="image/svg+xml"><style>%s%s</style></head><body>'
            '<main class="wrap narrow item"><div class="ph"><a class="ib" href="../../../" aria-label="ōmnevum home" title="ōmnevum">%s</a>'
            '<h1>%s</h1><button class="ib" id="look" type="button" aria-label="Look" title="Look">%s</button></div>'
            '<p><a href="../../">Library</a></p><p>%s</p>'
            '<p class="src">%s. %s Licence: %s.%s</p>%s<div class="acts">%s<span id="copied" role="status"></span></div>'
            '<pre id="text" tabindex="0">%s</pre></main><script>%s</script><script>%s</script></body></html>\n'
            ) % (esc(record["language"]), _sri(COPY_JS), _sri(look_js), esc(record["summary"]), esc(record["title"]),
                 css, STYLE, home_icon, esc(record["title"]), look_icon, esc(record["summary"]), kind,
                 esc(record["attribution"]), esc(record["rights"]["basis"]),
                 "".join(' <a href="%s">%s</a>' % (esc(a), esc(a)) for a in record["assets"]), hint, _actions(record, name, text),
                 # a newline straight after <pre> is dropped by the parser, so one is added for it to drop
                 ("\n" if text.startswith("\n") else "") + esc(text), COPY_JS, look_js)


def _pack_body(record, data):
    esc = html.escape
    if record["kind"] == "table":
        name = record["payload"]["file"]
        links = "".join('<li><a href="%s">%s</a></li>' % (esc(s["href"]), esc(s["title"])) if s.get("href")
                        else "<li>%s</li>" % esc(s["title"]) for s in data.get("sources") or [])
        return ('<p><input id="filter" type="search" aria-label="Filter the table" placeholder="Filter" autocomplete="off" hidden></p>'
                '<p id="count" role="status">Loading</p><div class="tablebox"><table id="table" data-file="%s"></table></div>'
                '<section id="about"><h2>About this table</h2>%s<p><a href="%s" download>Download the data</a></p></section>'
                '<noscript><p>The table needs scripts.</p></noscript>') % (
                    esc(name), "<ul>%s</ul>" % links if links else "", esc(name))
    if record["kind"] == "guide":
        parts = []
        for section in data["sections"]:
            text = section["text"]
            parts.append("<h2>%s</h2><pre id=\"%s\" tabindex=\"0\">%s</pre>" % (
                esc(section["title"]), esc(section["id"]),
                ("\n" if text.startswith("\n") else "") + esc(text)))
        sources = data.get("sources") or []
        if sources:
            links = []
            for source in sources:
                title = esc(source["title"])
                href = source.get("href")
                links.append('<li><a href="%s">%s</a></li>' % (esc(href), title) if href else "<li>%s</li>" % title)
            parts.append("<h2>Sources</h2><ul>%s</ul>" % "".join(links))
        return "".join(parts)
    parts = ['<p id="practice-status" role="status"></p>',
             '<p id="practice"><label><input id="save-progress" type="checkbox"> Save progress</label></p>']
    for question in data["questions"]:
        qid = esc(question["id"])
        parts.append("<section><h2>%s</h2>" % esc(question["prompt"]))
        if question["type"] == "choice":
            parts.append('<div class="prac">%s</div>' % "".join(
                '<label><input type="radio" name="%s" value="%s"> %s</label>'
                % (qid, esc(option["id"]), esc(option["text"])) for option in question["options"]))
            answer = next(option["text"] for option in question["options"] if option["id"] == question["answer"])
        else:
            parts.append('<p class="prac"><input type="text" name="%s" autocomplete="off" aria-label="Your answer"></p>' % qid)
            answer = question["answer"]
        extra = ("<p>%s</p>" % esc(question["explanation"])) if question.get("explanation") else ""
        parts.append('<p class="prac"><button type="button" id="check-%s">Check</button>'
                     '<span id="result-%s" role="status"></span></p>' % (qid, qid))
        parts.append('<p class="prac" id="rates-%s" hidden>%s</p>' % (
            qid, "".join('<button type="button" data-rate="%d">%s</button>' % (n, label)
                         for n, label in ((1, "Again"), (2, "Hard"), (3, "Good"), (4, "Easy")))))
        parts.append("<details><summary>Show answer</summary><p>%s</p>%s</details></section>" % (esc(answer), extra))
    practice = {"id": record["id"], "questions": [
        {"id": q["id"], "type": q["type"], "answer": q["answer"]} for q in data["questions"]]}
    parts.append('<script type="application/json" id="packPractice">%s</script>'
                 % json.dumps(practice, ensure_ascii=False).replace("<", "\\u003c"))
    return "".join(parts)


def _pack_page(record, data, css, home_icon, look_icon, look_js):
    kind = search_index.TYPES[search_index.KINDS[record["kind"]]]
    esc = html.escape
    body = _pack_body(record, data)
    scripts, hashes = [look_js], [_sri(look_js)]
    if record["kind"] == "quiz":
        fsrs = (ENGINE / "ENGN-FSRS-5.js").read_text(encoding="utf-8")
        practice = (ENGINE / "ENGN-Pack-Practice.js").read_text(encoding="utf-8")
        payload = body.split('id="packPractice">', 1)[1].split("</script>", 1)[0]
        scripts.extend((fsrs, practice))
        hashes.extend((_sri(fsrs), _sri(practice), _sri(payload)))
    connect, style = "", STYLE
    if record["kind"] == "table":  # the one pack kind whose page reads its own file
        table = (ENGINE / "ENGN-Pack-Table.js").read_text(encoding="utf-8")
        scripts.append(table)
        hashes.append(_sri(table))
        connect, style = " connect-src 'self';", STYLE + TABLE_STYLE
    return ('<!doctype html>\n<html lang="%s" data-look="paper" data-omn-theme="precision-slab"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src %s; '
            'style-src \'unsafe-inline\'; img-src \'self\' data:;%s base-uri \'none\'; form-action \'none\'">'
            '<meta name="color-scheme" content="light dark"><meta name="referrer" content="no-referrer">'
            '<meta name="description" content="%s"><title>%s - ōmnevum</title>'
            '<link rel="icon" href="../../../icon.svg" type="image/svg+xml"><style>%s%s</style></head><body>'
            '<main class="wrap narrow item"><div class="ph"><a class="ib" href="../../../" aria-label="ōmnevum home" title="ōmnevum">%s</a>'
            '<h1>%s</h1><button class="ib" id="look" type="button" aria-label="Look" title="Look">%s</button></div>'
            '<p><a href="../../">Library</a></p><p>%s</p>'
            '<p class="src">%s. %s Licence: %s.%s</p>%s</main>%s</body></html>\n'
            ) % (esc(record["language"]), " ".join(hashes), connect, esc(record["summary"]), esc(record["title"]),
                 css, style, home_icon, esc(record["title"]), look_icon, esc(record["summary"]), kind,
                 esc(record["attribution"]), esc(record["rights"]["basis"]),
                 "".join(' <a href="%s">%s</a>' % (esc(a), esc(a)) for a in record["assets"]),
                 body, "".join("<script>%s</script>" % script for script in scripts))


def write(out, records, css, home_icon, look_icon, look_js):
    """Write every text item and pack under `out` (site/library); returns the files, relative to it."""
    out, files = Path(out), []
    for record, folder in records:
        if record.get("renderer") == "pack":
            source = catalogue.pack_file(record, folder)
            data = catalogue.pack_data(record, folder)
            base = "%s/%s" % (search_index.KINDS[record["kind"]], record["id"])
            (out / base).mkdir(parents=True, exist_ok=True)
            (out / base / source.name).write_bytes(source.read_bytes())
            (out / base / "index.html").write_text(
                _pack_page(record, data, css, home_icon, look_icon, look_js),
                encoding="utf-8", newline="\n")
            for asset in record["assets"]:
                (out / base / Path(asset).name).write_bytes((folder / asset).read_bytes())
                files.append(base + "/" + Path(asset).name)
            files += [base + "/" + source.name, base + "/index.html"]
            continue
        if record.get("renderer") != "text":
            continue
        source = catalogue.text_file(record, folder)
        base = "%s/%s" % (search_index.KINDS[record["kind"]], record["id"])
        (out / base).mkdir(parents=True, exist_ok=True)
        (out / base / source.name).write_bytes(source.read_bytes())
        (out / base / "index.html").write_text(
            _page(record, source.name, source.read_text(encoding="utf-8"), css, home_icon, look_icon, look_js),
            encoding="utf-8", newline="\n")
        for asset in record["assets"]:  # licence texts; catalogue.problems has checked each path
            (out / base / Path(asset).name).write_bytes((folder / asset).read_bytes())
            files.append(base + "/" + Path(asset).name)
        files += [base + "/" + source.name, base + "/index.html"]
    return files
