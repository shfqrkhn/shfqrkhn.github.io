"""Patch embedded JS icon tables to Tabler geometry (PennyPlanner, MeepleMentor, small string fixes)."""
import json, os, re, sys, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fetch_tabler

ROOT = os.path.dirname(HERE)
PACK = os.path.join(HERE, "icons", "tabler")
CHROME = json.load(open(os.path.join(PACK, "map_phosphor_chrome.json"), encoding="utf-8"))["phosphor"]
TB = {}
for slug in set(CHROME.values()):
    p = os.path.join(PACK, "outline", slug + ".svg")
    if os.path.isfile(p):
        TB[slug] = fetch_tabler.inner(open(p, "rb").read())


def _load_fp():
    fp = {}
    for sub in ("regular", "fill"):
        d = os.path.join(HERE, "icons", "phosphor", sub)
        if not os.path.isdir(d):
            continue
        for fn in os.listdir(d):
            if not fn.endswith(".svg"):
                continue
            name = fn.replace("-fill.svg", "").replace(".svg", "")
            raw = open(os.path.join(d, fn), encoding="utf-8").read()
            paths = tuple(re.findall(r'\bd\s*=\s*"([^"]+)"', raw))
            if paths:
                fp[paths] = name
                if len(paths) == 1:
                    fp[(paths[0],)] = name
    return fp


FP = _load_fp()

MEEPLE_SLUG = {
    "search": "search", "back": "arrow-left", "mark": "bookmark", "check": "check", "x": "x",
    "home": "home", "help": "help-circle", "down": "download", "up": "upload", "trash": "trash",
    "undo": "arrow-back-up", "eye": "eye", "lock": "lock", "list": "list",
}

FFP_SLUG = {
    "plus": "plus", "edit": "pencil", "trash": "trash", "down": "download", "up": "upload",
    "rules": "list-check", "tag": "tag", "swap": "arrows-exchange", "warn": "alert-triangle",
    "home": "home", "wallet": "wallet", "list": "list", "target": "target", "chart": "chart-line",
    "cal": "calendar", "gear": "settings", "flag": "flag", "card": "credit-card", "inbox": "inbox", "box": "package",
}


def _path_to_tabler(d):
    name = FP.get((d,)) or FP.get(tuple(re.findall(r'd="([^"]+)"', '<path d="' + d + '">')))
    if name and name in CHROME:
        return TB[CHROME[name]]
    return None


def patch_meeple():
    path = os.path.join(ROOT, "sources/apps/APPS-GUID-MeepleMentor-v14.5.14.html")
    h = open(path, encoding="utf-8").read()
    block = re.search(r"const ICONS = \{([^}]+)\};", h, re.S)
    if not block:
        return
    entries = {}
    for m in re.finditer(r"(\w+):\s*\"([^\"]+)\"", block.group(1)):
        key, d = m.group(1), m.group(2)
        slug = MEEPLE_SLUG.get(key)
        inner = TB.get(slug) if slug else _path_to_tabler(d)
        if not inner:
            print("meeple missing", key)
            continue
        entries[key] = inner
    lines = ["const ICONS = {"]
    for k, v in entries.items():
        esc = v.replace("\\", "\\\\").replace('"', '\\"')
        lines.append('  %s: "%s",' % (k, esc))
    lines.append("};")
    h = h[: block.start()] + "\n".join(lines) + h[block.end() :]
    h = h.replace("const ICONS_FILL = { mark:", "const ICONS_FILL = { _unused:")
    h = re.sub(
        r'const Icon = \(\{ name, filled, size = 20 \}\) => h\("svg", \{ width: size, height: size, viewBox: "0 0 256 256"[^;]+;',
        'const Icon = ({ name, size = 20 }) => h("svg", { className: "tb", width: size, height: size, viewBox: "0 0 24 24", "aria-hidden": "true", focusable: "false", dangerouslySetInnerHTML: { __html: ICONS[name] || "" } });',
        h,
    )
    open(path, "w", encoding="utf-8", newline="\n").write(h)


def _penny_path():
    import glob

    paths = sorted(glob.glob(os.path.join(ROOT, "sources/apps/APPS-FINA-PennyPlanner-v*.html")))
    return paths[-1] if paths else None


