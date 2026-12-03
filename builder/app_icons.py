"""One Tabler outline per app: hub tile, favicon SVG (prefers-color-scheme), PNG fallbacks, maskable, manifest.
  python builder/app_icons.py --all     refresh PNG cache (Playwright)
  python builder/app_icons.py --check   verify vendored slugs and cache layout"""
import argparse
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PACK = os.path.join(HERE, "icons", "tabler")
CACHE = os.path.join(HERE, "app-icon-assets")
OUTLINE = os.path.join(PACK, "outline")

LIGHT_BG = "#faf8f4"
LIGHT_STROKE = "#1a2330"
DARK_BG = "#141820"
DARK_STROKE = "#f5f2ea"
ACC_STROKE = "#2a5584"

REQUIRED_FILES = (
    "icon.svg",
    "icons/icon-192.png",
    "icons/icon-512.png",
    "icons/icon-maskable-512.png",
    "icons/apple-touch-icon.png",
    "manifest.webmanifest",
)


def _tabler_inner(slug):
    import fetch_tabler

    path = os.path.join(OUTLINE, slug + ".svg")
    if not os.path.isfile(path):
        raise FileNotFoundError(slug)
    return fetch_tababler_inner(slug, path, fetch_tabler)


def fetch_tababler_inner(slug, path, fetch_tabler):
    return fetch_tabler.inner(open(path, "rb").read())


def favicon_svg(slug, hue, inner):
    h = int(hue) if hue is not None else 200
    plate_light = "hsl(%d 32%% 93%%)" % h
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">'
        "<!-- tabler:%s -->\n"
        "<style>"
        ":root{--plate:%s;--stroke:%s}"
        "@media (prefers-color-scheme:dark){:root{--plate:%s;--stroke:%s}}"
        "</style>"
        '<rect class="plate" width="512" height="512" rx="112" fill="var(--plate)"/>'
        '<g fill="none" stroke="var(--stroke)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
        'transform="translate(128 128) scale(10.6667)">%s</g>'
        "</svg>\n"
    ) % (slug, plate_light, LIGHT_STROKE, DARK_BG, DARK_STROKE, inner)


def any_purpose_svg(slug, hue, inner):
    h = int(hue) if hue is not None else 200
    plate = "hsl(%d 35%% 62%%)" % h
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">'
        '<rect width="512" height="512" rx="112" fill="%s"/>'
        '<g fill="none" stroke="%s" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
        'transform="translate(128 128) scale(10.6667)">%s</g></svg>'
    ) % (plate, ACC_STROKE, inner)


def maskable_svg(slug, hue, inner):
    h = int(hue) if hue is not None else 200
    plate = "hsl(%d 35%% 62%%)" % h
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">'
        '<rect width="512" height="512" fill="%s"/>'
        '<g fill="none" stroke="%s" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
        'transform="translate(160 160) scale(8)">%s</g></svg>'
    ) % (plate, "#ffffff", inner)


def cache_dir(app_id, slug, hue):
    key = "%s-%s-%s" % (app_id, slug, hue if hue is not None else "x")
    return os.path.join(CACHE, hashlib.sha256(key.encode()).hexdigest()[:16])


def sync_playwright_ctx(svg_by_name):
    from playwright.sync_api import sync_playwright

    class Ctx:
        def __enter__(self):
            self.pw = sync_playwright().start()
            self.browser = self.pw.chromium.launch()
            self.shots = []
            for name, svg in svg_by_name.items():
                size = 512 if "512" in name else (180 if "apple" in name else 192)
                transparent = "maskable" not in name and "apple" not in name
                page = self.browser.new_page(viewport={"width": size, "height": size}, device_scale_factor=1)
                body = svg.replace("viewBox", 'width="%d" height="%d" viewBox' % (size, size), 1)
                page.set_content('<html><body style="margin:0;background:transparent">%s</body></html>' % body)
                self.shots.append((name, size, transparent, page))
            return iter(self.shots)

        def __exit__(self, *a):
            self.browser.close()
            self.pw.stop()

    return Ctx()


