"""Rebuild sources/vendor/talktofit from a copy of cihataykas/talktofit-3d-exercises (MIT; machines from gym3d, MIT).

    python builder/make_talktofit.py <clone at COMMIT> <node_modules holding three THREE and esbuild ESBUILD>

Ships only what FlexxFiles' planned exercises need (FLEXX_3D in the app), packed with gzip, plus one minified
script holding TalktoFit's web player and the parts of three.js it uses. Two changes: the player asks for
"*.bin.gz" and unpacks it, because a static host does not compress these files, and three.js makes its ids with
the browser's crypto.randomUUID() instead of Math.random."""
import gzip
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

COMMIT = "bb23e63eb1ffb52d192842584e12abadb783ffe4"
THREE, ESBUILD = "0.188.0", "0.28.2"
ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "sources/apps/APPS-LIFE-FlexxFiles-v2.7.0.html"
OUT = ROOT / "sources/vendor/talktofit"
SEXES = ("male", "female")
OLD_GET = """async function get(url: string, signal?: AbortSignal) {
  const response = await fetch(url, { signal })
  if (!response.ok) throw new Error(`${response.status} for ${url}`)
  return response
}"""
NEW_GET = """async function get(url: string, signal?: AbortSignal) {
  const packed = url.endsWith('.bin')
  const response = await fetch(packed ? `${url}.gz` : url, { signal })
  if (!response.ok) throw new Error(`${response.status} for ${url}`)
  return packed ? new Response(response.body!.pipeThrough(new DecompressionStream('gzip'))) : response
}"""
UUID = re.compile(r"^function generateUUID\(\) \{.*?^\}", re.M | re.S)


def pack(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    raw = source.read_bytes()
    if source.suffix == ".bin":
        target = target.with_name(target.name + ".gz")
        raw = gzip.compress(raw, 9, mtime=0)
    target.write_bytes(raw)


def clips(repo, ids):
    data = repo / "data"
    wanted = {"skins/%s.jpg" % sex for sex in SEXES}
    for clip_id in ids:
        for sex in SEXES:
            name = "clips/%s-%s.bin" % (clip_id, sex)
            raw = (data / name).read_bytes()
            head = json.loads(raw[8:struct.unpack("<I", raw[4:8])[0]].rstrip(b"\0 "))
            gear = [head.get("prop"), head.get("stationary")] + [p[0] for p in head.get("pieces", [])] + head.get("rigid", [])
            wanted.add(name)
            for folder, item in [("equipment", g) for g in gear if g] + [("rigs", head["rig"])]:
                wanted.update("%s/%s%s" % (folder, item, ext) for ext in (".json", ".bin"))
    for name in sorted(wanted):
        pack(data / name, OUT / name)


def bundle(repo, modules):
    for package, version in (("three", THREE), ("esbuild", ESBUILD)):
        found = json.loads((modules / package / "package.json").read_text("utf-8"))["version"]
        assert found == version, "%s %s is needed, not %s" % (package, version, found)
    with tempfile.TemporaryDirectory() as temp:
        player = Path(temp) / "player"
        shutil.copytree(repo / "web/src/player", player)
        three = Path(temp) / "node_modules/three"  # a patched copy, found before the one in modules
        shutil.copytree(modules / "three", three)
        core = three / "build/three.core.js"
        source, found = UUID.subn("function generateUUID() {\n\treturn crypto.randomUUID();\n}",
                                  core.read_text("utf-8").replace("\r\n", "\n"))
        assert found == 1, "three.js's id maker changed"
        core.write_text(source, "utf-8")
        asset = (player / "asset.ts").read_text("utf-8").replace("\r\n", "\n")
        assert asset.count(OLD_GET) == 1, "the player's loader changed"
        (player / "asset.ts").write_text(asset.replace(OLD_GET, NEW_GET), "utf-8")
        subprocess.run([shutil.which("node"), str(modules / "esbuild/bin/esbuild"), str(player / "index.ts"), "--bundle",
                        "--format=esm", "--minify", "--target=es2022", "--legal-comments=none",
                        "--banner:js=/*! TalktoFit web player and three.js, both MIT; licences beside this file */",
                        "--outfile=" + str(OUT / "player.js")], check=True, env=dict(os.environ, NODE_PATH=str(modules)))


def main(repo, modules):
    head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    assert head == COMMIT, "check out %s first" % COMMIT
    mapping = json.loads(re.search(r"const FLEXX_3D=(\{.*?\});", APP.read_text("utf-8")).group(1))
    ids = sorted(set(mapping.values()))
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    clips(repo, ids)
    catalog = json.loads((repo / "data/catalog.json").read_text("utf-8"))
    catalog = catalog if isinstance(catalog, list) else catalog.get("exercises", list(catalog.values())[0])
    listed = {x["id"]: {"name": x["name"], "muscles": x["muscles"]} for x in catalog if x["id"] in ids}
    assert set(listed) == set(ids), "not in the catalogue: %s" % (set(ids) - set(listed))
    (OUT / "exercises.json").write_bytes((json.dumps(listed, indent=1, sort_keys=True) + "\n").encode())
    for name, source in (("LICENSE-talktofit", repo / "LICENSE"), ("LICENSE-gym3d", repo / "data/equipment/gym3d-LICENSE.txt"),
                         ("LICENSE-three", modules / "three/LICENSE")):
        shutil.copyfile(source, OUT / name)
    bundle(repo, modules)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