def patch_penny():
    path = _penny_path()
    if not path:
        return
    h = open(path, encoding="utf-8").read()
    h = h.replace(
        'ffSvg=d=>p.jsx("svg",{viewBox:"0 0 256 256",width:16,height:16,fill:"currentColor","aria-hidden":"true",focusable:"false",children:p.jsx("path",{d})})',
        'ffSvg=g=>p.jsx("svg",{className:"tb",viewBox:"0 0 24 24",width:16,height:16,"aria-hidden":"true",focusable:"false",dangerouslySetInnerHTML:{__html:g}})',
    )
    block = re.search(r"var ffP=(\{.*?\}),ffIc=", h, re.S)
    if not block:
        print("penny: ffP block not found")
        return
    obj = {}
    for key, slug in FFP_SLUG.items():
        if slug not in TB:
            print("penny missing tabler", slug)
            return
        obj[key] = TB[slug]
    repl = "var ffP=" + json.dumps(obj, separators=(",", ":")) + ",ffIc="
    h = h[: block.start()] + repl + h[block.end() :]
    open(path, "w", encoding="utf-8", newline="\n").write(h)


def patch_simple():
    fixes = [
        ("sources/apps/APPS-TOOL-PromptPlayground-v0.6.12.html", 'viewBox="0 0 256 256" fill="currentColor"', 'class="tb" viewBox="0 0 24 24"'),
        ("sources/apps/APPS-LIFE-NoodleNudge-v1.7.10.html", 'viewBox="0 0 256 256" fill="currentColor"', 'class="tb ic" viewBox="0 0 24 24"'),
        ("sources/apps/APPS-WORK-ProjectPopQuiz-v1.7.14.html", "s.setAttribute('viewBox', '0 0 256 256')", "s.setAttribute('viewBox', '0 0 24 24'); s.classList.add('tb')"),
        ("sources/method/TECH-AINT-GH-SourceSifter-v4.5.1.html", 'viewBox="0 0 256 256" fill="currentColor"', 'class="tb" viewBox="0 0 24 24"'),
        ("sources/nesteggninja/NEN-Planner-v10.4.5.html", 'viewBox="0 0 256 256" fill="currentColor"', 'class="tb" viewBox="0 0 24 24"'),
        ("sources/nesteggninja/src/lab.js", 'viewBox="0 0 256 256"', 'class="tb" viewBox="0 0 24 24"'),
    ]
    for rel, a, b in fixes:
        p = os.path.join(ROOT, rel)
        if os.path.isfile(p):
            txt = open(p, encoding="utf-8").read().replace(a, b)
            open(p, "w", encoding="utf-8", newline="\n").write(txt)


def patch_trendtracker():
    path = os.path.join(ROOT, "sources/apps/APPS-TOOL-TrendTracker-v1.5.17.html")
    h = open(path, encoding="utf-8").read()
    markers = [
        ("file-text", "M213.66,82.34"),
        ("upload", "M224,144"),
        ("help-circle", "M140,180"),
    ]
    for slug, marker in markers:
        inner = TB[slug]
        svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="black" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
            + inner
            + "</svg>"
        )
        enc = urllib.parse.quote(svg, safe="")
        h = re.sub(
            r'--m:url\("data:image/svg\+xml,[^"]*' + re.escape(marker[:24]) + r"[^\"]*\"\)",
            '--m:url("data:image/svg+xml,' + enc + '")',
            h,
            count=1,
        )
    open(path, "w", encoding="utf-8", newline="\n").write(h)


PROMPT_ICONS = {
    "home": "home", "help": "help-circle", "up": "upload", "down": "download", "trash": "trash",
    "copy": "copy", "plus": "plus", "x": "x", "undo": "arrow-back-up", "check": "check",
    "doc": "file-text", "look": "sun-moon", "pen": "pencil", "reset": "rotate", "gear": "settings",
    "send": "send", "arrowdown": "arrow-down",
}


def patch_prompt_masks():
    path = os.path.join(ROOT, "sources/apps/APPS-TOOL-PromptPlayground-v0.6.12.html")
    h = open(path, encoding="utf-8").read()

    def repl(m):
        name = m.group(1)
        slug = PROMPT_ICONS.get(name)
        if not slug or slug not in TB:
            return m.group(0)
        inner = TB[slug]
        svg = (
            "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'>"
            + inner
            + "</svg>"
        )
        enc = urllib.parse.quote(svg, safe="")
        return ".i-%s{--m:url(\"data:image/svg+xml,%s\")}" % (name, enc)

    h = re.sub(r"\.i-(\w+)\{--m:url\(\"data:image/svg\+xml,[^\"]+\"\)\}", repl, h)
    open(path, "w", encoding="utf-8", newline="\n").write(h)


if __name__ == "__main__":
    patch_simple()
    patch_meeple()
    patch_penny()
    patch_trendtracker()
    patch_prompt_masks()
    print("patched js icons")