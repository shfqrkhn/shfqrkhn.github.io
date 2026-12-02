"""Vendor the Tabler Icons (MIT) outline SVGs that builder/icons/tabler/map.json names, from one pinned upstream commit.
  python builder/fetch_tabler.py          download missing icons, verify, write manifest.json
  python builder/fetch_tabler.py --check  verify the vendored files only (no network); the build runs the same check
Every file is fetched from raw.githubusercontent.com/tabler/tabler-icons/<commit>/icons/outline/<slug>.svg, checked by the safe parser
below (only reviewed geometry elements and attributes; no scripts, events, foreignObject, external references, styles or entities) and
recorded with the SHA-256 of its original bytes. The LICENSE is checked against its pinned git blob id. Existing files are never changed."""
import hashlib, json, os, re, sys, urllib.request
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
PACK = os.path.join(HERE, "icons", "tabler")
NS = "{http://www.w3.org/2000/svg}"
ELEMS = {"svg", "path", "circle", "ellipse", "line", "polyline", "polygon", "rect", "g"}
ROOT_ATTRS = {"xmlns", "width", "height", "viewBox", "fill", "stroke", "stroke-width", "stroke-linecap", "stroke-linejoin", "class"}
GEOM_ATTRS = {"d", "cx", "cy", "r", "rx", "ry", "x", "y", "x1", "y1", "x2", "y2", "width", "height", "points", "stroke", "fill", "transform"}
NUMS = re.compile(r"^[0-9eE.,\s+\-]*$")
PATHD = re.compile(r"^[MmLlHhVvCcSsQqTtAaZz0-9eE.,\s+\-]*$")


def inner(raw):
    """Validate one Tabler outline SVG and return its inner geometry, without the invisible 24x24 bounding path. Raises ValueError."""
    txt = re.sub(r"<!--(?:(?!--).)*-->", "", raw.decode("utf-8"), flags=re.S)  # upstream metadata comments; anything else starting <! (doctype, entity) is refused before parsing
    if re.search(r"<!|<\?xml-stylesheet|&|javascript:|url\(|href", txt, re.I):
        raise ValueError("doctype, entity, stylesheet or reference")
    root = ET.fromstring(txt)
    if root.tag != NS + "svg" or root.get("viewBox") != "0 0 24 24":
        raise ValueError("not a 24 x 24 svg")
    for k in root.attrib:
        if k not in ROOT_ATTRS:
            raise ValueError("root attribute " + k)
    out = []
    for el in root.iter():
        if el is root:
            continue
        tag = el.tag[len(NS):] if el.tag.startswith(NS) else el.tag
        if tag not in ELEMS or tag == "svg":
            raise ValueError("element " + tag)
        if (el.text or "").strip() or (el.tail or "").strip():
            raise ValueError("text content")
        for k, v in el.attrib.items():
            if k not in GEOM_ATTRS or k.startswith("on"):
                raise ValueError("attribute " + k)
            if k in ("stroke", "fill") and v not in ("none", "currentColor"):
                raise ValueError("paint " + v)
            if k == "d" and not PATHD.match(v) or k not in ("d", "stroke", "fill", "transform") and not NUMS.match(v):
                raise ValueError("value of " + k)
            if k == "transform" and not re.match(r"^(rotate|translate|scale|matrix)\([0-9eE.,\s+\-]*\)(\s+(rotate|translate|scale|matrix)\([0-9eE.,\s+\-]*\))*$", v):
                raise ValueError("transform")
        if tag == "path" and el.get("stroke") == "none" and el.get("d", "").replace(" ", "") in ("M00h24v24H0z", "M0 0h24v24H0z".replace(" ", "")):
            continue  # the upstream invisible bounding box
        if tag == "g":
            raise ValueError("group (not used by outline icons)")
        attrs = "".join(' %s="%s"' % (k, v) for k, v in el.attrib.items())
        out.append("<%s%s/>" % (tag, attrs))
    if not out:
        raise ValueError("no geometry")
    return "".join(out)


