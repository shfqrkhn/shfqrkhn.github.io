"""Agent rule 10: hub registry title matches each built page; slug or alias changes need former_names/aliases."""
import json
import os
import re
import sys

HOME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROOT = os.path.join(HOME, "site")
REG = os.path.join(HOME, "builder", "registry.json")
TITLE_RE = re.compile(r"<title[^>]*>([^<]+)</title>", re.I)
OMNI_TITLE = re.compile(r'class="omni-title"[^>]*>([^<]+)<', re.I)
H1_RE = re.compile(r"<h1[^>]*>([^<]+)</h1>", re.I)


def visible_title(html):
    m = OMNI_TITLE.search(html)
    if m:
        return m.group(1).strip()
    m = H1_RE.search(html)
    if m:
        return m.group(1).strip()
    m = TITLE_RE.search(html)
    if m:
        return m.group(1).strip().split("|")[0].strip()
    return ""


def main():
    reg = json.load(open(REG, encoding="utf-8"))
    pages = reg["pages"] if isinstance(reg, dict) else reg
    warns, fails = [], []
    hub = open(os.path.join(ROOT, "index.html"), encoding="utf-8", errors="replace").read()
    for p in pages:
        if p.get("archived") or p.get("form") == "remote":
            continue
        pid = p.get("id", "?")
        title = (p.get("title") or "").strip()
        kind = p.get("kind", "apps")
        slug = p.get("slug")
        if not slug or not title:
            continue
        path = os.path.join(ROOT, kind, slug, "index.html")
        if not os.path.isfile(path):
            continue
        html = open(path, encoding="utf-8", errors="replace").read()
        vis = visible_title(html)
        if vis and vis != title and title not in vis and vis not in title:
            warns.append("%s: registry title %r vs visible %r" % (pid, title, vis))
        hub_pat = 'data-id="%s"' % pid
        if hub_pat in hub:
            chunk = hub[hub.index(hub_pat) : hub.index(hub_pat) + 400]
            if title not in chunk and title.split()[0] not in chunk:
                warns.append("%s: hub tile may not show registry title %r" % (pid, title))
        fn = p.get("former_names") or []
        al = p.get("aliases") or []
        if fn and not al:
            warns.append("%s: former_names without aliases (add kind/slug aliases for redirects)" % pid)
    for w in warns:
        print("WARN " + w)
    if fails:
        print("\n".join("FAIL " + f for f in fails))
        return 1
    print("registry hub gate: OK (%d warns, warn-only until title drift closes)" % len(warns))
    return 0


if __name__ == "__main__":
    sys.exit(main())