def ensure_cache(app_id, slug, hue):
    inner = _tabler_inner(slug)
    cache = cache_dir(app_id, slug, hue)
    fav = favicon_svg(slug, hue, inner)
    svg_any = any_purpose_svg(slug, hue, inner)
    svg_mask = maskable_svg(slug, hue, inner)
    os.makedirs(cache, exist_ok=True)
    open(os.path.join(cache, "icon.svg"), "w", encoding="utf-8", newline="\n").write(fav)
    need = {
        "icon-192.png": svg_any,
        "icon-512.png": svg_any,
        "icon-maskable-512.png": svg_mask,
        "apple-touch-icon.png": maskable_svg(slug, hue, inner),
    }
    missing = [n for n in need if not os.path.isfile(os.path.join(cache, n))]
    if missing:
        try:
            with sync_playwright_ctx(need) as it:
                for name, size, transparent, page in it:
                    page.screenshot(
                        path=os.path.join(cache, name),
                        omit_background=transparent,
                        clip={"x": 0, "y": 0, "width": size, "height": size},
                    )
                    page.close()
        except ImportError as exc:
            raise SystemExit(
                "app_icons: Playwright required to raster PNG icons (pip install -r requirements.txt && "
                "playwright install chromium). CI installs this before build.py."
            ) from exc
    manifest = dict(
        id="./",
        name=app_id,
        short_name=app_id,
        start_url="./",
        scope="./",
        display="standalone",
        lang="en",
        background_color=LIGHT_BG,
        theme_color=LIGHT_BG,
        icons=[
            {"src": "./icons/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
            {"src": "./icons/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
            {"src": "./icons/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
            {"src": "./icon.svg", "sizes": "any", "type": "image/svg+xml", "purpose": "any"},
        ],
    )
    open(os.path.join(cache, "manifest.webmanifest"), "w", encoding="utf-8", newline="\n").write(
        json.dumps(manifest, indent=1) + "\n"
    )
    return cache


def install(app_id, slug, hue, page_dir, title):
    cache = ensure_cache(app_id, slug, hue)
    icons_dir = os.path.join(page_dir, "icons")
    os.makedirs(icons_dir, exist_ok=True)
    for name in ("icon.svg", "manifest.webmanifest"):
        shutil_copy(os.path.join(cache, name), os.path.join(page_dir, name))
    for name in ("icon-192.png", "icon-512.png", "icon-maskable-512.png", "apple-touch-icon.png"):
        shutil_copy(os.path.join(cache, name), os.path.join(icons_dir, name))
    mf = json.load(open(os.path.join(page_dir, "manifest.webmanifest"), encoding="utf-8"))
    mf["name"] = title
    mf["short_name"] = (title.split(" ", 1)[0] if title else app_id)[:12]
    open(os.path.join(page_dir, "manifest.webmanifest"), "w", encoding="utf-8", newline="\n").write(
        json.dumps(mf, indent=1) + "\n"
    )


def shutil_copy(src, dest):
    import shutil

    shutil.copyfile(src, dest)


def slug_for_app(app_id, icon_key, tmap, ic):
    return tmap.get("apps", {}).get(app_id) or ic.get(icon_key)


def inject_head_links(raw):
    if b"</head>" not in raw:
        return raw
    raw = re.sub(rb'<link\s+rel=["\']icon["\'][^>]*>\s*', b"", raw, flags=re.I)
    raw = re.sub(rb'<link\s+rel=["\']apple-touch-icon["\'][^>]*>\s*', b"", raw, flags=re.I)
    raw = re.sub(rb'<link\s+rel=["\']manifest["\'][^>]*>\s*', b"", raw, flags=re.I)
    block = (
        b'<link rel="icon" href="./icon.svg" type="image/svg+xml">\n'
        b'<link rel="icon" href="./icons/icon-192.png" sizes="192x192" type="image/png">\n'
        b'<link rel="apple-touch-icon" href="./icons/apple-touch-icon.png">\n'
        b'<link rel="manifest" href="./manifest.webmanifest">\n'
    )
    return raw.replace(b"</head>", block + b"</head>", 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true", help="refresh cache for every registry page")
    ap.add_argument("--check", action="store_true", help="verify slugs only")
    args = ap.parse_args()
    reg = json.load(open(os.path.join(HERE, "registry.json"), encoding="utf-8"))
    pages = reg["pages"] if isinstance(reg, dict) else reg
    ic = json.load(open(os.path.join(HERE, "icons.json"), encoding="utf-8"))
    tmap = json.load(open(os.path.join(PACK, "map.json"), encoding="utf-8"))
    bad = []
    for p in pages:
        if p.get("archived") or p.get("sensitive") or p.get("form", "single") == "remote":
            continue
        pid = p["id"]
        slug = slug_for_app(pid, p.get("icon"), tmap, ic)
        if not slug:
            bad.append("%s: no Tabler slug (icons.json or map.json apps)" % pid)
            continue
        if not os.path.isfile(os.path.join(OUTLINE, slug + ".svg")):
            bad.append("%s: vendored outline missing for %s" % (pid, slug))
            continue
        if args.all:
            hue = p.get("hue")
            ensure_cache(pid, slug, hue)
    if bad:
        print("\n".join("FAIL " + x for x in bad))
        return 1
    if args.check or args.all:
        print("app_icons: OK (%d pages)" % len([p for p in pages if not p.get("archived")]))
    return 0


if __name__ == "__main__":
    sys.exit(main())