def slugs():
    m = json.load(open(os.path.join(PACK, "map.json"), encoding="utf-8"))
    need = set(m["apps"].values()) | set(m["groups"].values()) | set(m["ui"].values())
    chrome_path = os.path.join(PACK, "map_phosphor_chrome.json")
    if os.path.isfile(chrome_path):
        chrome = json.load(open(chrome_path, encoding="utf-8"))
        need |= set(chrome.get("phosphor", {}).values())
    return m, sorted(need)


def check():
    """The build's offline check: every mapped slug is vendored, matches its recorded SHA-256 and passes the parser. Returns a list of problems."""
    m, need = slugs()
    bad = []
    try:
        man = json.load(open(os.path.join(PACK, "manifest.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return ["manifest.json missing: run builder/fetch_tabler.py"]
    if man.get("commit") != m["commit"]:
        bad.append("manifest commit differs from map.json")
    lic = os.path.join(PACK, "LICENSE")
    if not os.path.isfile(lic) or blob(open(lic, "rb").read()) != m["license_blob"]:
        bad.append("LICENSE missing or not the pinned blob")
    for s in need:
        f = os.path.join(PACK, "outline", s + ".svg")
        if not os.path.isfile(f):
            bad.append("icon %s not vendored (run builder/fetch_tabler.py)" % s); continue
        raw = open(f, "rb").read()
        if hashlib.sha256(raw).hexdigest() != man.get("files", {}).get(s):
            bad.append("icon %s does not match its recorded SHA-256" % s); continue
        try:
            inner(raw)
        except (ValueError, ET.ParseError) as e:
            bad.append("icon %s refused: %s" % (s, e))
    return bad


def blob(b):
    return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()


def get(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        data = r.read(200_001)
    if len(data) > 200_000:
        raise ValueError("file too large: " + url)
    return data


def main():
    if "--check" in sys.argv:
        bad = check()
        print("\n".join(bad) or "tabler icons: all vendored files verified")
        return 1 if bad else 0
    m, need = slugs()
    base = "https://raw.githubusercontent.com/tabler/tabler-icons/%s/" % m["commit"]
    os.makedirs(os.path.join(PACK, "outline"), exist_ok=True)
    lic = os.path.join(PACK, "LICENSE")
    if not os.path.isfile(lic):
        data = get(base + "LICENSE")
        if blob(data) != m["license_blob"]:
            sys.exit("refused: LICENSE does not match the pinned blob id")
        open(lic, "wb").write(data)
    manp = os.path.join(PACK, "manifest.json")
    man = json.load(open(manp, encoding="utf-8")) if os.path.isfile(manp) else {}
    files = man.get("files", {})
    added = 0
    for s in need:
        if not re.match(r"^[a-z0-9-]+$", s):
            sys.exit("refused: unsafe slug " + s)
        f = os.path.join(PACK, "outline", s + ".svg")
        if not os.path.isfile(f):
            data = get(base + "icons/outline/%s.svg" % s)
            try:
                inner(data)
            except (ValueError, ET.ParseError) as e:
                sys.exit("refused %s: %s" % (s, e))
            open(f, "wb").write(data); added += 1
        files[s] = hashlib.sha256(open(f, "rb").read()).hexdigest()
    files = {k: files[k] for k in sorted(files) if k in need}
    json.dump(dict(provider="tabler", release=m["release"], commit=m["commit"], source="https://github.com/tabler/tabler-icons", path="icons/outline/<slug>.svg",
                   license="MIT", license_blob=m["license_blob"], files=files), open(manp, "w", encoding="utf-8", newline="\n"), indent=1)
    bad = check()
    print("Tabler Icons %s: %d added, %d vendored%s" % (m["release"], added, len(files), ("; " + "; ".join(bad)) if bad else ", all verified"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
