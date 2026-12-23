"""One page and one plain file for each text item in the Library (specs/my-library.md).

The text is shown as written and never run. Runs after search_index.write, which empties the folder.
"""
import base64
import hashlib
import html
import urllib.parse
from pathlib import Path

import catalogue
import search_index

COPY_JS = """(function(){var b=document.getElementById("copy"),s=document.getElementById("copied");
b.hidden=false;b.addEventListener("click",function(){var t=document.getElementById("text").textContent;
navigator.clipboard.writeText(t).then(function(){s.textContent="Copied"},function(){s.textContent="Could not copy. Select the text instead."})})})();"""
STYLE = (".item pre{white-space:pre-wrap;overflow-wrap:anywhere;border:1px solid currentColor;padding:12px;"
         "font-size:.875rem;line-height:1.5}.acts{display:flex;flex-wrap:wrap;gap:8px;align-items:center}"
         ".acts a,.acts button{display:inline-flex;align-items:center;min-height:44px;padding:0 14px;"
         "border:1px solid currentColor;border-radius:0;background:transparent;color:inherit;font:inherit;cursor:pointer}"
         ".acts [hidden]{display:none}.item .src{color:var(--mut);font-size:.875rem;overflow-wrap:anywhere}")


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


def write(out, records, css, home_icon, look_icon, look_js):
    """Write every text item under `out` (site/library); returns the files, relative to it."""
    out, files = Path(out), []
    for record, folder in records:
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
