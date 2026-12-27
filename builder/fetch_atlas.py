"""Make sources/vendor/bodyparts3d/, the meshes of Anatomy Armadillo (3D body atlas), from a local copy of
https://github.com/ashemag/human-atlas at COMMIT (its public/models folder; no code of that project is run or copied).
  python -I builder/fetch_atlas.py <path to human-atlas/public/models>
The geometry is BodyParts3D 4.0, CC BY 4.0. Kept: bones, muscles and organs. Left out: vessels, lymph, skin and connective tissue.
Each group file is, mesh after mesh: int16 x, y, z per vertex (metres * 16000), then uint16 triangle corners."""
import array, gzip, json, os, sys

COMMIT = "1c38bf3"
SCALE = 16000
GROUPS = {"bones": ("skeletal",), "muscles": ("muscular",),
          "organs": ("cardiac", "digestive", "respiratory", "urinary", "reproductive", "endocrine", "nervous", "sensory")}
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sources", "vendor", "bodyparts3d")


def take(kind, raw, start, count):
    out = array.array(kind)
    out.frombytes(raw[start:start + count * out.itemsize])
    assert len(out) == count and sys.byteorder == "little"
    return out


def main(folder):
    with open(os.path.join(folder, "atlas.json"), encoding="utf-8") as fh:
        atlas = json.load(fh)
    def group_of(part):
        if "retinaculum" in part["name"].lower():  # wrist and ankle bands the source files under organs
            return "muscles"
        return next((g for g, systems in GROUPS.items() if part["system"] in systems), None)
    chunks = []
    for number in range(len(atlas["chunks"])):
        with open(os.path.join(folder, "body-%d.bin" % number), "rb") as fh:
            chunks.append(fh.read())
    os.makedirs(OUT, exist_ok=True)
    index = {}
    for group in GROUPS:
        blob, parts = bytearray(), []
        for part in sorted((p for p in atlas["parts"] if group_of(p) == group), key=lambda p: (p["name"], p["id"])):
            raw, nv, ni = chunks[part["chunk"]], part["vertexCount"], part["indexCount"]
            points = take("f", raw, part["positions"], nv * 3)
            corners = take("I", raw, part["indices"], ni)
            assert nv <= 65535 and max(corners) < nv
            blob += array.array("h", [round(v * SCALE) for v in points]).tobytes()  # out of range raises
            blob += array.array("H", corners).tobytes()
            parts.append([part["name"], nv, ni])
        with open(os.path.join(OUT, group + ".bin.gz"), "wb") as fh:
            fh.write(gzip.compress(bytes(blob), 9, mtime=0))
        index[group] = parts
        print(group, len(parts), "meshes", os.path.getsize(os.path.join(OUT, group + ".bin.gz")), "bytes")
    with open(os.path.join(OUT, "index.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"scale": SCALE, "groups": index}, fh, separators=(",", ":"))
    with open(os.path.join(OUT, "ATTRIBUTION.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("# Anatomy data\n\nBodyParts3D 4.0, © The Database Center for Life Science, licensed CC BY 4.0.\n\n"
                 "- Licence: https://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html\n"
                 "- Terms: https://creativecommons.org/licenses/by/4.0/\n"
                 "- Taken from the browser-ready meshes in https://github.com/ashemag/human-atlas (commit %s).\n\n"
                 "Changes: that project converted units and axes and simplified the meshes. Here only bones, muscles and organs are\n"
                 "kept, points are rounded to 1/%d metre, and the files are regrouped and compressed by builder/fetch_atlas.py.\n\n"
                 "An adult male reference body, not every structure or variation. For learning, not a clinical tool.\n" % (COMMIT, SCALE))


if __name__ == "__main__":
    main(sys.argv[1])
