"""One Tabler outline per app: hub tile, favicon SVG (prefers-color-scheme), PNG fallbacks, maskable, manifest.

Committed packs live under builder/app-icon-packs/ (CI copies them; no browser in build.py).
  python builder/app_icons.py --all     rebuild packs (resvg or Playwright raster, maintainer only)
  python builder/app_icons.py --check   verify packs and registry slugs
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PACK = os.path.join(HERE, "icons", "tabler")
PACKS = os.path.join(HERE, "app-icon-packs")
OUTLINE = os.path.join(PACK, "outline")
PNG_NAMES = ("icon-192.png", "icon-512.png", "icon-maskable-512.png", "apple-touch-icon.png")

LIGHT_BG = "#faf8f4"
LIGHT_STROKE = "#1a2330"
DARK_BG = "#141820"
DARK_STROKE = "#f5f2ea"
ACC_STROKE = "#2a5584"


def _sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path):
    return _sha256_bytes(open(path, "rb").read())


def _tabler_inner(slug):
    import fetch_tabler

    path = os.path.join(OUTLINE, slug + ".svg")
    if not os.path.isfile(path):
        raise FileNotFoundError(slug)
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


def pack_dir(app_id, slug, hue):
    key = "%s-%s-%s" % (app_id, slug, hue if hue is not None else "x")
    return os.path.join(PACKS, hashlib.sha256(key.encode()).hexdigest()[:16])


def _raster_resvg(svg, out_path, size):
    resvg = shutil.which("resvg")
    if not resvg:
        return False
    tmp = out_path + ".tmp.svg"
    body = svg.replace("viewBox", 'width="%d" height="%d" viewBox' % (size, size), 1)
    open(tmp, "w", encoding="utf-8", newline="\n").write(body)
    try:
        r = subprocess.run(
            [resvg, tmp, out_path, "-w", str(size), "-h", str(size)],
            capture_output=True,
            text=True,
        )
        return r.returncode == 0 and os.path.isfile(out_path)
    finally:
        if os.path.isfile(tmp):
            os.remove(tmp)


def _raster_playwright(svg_by_name, dest_dir):
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for name, svg in svg_by_name.items():
            size = 512 if "512" in name else (180 if "apple" in name else 192)
            transparent = "maskable" not in name and "apple" not in name
            page = browser.new_page(viewport={"width": size, "height": size}, device_scale_factor=1)
            body = svg.replace("viewBox", 'width="%d" height="%d" viewBox' % (size, size), 1)
            page.set_content('<html><body style="margin:0;background:transparent">%s</body></html>' % body)
            page.screenshot(
                path=os.path.join(dest_dir, name),
                omit_background=transparent,
                clip={"x": 0, "y": 0, "width": size, "height": size},
            )
            page.close()
        browser.close()


def raster_pngs(dest_dir, svg_any, svg_mask, svg_apple):
    need = {
        "icon-192.png": (svg_any, 192, True),
        "icon-512.png": (svg_any, 512, True),
        "icon-maskable-512.png": (svg_mask, 512, False),
        "apple-touch-icon.png": (svg_apple, 180, False),
    }
    ok = True
    for name, (svg, size, _) in need.items():
        if not _raster_resvg(svg, os.path.join(dest_dir, name), size):
            ok = False
            break
    if ok:
        return
    try:
        _raster_playwright({n: need[n][0] for n in need}, dest_dir)
    except ImportError as exc:
        raise SystemExit(
            "app_icons: raster needs resvg on PATH or Playwright (pip install -r requirements.txt && "
            "playwright install chromium); run locally, then commit builder/app-icon-packs/"
        ) from exc


def write_pack_manifest(path, app_id, slug, hue, fav_svg, png_dir):
    meta = {
        "app_id": app_id,
        "slug": slug,
        "hue": hue,
        "favicon_svg_sha256": _sha256_bytes(fav_svg.encode("utf-8")),
        "png_sha256": {_n: _sha256_file(os.path.join(png_dir, _n)) for _n in PNG_NAMES},
    }
    open(path, "w", encoding="utf-8", newline="\n").write(json.dumps(meta, indent=1) + "\n")


def refresh_pack(app_id, slug, hue):
    inner = _tabler_inner(slug)
    dest = pack_dir(app_id, slug, hue)
    os.makedirs(dest, exist_ok=True)
    fav = favicon_svg(slug, hue, inner)
    open(os.path.join(dest, "icon.svg"), "w", encoding="utf-8", newline="\n").write(fav)
    svg_any = any_purpose_svg(slug, hue, inner)
    svg_mask = maskable_svg(slug, hue, inner)
    svg_apple = maskable_svg(slug, hue, inner)
    raster_pngs(dest, svg_any, svg_mask, svg_apple)
    write_pack_manifest(os.path.join(dest, "pack.json"), app_id, slug, hue, fav, dest)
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
    open(os.path.join(dest, "manifest.webmanifest"), "w", encoding="utf-8", newline="\n").write(
        json.dumps(manifest, indent=1) + "\n"
    )


def load_pack(app_id, slug, hue):
    inner = _tabler_inner(slug)
    fav = favicon_svg(slug, hue, inner)
    fav_hash = _sha256_bytes(fav.encode("utf-8"))
    dest = pack_dir(app_id, slug, hue)
    meta_path = os.path.join(dest, "pack.json")
    if not os.path.isfile(meta_path):
        raise FileNotFoundError(
            "%s: missing committed icon pack at %s (run: python builder/app_icons.py --all)" % (app_id, dest)
        )
    meta = json.load(open(meta_path, encoding="utf-8"))
    if meta.get("favicon_svg_sha256") != fav_hash:
        raise ValueError(
            "%s: icon pack stale (tabler slug %s or hue %s changed); run: python builder/app_icons.py --all" % (app_id, slug, hue)
        )
    for name in PNG_NAMES:
        path = os.path.join(dest, name)
        if not os.path.isfile(path):
            raise FileNotFoundError("%s: pack missing %s" % (app_id, name))
        want = (meta.get("png_sha256") or {}).get(name)
        if want and _sha256_file(path) != want:
            raise ValueError("%s: %s hash mismatch pack.json (re-run --all)" % (app_id, name))
    open(os.path.join(dest, "icon.svg"), "w", encoding="utf-8", newline="\n").write(fav)
    if not os.path.isfile(os.path.join(dest, "manifest.webmanifest")):
        raise FileNotFoundError("%s: pack missing manifest.webmanifest" % app_id)
    return dest


def install(app_id, slug, hue, page_dir, title):
    cache = load_pack(app_id, slug, hue)
    icons_dir = os.path.join(page_dir, "icons")
    os.makedirs(icons_dir, exist_ok=True)
    shutil.copyfile(os.path.join(cache, "icon.svg"), os.path.join(page_dir, "icon.svg"))
    shutil.copyfile(os.path.join(cache, "manifest.webmanifest"), os.path.join(page_dir, "manifest.webmanifest"))
    for name in PNG_NAMES:
        shutil.copyfile(os.path.join(cache, name), os.path.join(icons_dir, name))
    mf = json.load(open(os.path.join(page_dir, "manifest.webmanifest"), encoding="utf-8"))
    mf["name"] = title
    mf["short_name"] = (title.split(" ", 1)[0] if title else app_id)[:12]
    open(os.path.join(page_dir, "manifest.webmanifest"), "w", encoding="utf-8", newline="\n").write(
        json.dumps(mf, indent=1) + "\n"
    )


def slug_for_app(app_id, icon_key, tmap, ic):
    return tmap.get("apps", {}).get(app_id) or ic.get(icon_key)


def _csp_allow_shipped_icons(raw):
    """Per-app sources often pin img-src to data: only; shipped pages load ./icon.svg and PNGs."""
    m = re.search(rb'http-equiv=["\']Content-Security-Policy["\'][^>]*content="([^"]*)"', raw, re.I)
    if not m:
        return raw
    csp = m.group(1).decode("utf-8")
    img = re.search(r"img-src\s+([^;]+)", csp)
    if img and "'self'" not in img.group(1):
        csp = csp[: img.start(1)] + "'self' " + img.group(1).strip() + csp[img.end(1) :]
    elif not img:
        csp = csp.rstrip("; ") + "; img-src 'self' data:"
    if re.search(r"manifest-src\s+'none'", csp):
        csp = re.sub(r"manifest-src\s+'none'", "manifest-src 'self'", csp, count=1)
    elif "manifest-src" not in csp:
        csp = csp.rstrip("; ") + "; manifest-src 'self'"
    return raw[: m.start(1)] + csp.encode("utf-8") + raw[m.end(1) :]


def inject_head_links(raw):
    if b"</head>" not in raw:
        return raw
    raw = _csp_allow_shipped_icons(raw)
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


def verify_all_packs():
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
            bad.append("%s: no Tabler slug" % pid)
            continue
        if not os.path.isfile(os.path.join(OUTLINE, slug + ".svg")):
            bad.append("%s: missing outline %s" % (pid, slug))
            continue
        try:
            load_pack(pid, slug, p.get("hue"))
        except (FileNotFoundError, ValueError) as e:
            bad.append(str(e))
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true", help="rebuild committed packs (local raster)")
    ap.add_argument("--check", action="store_true", help="verify packs against current tabler slugs")
    args = ap.parse_args()
    reg = json.load(open(os.path.join(HERE, "registry.json"), encoding="utf-8"))
    pages = reg["pages"] if isinstance(reg, dict) else reg
    ic = json.load(open(os.path.join(HERE, "icons.json"), encoding="utf-8"))
    tmap = json.load(open(os.path.join(PACK, "map.json"), encoding="utf-8"))
    if args.all:
        for p in pages:
            if p.get("archived") or p.get("sensitive") or p.get("form", "single") == "remote":
                continue
            pid = p["id"]
            slug = slug_for_app(pid, p.get("icon"), tmap, ic)
            if not slug:
                print("FAIL %s: no Tabler slug" % pid)
                return 1
            refresh_pack(pid, slug, p.get("hue"))
        args.check = True
    bad = verify_all_packs() if args.check or args.all else []
    if bad:
        print("\n".join("FAIL " + x for x in bad))
        return 1
    if args.check or args.all:
        n = len([p for p in pages if not p.get("archived") and not p.get("sensitive")])
        print("app_icons: OK (%d packs)" % n)
    return 0


if __name__ == "__main__":
    sys.exit(main())