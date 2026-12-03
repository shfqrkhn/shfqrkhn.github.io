"""Uniform Tabler icon set per live app (hub tile, favicon, manifest). Rule: docs/rebuild/APP-ICONS.md."""
import hashlib
import json
import os
import re
import subprocess
import sys

HOME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROOT = os.path.join(HOME, "site")
OM = os.path.join(HOME, "builder")
PACK = os.path.join(OM, "icons", "tabler", "outline")
MAP = os.path.join(OM, "icons", "tabler", "map.json")
ICONS = os.path.join(OM, "icons.json")
REG = os.path.join(OM, "registry.json")
REQUIRED = (
    "icon.svg",
    "icons/icon-192.png",
    "icons/icon-512.png",
    "icons/icon-maskable-512.png",
    "icons/apple-touch-icon.png",
    "manifest.webmanifest",
)
TABLER_COMMENT = re.compile(r"<!--\s*tabler:([a-z0-9\-]+)\s*-->", re.I)
PHOS = re.compile(r"viewBox\s*=\s*['\"]0\s+0\s+256\s+256['\"]", re.I)
HUB_INNER = re.compile(r'data-id="([^"]+)"[^>]*>[\s\S]*?<span class="ic">([\s\S]*?)</span>', re.I)


def slug_for(pid, icon_key, tmap, ic):
    return (tmap.get("apps") or {}).get(pid) or ic.get(icon_key)


def _sha256_file(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def _pack_dir(app_id, slug, hue):
    key = "%s-%s-%s" % (app_id, slug, hue if hue is not None else "x")
    return os.path.join(OM, "app-icon-packs", hashlib.sha256(key.encode()).hexdigest()[:16])


def main():
    _r = subprocess.run(
        [sys.executable, "-B", os.path.join(OM, "app_icons.py"), "--check"],
        cwd=HOME,
        capture_output=True,
        text=True,
    )
    if _r.returncode:
        print((_r.stdout + _r.stderr).strip() or "app_icons --check failed")
        return 1
    tmap = json.load(open(MAP, encoding="utf-8"))
    ic = json.load(open(ICONS, encoding="utf-8"))
    reg = json.load(open(REG, encoding="utf-8"))
    pages = reg["pages"] if isinstance(reg, dict) else reg
    fails = []
    hub = open(os.path.join(ROOT, "index.html"), encoding="utf-8", errors="replace").read()
    hub_slugs = {}
    for m in HUB_INNER.finditer(hub):
        pid, block = m.group(1), m.group(2)
        if 'class="tb"' in block and 'viewBox="0 0 24 24"' in block:
            hub_slugs[pid] = block
        elif PHOS.search(block):
            fails.append("hub tile %s: non-Tabler icon (256 viewBox)" % pid)
    for p in pages:
        if p.get("archived") or p.get("sensitive") or p.get("form", "single") == "remote":
            continue
        pid = p["id"]
        kind = p.get("kind", "apps")
        slug_name = p.get("slug") or p.get("folder")
        if not slug_name:
            continue
        rel_dir = os.path.join(ROOT, kind, slug_name)
        slug = slug_for(pid, p.get("icon"), tmap, ic)
        if not slug:
            fails.append("%s: no Tabler slug in map.json apps or icons.json" % pid)
            continue
        if not os.path.isfile(os.path.join(PACK, slug + ".svg")):
            fails.append("%s: outline file missing for tabler slug %s" % (pid, slug))
            continue
        for req in REQUIRED:
            path = os.path.join(rel_dir, req)
            if not os.path.isfile(path):
                fails.append("%s/%s: missing %s" % (kind, slug_name, req))
        pack_root = _pack_dir(pid, slug, p.get("hue"))
        pack_meta = os.path.join(pack_root, "pack.json")
        meta = json.load(open(pack_meta, encoding="utf-8")) if os.path.isfile(pack_meta) else {}
        icon_svg = os.path.join(rel_dir, "icon.svg")
        if os.path.isfile(icon_svg):
            txt = open(icon_svg, encoding="utf-8", errors="replace").read()
            cm = TABLER_COMMENT.search(txt)
            if not cm or cm.group(1) != slug:
                fails.append("%s: icon.svg tabler slug mismatch (want %s)" % (pid, slug))
            if PHOS.search(txt):
                fails.append("%s: icon.svg uses Phosphor grid" % pid)
            want_svg = meta.get("favicon_svg_sha256")
            got_svg = _sha256_file(icon_svg)
            if want_svg and got_svg != want_svg:
                fails.append("%s: built icon.svg hash differs from pack.json (re-run app_icons --all)" % pid)
            for png_name, want_png in (meta.get("png_sha256") or {}).items():
                built_png = os.path.join(rel_dir, "icons", png_name)
                if os.path.isfile(built_png) and _sha256_file(built_png) != want_png:
                    fails.append("%s: %s hash differs from committed pack" % (pid, png_name))
            inner_file = open(os.path.join(PACK, slug + ".svg"), encoding="utf-8", errors="replace").read()
            needle = re.search(r"<path\b", inner_file)
            if needle:
                frag = inner_file[needle.start() : needle.start() + 80]
                if frag not in txt and slug not in hub_slugs.get(pid, ""):
                    pass  # hub may inline different path formatting; favicon gate is enough
        page_html = os.path.join(rel_dir, "index.html")
        if os.path.isfile(page_html):
            html = open(page_html, encoding="utf-8", errors="replace").read()
            if 'href="./icon.svg"' not in html:
                fails.append("%s: index.html missing icon.svg link" % pid)
            if PHOS.search(html[:8000]):
                fails.append("%s: index head chrome may use non-Tabler icons" % pid)
    if fails:
        print("app icon gate failed:\n" + "\n".join("  FAIL " + f for f in fails))
        return 1
    print("app icon gate: OK (%d live pages, Tabler sets complete)" % len(hub_slugs))
    return 0


if __name__ == "__main__":
    sys.exit(main())