"""One forwarding map for retired pages (builder/moved.json).

{"guides/old-page": {"id": "old-page-id", "pin": "course-library", "aliases": ["guides/older"],
                     "to": "library/guides/x", "hash": {"chapter-id": "library/guides/y#section"}, "fragment": "puzzles"}}

An entry does nothing while its page is still in the registry: GitHub serves the real page, so nothing redirects early."""
import html
import json
import os

MOVED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "moved.json")
# what the retiring pages put before a chapter id in the address
PREFIXES = ("r-", "c-", "qz-", "steps-", "chapter/", "read/", "lesson/", "quiz/", "lv-", "gl-", "a-", "level/",
            "glossary/", "activity/", "section/", "part/", "guide/", "chart/", "myth/", "faq/", "plan/")


def load(path=None):
    with open(path or MOVED, encoding="utf-8") as f:
        return json.load(f)


def _gone(table, live):
    return [(key, e) for key, e in table.items() if key not in live]


def problems(table, live, targets, anchors=None):
    """anchors: page -> its ids. A destination that names a #fragment must find it there."""
    out = []
    for key, e in table.items():
        if not e.get("id") or not e.get("to"):
            out.append("%s: needs an id and a destination" % key)
            continue
        for dest in [e["to"]] + list(e.get("hash", {}).values()):
            page = dest.split("#")[0]
            if page == key or page in table and page not in live:
                out.append("%s: forwards to a retired page (%s)" % (key, page))
            elif page not in targets:
                out.append("%s: no page at %s" % (key, page))
            elif anchors is not None and "#" in dest and dest.split("#", 1)[1] not in anchors.get(page, ()):
                out.append("%s: no such part %s" % (key, dest))
    return out


def forwards(table, live):
    """Old address -> destination, with the flat forms the builder has always forwarded."""
    out = {}
    for key, e in _gone(table, live):
        value = {"to": e["to"], "hash": e.get("hash", {})}
        if e.get("fragment"):
            value["fragment"] = e["fragment"]
        for old in [key] + e.get("aliases", []):
            if old not in live:
                out[old] = value
                out.setdefault(old.split("/")[-1], value)
    return out


def retired(table, live):
    """Slugs whose saved offline copies the worker deletes. A mode's copy is named after its whole address."""
    gone = [old for key, e in _gone(table, live) for old in [key] + e.get("aliases", []) if old not in live]
    modes = [old.replace("/", "_").replace("-", "_") for old in gone if old.count("/") == 2 or old.startswith("library/")]
    return sorted({old.split("/")[-1] for old in gone} | set(modes))


def pins(table, live):
    return {e["id"]: e["pin"] for _, e in _gone(table, live) if e.get("pin")}


def retired_rows(table, live):
    """Names the hub keeps offering Back up and Reset for while a retired page's data is still on the device."""
    return [{"id": e["id"], "title": e["title"]} for _, e in _gone(table, live) if e.get("title")]


def stubs(table, live):
    """Retired pages other tools read without JavaScript: old address -> destination page."""
    return {key: e["to"].split("#")[0] for key, e in _gone(table, live) if e.get("stub")}


def stub_page(to, script, script_hash):
    """A real page at the old address. The script keeps the part after #; without it, the link and the refresh work."""
    url = html.escape("/%s/" % to)
    return ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src \'%s\'; base-uri \'none\'; form-action \'none\'">'
            '<meta name="description" content="This page has moved to its new address shown below.">'
            '<noscript><meta http-equiv="refresh" content="0; url=%s"></noscript><meta name="robots" content="noindex"><title>Moved</title></head>'
            '<body><main><h1>This page moved</h1><p>It is now at <a href="%s">%s</a>.</p></main><script>%s</script></body></html>\n'
            % (script_hash, url, url, url, script))


def nf_script(mapping):
    """The redirect part of the 404 page. A plain string value is an alias; an object is a retired page."""
    destinations = []
    destination_ids = {}
    packed = {}
    for key, value in mapping.items():
        if isinstance(value, dict):
            encoded = json.dumps(value, separators=(",", ":"), sort_keys=True)
            if encoded not in destination_ids:
                destination_ids[encoded] = len(destinations)
                destinations.append(value)
            packed[key] = destination_ids[encoded]
        else:
            packed[key] = value
    return (
        '(function(){var d=%s,m=%s,h=Object.prototype.hasOwnProperty,s=location.pathname.split("/").filter(Boolean),k=s.slice(0,2).join("/"),j=s.slice(0,3).join("/"),'
        'x=h.call(m,j)?m[j]:h.call(m,k)?m[k]:h.call(m,s[0])?m[s[0]]:"";if(x==="")return;var t=typeof x==="number"?d[x]:x,u=t,f=location.hash;'
        'if(typeof t==="object"){u=t.to;var id=f.slice(1).replace(/^(?:%s)/,"");'
        'if(h.call(t.hash,id)){var v=t.hash[id],i=v.indexOf("#");u=i<0?v:v.slice(0,i);f=i<0?"#"+id:v.slice(i)}'
        'else if(!f&&t.fragment)f="#"+t.fragment}location.replace("/"+u+"/"+location.search+f)})();'
        % (json.dumps(destinations, separators=(",", ":")), json.dumps(packed, separators=(",", ":")),
           "|".join(p.replace("/", "\\/") for p in PREFIXES))
    )


def pin_script(moves):
    """Rewrites the hub's saved pins once: a retired tile's id becomes its new home's id."""
    return (
        '(function(m){var h=Object.prototype.hasOwnProperty,K="hub.yours.v1";function to(id){return h.call(m,id)?m[id]:id}'
        'try{var s=JSON.parse(localStorage.getItem(K)),changed=false;if(!s||s.schemaVersion!==1)return;'
        'var pins=[],recent=[],seen={};(s.pins||[]).forEach(function(id){var n=to(id);if(n!==id)changed=true;if(pins.indexOf(n)<0)pins.push(n)});'
        '(s.recent||[]).forEach(function(r){if(!r||typeof r.id!=="string")return;var n=to(r.id);if(n!==r.id)changed=true;'
        'if(seen[n]){if(String(r.at||"")>String(seen[n].at||""))seen[n].at=r.at;return}seen[n]={id:n,at:r.at};recent.push(seen[n])});'
        'if(changed)localStorage.setItem(K,JSON.stringify({schemaVersion:1,pins:pins,recent:recent}))}catch(e){}})(%s);'
        % json.dumps(moves, separators=(",", ":"), sort_keys=True)
    )
