"""Rebuild sources/vendor/flexxfiles-pics.js from a copy of bryllim/workout-guide (art CC BY-SA 4.0, credit in the app).

    python builder/make_flexx_pics.py <unpacked repo at PACK_COMMIT>

Takes the first and last frame of each drawing whose name is the same exercise as one in FlexxFiles, resized to 192 px WebP.
A wrong picture is worse than none, so names must match word for word (equipment may be added; ALIASES lists the rest)."""
import base64, io, json, os, re, sys
from PIL import Image

PACK_COMMIT = "aac599224bb9780305239607ef98540b7e0ce389"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(ROOT, "sources", "apps", "APPS-LIFE-FlexxFiles-v2.7.0.html")
OUT = os.path.join(ROOT, "sources", "vendor", "flexxfiles-pics.js")
STILLS = os.path.join(ROOT, "builder", "flexx_stills.json")  # planned lifts with no drawing: made by make_flexx_stills.py
ALIASES = {
    "Smith Bench Press": "smith-machine-bench-press", "Smith Squat": "smith-machine-squat", "Low Step-Up": "step-up",
    # checked by eye against the picture and the app's equipment note
    "Chest Press": "machine-chest-press", "Shoulder Press": "seated-dumbbell-press", "Seated DB Press": "seated-dumbbell-press",
    "DB Bench Press": "dumbbell-bench-press", "DB RDL": "dumbbell-romanian-deadlift", "Incline DB Press": "incline-dumbbell-press",
    "45-Degree Back Extension": "back-extension", "Neutral-Grip Pulldown": "close-grip-lat-pulldown",
}


def words(name):
    found = re.findall(r"[a-z0-9]+", name.lower().replace("-", " "))
    return frozenset(w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w for w in found)


def app_names():
    text = open(APP, encoding="utf-8").read().replace("\r", "")
    library = json.loads(re.search(r'id="exlib-content">(.*?)</script>', text, re.S).group(1))
    names = {x["name"] for x in library} | set(re.findall(r'"name": "([^"]+)"', text))
    names |= set(re.findall(r'\n\s+"([A-Z][^"\n]+)": "(?:total|each|bodyweight|assist|added|per side|pair|single)[^"]*"', text))
    for block in re.findall(r'"(?:variations|options|alternatives|variants|subs)": \[([^\]]*)\]', text):
        names |= set(re.findall(r'"([^"]+)"', block))
    return sorted(names)


def webp(path):
    out = io.BytesIO()
    Image.open(path).convert("RGBA").resize((192, 192), Image.LANCZOS).save(out, "WEBP", lossless=True, method=6)
    return base64.b64encode(out.getvalue()).decode()


def main(pack):
    base = os.path.join(pack, "packages", "workout-guide")
    manifest = json.load(open(os.path.join(base, "manifest.json"), encoding="utf-8"))
    by_words = {}
    for ex in manifest:
        by_words.setdefault(words(ex["name"]), ex["slug"])
    for ex in manifest:
        gear = (ex.get("equipment") or "").lower()
        if gear in ("barbell", "dumbbell", "cable", "machine", "kettlebell"):
            by_words.setdefault(words(gear + " " + ex["name"]), ex["slug"])
    names, pictures = {}, {}
    for name in app_names():
        slug = ALIASES.get(name) or by_words.get(words(name))
        if not slug:
            continue
        assert re.fullmatch(r"[a-z0-9-]+", slug), slug
        frames = next(x for x in manifest if x["slug"] == slug)["frames"]
        folder = os.path.join(base, "assets", slug)
        pictures.setdefault(slug, [webp(os.path.join(folder, "frame-%d.png" % f["index"])) for f in (frames[0], frames[-1])])
        names[name.lower()] = slug
    stills = json.load(open(STILLS, encoding="utf-8"))
    assert not set(names) & set(stills["names"]), "a drawing now exists: drop its still"
    names.update(stills["names"])
    pictures.update(stills["pictures"])
    body = json.dumps({"names": names, "pictures": pictures}, sort_keys=True, separators=(",", ":"))
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write("/* Exercise drawings: Bryl Lim, workout-guide@%s, from Everkinetic (github.com/everkinetic/data). CC BY-SA 4.0. "
                "Changed: first and last frame, resized to 192 px WebP. Entries named 3d-* are stills of the TalktoFit animations and gym3d machines, MIT. "
                "Made by builder/make_flexx_pics.py. */\n"
                "const FLEXX_PICS=%s;\n" % (PACK_COMMIT[:12], body))
    print(len(names), "names,", len(pictures), "exercises,", os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    main(sys.argv[1])
