"""Replace inline Phosphor SVG chrome (viewBox 0 0 256 256) with Tabler outline in source files.
  python builder/convert_phosphor_tabler.py --check   report files still using Phosphor chrome
  python builder/convert_phosphor_tabler.py --write   rewrite sources in place
Fingerprints paths in builder/icons/phosphor/ (run fetch_icons.py locally if matching is thin).
"""
import argparse, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PACK_PH = os.path.join(HERE, "icons", "phosphor")
PACK_TB = os.path.join(HERE, "icons", "tabler")
ROOT = os.path.dirname(HERE)

SVG256 = re.compile(
    r"<svg\b([^>]*)\bviewBox\s*=\s*[\"']0\s+0\s+256\s+256[\"']([^>]*)>(.*?)</svg>",
    re.I | re.S,
)
SYM256 = re.compile(
    r"<symbol\b([^>]*)\bviewBox\s*=\s*[\"']0\s+0\s+256\s+256[\"']([^>]*)>(.*?)</symbol>",
    re.I | re.S,
)
PATH_D = re.compile(r'\bd\s*=\s*"([^"]+)"')


def _paths_key(fragment):
    return tuple(PATH_D.findall(fragment))


def _load_fingerprints():
    out = {}
    for sub in ("regular", "fill"):
        d = os.path.join(PACK_PH, sub)
        if not os.path.isdir(d):
            continue
        for fn in os.listdir(d):
            if not fn.endswith(".svg"):
                continue
            name = fn.replace("-fill.svg", "").replace(".svg", "")
            raw = open(os.path.join(d, fn), encoding="utf-8").read()
            key = _paths_key(raw)
            if key:
                out[key] = name
                if len(key) == 1:
                    out.setdefault((key[0],), name)
    return out


def _load_maps():
    chrome = json.load(open(os.path.join(PACK_TB, "map_phosphor_chrome.json"), encoding="utf-8"))["phosphor"]
    import fetch_tabler

    tb = {}
    for slug in set(chrome.values()):
        p = os.path.join(PACK_TB, "outline", slug + ".svg")
        if not os.path.isfile(p):
            raise SystemExit("Tabler icon missing (run fetch_tabler.py): " + slug)
        tb[slug] = fetch_tabler.inner(open(p, "rb").read())
    return chrome, tb


def _attrs_keep(pre, post):
    blob = pre + post
    cls = []
    m = re.search(r'\bclass\s*=\s*"([^"]*)"', blob, re.I)
    if m:
        cls = [c for c in m.group(1).split() if c not in ("r", "f", "ph-off", "ph-on")]
    wh = []
    for a in ("width", "height"):
        m = re.search(r'\b%s\s*=\s*"([^"]+)"' % a, blob, re.I)
        if m:
            wh.append('%s="%s"' % (a, m.group(1)))
    parts = ['class="tb' + (" " + " ".join(cls) if cls else "") + '"', 'viewBox="0 0 24 24"']
    parts.extend(wh)
    for a in ("aria-hidden", "focusable", "role"):
        m = re.search(r'\b%s\s*=\s*"([^"]+)"' % a, blob, re.I)
        if m:
            parts.append('%s="%s"' % (a, m.group(1)))
    if not any(p.startswith("aria-hidden") for p in parts):
        parts.append('aria-hidden="true"')
    if not any(p.startswith("focusable") for p in parts):
        parts.append('focusable="false"')
    return " ".join(parts)


def _resolve_name(inner, fp, report):
    if "<use " in inner and not PATH_D.search(inner):
        return None
    key = _paths_key(inner)
    if not key:
        report.add("empty-inner")
        return None
    name = fp.get(key) or fp.get((key[0],))
    if not name:
        report.add("unknown-path")
        return None
    return name


def _make_tabler(tag, pre, post, inner, chrome, tb, fp, report):
    name = _resolve_name(inner, fp, report)
    if not name:
        return None
    slug = chrome.get(name)
    if not slug:
        report.add("unmapped:" + name)
        return None
    geom = tb[slug]
    if tag == "symbol":
        idm = re.search(r'\bid\s*=\s*"([^"]+)"', pre + post, re.I)
        ident = (' id="%s"' % idm.group(1)) if idm else ""
        return "<symbol%s viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\">%s</symbol>" % (ident, geom)
    return "<svg " + _attrs_keep(pre, post) + ">" + geom + "</svg>"


def _convert_text(text, chrome, tb, fp, report):
    changed = 0
    out = text

    def repl_factory(tag):
        def repl(m):
            nonlocal changed
            repl_text = _make_tabler(tag, m.group(1), m.group(2), m.group(3), chrome, tb, fp, report)
            if not repl_text:
                return m.group(0)
            changed += 1
            return repl_text
        return repl

    out = SYM256.sub(repl_factory("symbol"), out)
    out = SVG256.sub(repl_factory("svg"), out)
    # Wrappers that only <use> a converted symbol: keep the reference, fix the grid.
    out = re.sub(
        r"<svg\b([^>]*)\bviewBox\s*=\s*[\"']0\s+0\s+256\s+256[\"']([^>]*)>\s*<use\s",
        lambda m: "<svg class=\"tb\" viewBox=\"0 0 24 24\" aria-hidden=\"true\" focusable=\"false\"><use ",
        out,
        flags=re.I,
    )
    return out, changed


def _targets():
    for folder, ext in (("sources/apps", ".html"), ("sources/method", ".html"), ("sources/engine", ".js")):
        base = os.path.join(ROOT, folder)
        if not os.path.isdir(base):
            continue
        for dirpath, _, files in os.walk(base):
            for fn in files:
                if fn.endswith(ext):
                    yield os.path.join(dirpath, fn)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    if not args.write and not args.check:
        ap.print_help()
        return 2
    fp = _load_fingerprints()
    chrome, tb = _load_maps()
    report = set()
    bad_files = []
    total = 0
    for path in _targets():
        text = open(path, encoding="utf-8", errors="replace").read()
        if "256" not in text:
            continue
        new, n = _convert_text(text, chrome, tb, fp, report)
        total += n
        if re.search(r"viewBox\s*=\s*[\"']0\s+0\s+256\s+256", new, re.I):
            bad_files.append(path)
        if args.write and n:
            open(path, "w", encoding="utf-8", newline="\n").write(new)
    print("converted instances:", total)
    if report:
        print("report:", ", ".join(sorted(report)))
    if bad_files:
        print("files still containing 256 viewBox:", len(bad_files))
        for p in bad_files:
            print(" ", os.path.relpath(p, ROOT))
    if args.check and bad_files:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())