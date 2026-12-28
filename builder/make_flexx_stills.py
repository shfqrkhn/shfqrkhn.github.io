"""Rebuild builder/flexx_stills.json: start and end stills of the 3D figure for planned lifts that no drawing shows.

    python builder/make_flexx_stills.py      (needs a built site/, Playwright and Pillow)

Rendered from the TalktoFit animations and gym3d machines the 3D view already ships, both MIT (credit in the app).
Run builder/make_flexx_pics.py afterwards."""
import base64, functools, http.server, io, json, os, threading
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "builder", "flexx_stills.json")
# FlexxFiles name -> clip of the 3D view
CLIPS = {"Incline Chest Press": "incline-machine-chest-press", "Incline Machine Press": "incline-machine-chest-press"}
SHOW = """async id => {
  const { ExercisePlayer } = await import('./player.js')
  document.body.innerHTML = '<canvas style="width:384px;height:384px;display:block"></canvas>'
  document.body.style.margin = '0'
  const p = window.p = new ExercisePlayer(document.querySelector('canvas'), { data: 'data' })
  await p.load(id, 'male', [])
  p.controls.autoRotate = false
  p.pause()
  return p.frames
}"""
SEEK = "k => new Promise(done => { p.seek(k); requestAnimationFrame(() => requestAnimationFrame(done)) })"


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=os.path.join(ROOT, "site")))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    pictures = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        for clip in sorted(set(CLIPS.values())):
            page = browser.new_page(viewport={"width": 384, "height": 384})
            page.goto("http://127.0.0.1:%d/apps/flexxfiles-workout-log/3d/index.html" % server.server_port)
            frames = page.evaluate(SHOW, clip)
            stills = []
            for frame in (0, frames // 2):  # one repetition per clip: the far point is half way
                page.evaluate(SEEK, frame)
                out = io.BytesIO()
                Image.open(io.BytesIO(page.locator("canvas").screenshot())).convert("RGB").resize((192, 192), Image.LANCZOS).save(
                    out, "WEBP", quality=80, method=6)
                stills.append(base64.b64encode(out.getvalue()).decode())
            pictures["3d-" + clip] = stills
            page.close()
        browser.close()
    server.shutdown()
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"names": {name.lower(): "3d-" + clip for name, clip in CLIPS.items()}, "pictures": pictures},
                  f, sort_keys=True, separators=(",", ":"))
        f.write("\n")
    print(len(pictures), "clips,", os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    main()
