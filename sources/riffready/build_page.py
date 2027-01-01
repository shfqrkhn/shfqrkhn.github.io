"""Build sources/apps/APPS-EDUC-RiffReady-v0.3.0.html from template + vendor blobs.
  python3 sources/riffready/build_page.py
It exits non-zero rather than overwrite a differing page; pass --force to replace it.
Use --reuse-vendor for offline edits with the existing source. A fresh build requires npm install of @coderline/alphatab@1.9.0 (see embed_vendor.py)."""
from __future__ import annotations
import base64
import hashlib
import json
import os
import re
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OM = os.path.join(REPO, "builder")
sys.path.insert(0, OM)
from rename import repair_csp  # noqa: E402
OUT = os.path.join(REPO, "site")
APPS = os.path.join(REPO, "sources", "apps")
RR = os.path.join(REPO, "sources", "riffready")
DIST = os.environ.get(
    "RIFFREADY_NPM",
    "/tmp/riffready-vendor/node_modules/@coderline/alphatab/dist",
)
APP_VERSION = "0.3.0"
DEST = os.path.join(APPS, "APPS-EDUC-RiffReady-v%s.html" % APP_VERSION)
AT_LICENSE_BANNER = (
    "/*! alphaTab 1.9.0 — Mozilla Public License 2.0 (MPL-2.0). "
    "https://github.com/CoderLine/alphaTab SPDX-License-Identifier: MPL-2.0 */\n"
)


def _read(path: str) -> bytes:
    with open(path, "rb") as f:
        return f.read()


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def _tabler_inner(slug: str) -> str:
    p = os.path.join(OM, "icons", "tabler", "outline", slug + ".svg")
    raw = _read(p).decode("utf-8")
    inner = re.search(r"<svg[^>]*>(.*)</svg>", raw, re.S)
    if not inner:
        raise SystemExit("bad tabler icon: " + slug)
    return inner.group(1).strip()


def _sha256_csp(content: str) -> str:
    h = hashlib.sha256(content.replace("\r\n", "\n").encode("utf-8")).digest()
    return "sha256-" + base64.b64encode(h).decode()


def _demo_tex() -> str:
    return open(os.path.join(RR, "fixtures", "demo.alphatex"), encoding="utf-8").read().strip()


def _app_script() -> str:
    return open(os.path.join(RR, "app.js"), encoding="utf-8").read()


def _esbuild(entry: str, out: str, *, iife: bool = False, global_name: str = "") -> str:
    cmd = [
        "npx",
        "--yes",
        "esbuild@0.25.0",
        entry,
        "--bundle",
        "--platform=browser",
        "--legal-comments=none",
        f"--outfile={out}",
    ]
    if iife:
        cmd.extend(["--format=iife", "--global-name=" + global_name])
    else:
        cmd.append("--format=esm")
    subprocess.run(cmd, check=True, capture_output=True)
    return open(out, encoding="utf-8").read()


def _dom_harden_bundle(js: str) -> str:
    """Remove fixable innerHTML clears; prefer textContent for engine CSS. See VENDOR-DOM.md."""
    js = js.replace(
        "this.innerHTML = \"\", this.append(...t2)",
        "for(;this.firstChild;)this.removeChild(this.firstChild);this.append(...t2)",
    )
    js = js.replace(
        "t2.innerHTML = \"\", this.iy.clear()",
        "for(;t2.firstChild;)t2.removeChild(t2.firstChild);this.iy.clear()",
    )
    js = js.replace("s2.innerHTML = t2.cssSource", "s2.textContent = t2.cssSource")
    js = js.replace(
        'e2.innerHTML = "\\n                .at-surface * {\\n                    cursor: default;\\n                    vertical-align: top;\\n                    overflow: visible;\\n                }\\n                .at-surface-svg text {\\n                    dominant-baseline: alphabetic;\\n                    white-space:pre;\\n                }"',
        'e2.textContent = "\\n                .at-surface * {\\n                    cursor: default;\\n                    vertical-align: top;\\n                    overflow: visible;\\n                }\\n                .at-surface-svg text {\\n                    dominant-baseline: alphabetic;\\n                    white-space:pre;\\n                }"',
    )
    return js


def _esbuild_at() -> str:
    return _dom_harden_bundle(
        _esbuild(os.path.join(DIST, "alphaTab.core.min.mjs"), os.path.join(RR, ".at-bundle.js"), iife=True, global_name="alphaTab")
    )


def guard_overwrite(dest, new_text, force=False):
    """Refuse to replace a page that differs from the new build unless --force is given."""
    if force or not os.path.exists(dest):
        return
    with open(dest, encoding="utf-8", newline="") as fh:
        old = fh.read().replace("\r\n", "\n")
    if old != new_text:
        raise SystemExit(
            "Refusing to overwrite %s: the new build differs from the shipped page. "
            "Review the difference, then re-run with --force." % dest
        )


def main() -> int:
    if "--reuse-vendor" in sys.argv:
        old = open(DEST, encoding="utf-8").read()
        def embedded(name):
            return old.split('id="rr-' + name + '">', 1)[1].split("</script>", 1)[0]
        vendor = json.loads(embedded("vendor"))
        worker, worklet = embedded("worker"), embedded("worklet")
        sf3_b64, woff2_b64 = vendor["sf3"], vendor["woff2"]
        at_js = embedded("engine").strip("\n") + "\n"
    else:
        for label, path in (
            ("core", os.path.join(DIST, "alphaTab.core.min.mjs")),
            ("worker", os.path.join(DIST, "alphaTab.worker.min.mjs")),
            ("worklet", os.path.join(DIST, "alphaTab.worklet.min.mjs")),
            ("sf3", os.path.join(DIST, "soundfont", "sonivox.sf3")),
            ("woff2", os.path.join(DIST, "font", "Bravura.woff2")),
        ):
            if not os.path.isfile(path):
                print("Missing %s at %s" % (label, path))
                return 2

        at_js = AT_LICENSE_BANNER + _esbuild_at()
        worker = _read(os.path.join(DIST, "alphaTab.worker.min.mjs")).decode("utf-8")
        worklet = _read(os.path.join(DIST, "alphaTab.worklet.min.mjs")).decode("utf-8")
        sf3_b64 = _b64(_read(os.path.join(DIST, "soundfont", "sonivox.sf3")))
        woff2_b64 = _b64(_read(os.path.join(DIST, "font", "Bravura.woff2")))
    demo = _demo_tex()
    chords = json.dumps(json.load(open(os.path.join(RR, "chords.json"), encoding="utf-8")), separators=(",", ":"))
    app_js = _app_script()
    at_js = re.sub(
        r"^.*@coderline/alphatab.*\n",
        "",
        at_js,
        flags=re.MULTILINE,
    )

    extra_css = open(os.path.join(RR, "app.css"), encoding="utf-8").read()
    # The site build expands this marker from sources/kit/KIT-RiffReady.css (builder/vendor_inline.py).
    style_block = "/* @@KIT-CSS:RiffReady@@ */\n" + extra_css
    at_hash = _sha256_csp(at_js)
    app_hash = _sha256_csp(app_js)

    tb_home = _tabler_inner("home")
    tb_look = _tabler_inner("sun")
    tb_volume = _tabler_inner("volume")
    tb_play = _tabler_inner("player-play")
    tb_pause = _tabler_inner("player-pause")

    demo_json = json.dumps(demo)
    vend = json.dumps({"sf3": sf3_b64, "woff2": woff2_b64, "demo": demo, "engine": "alphatab-1.9.0"})
    html = f"""<!doctype html>
<html lang="en" data-app data-look="paper" style="--hue:168">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src '{at_hash}' '{app_hash}'; style-src 'unsafe-inline'; img-src data: blob:; font-src data: blob:; media-src blob: data:; worker-src blob:; child-src blob:; base-uri 'none'; form-action 'none'">
<meta name="color-scheme" content="light dark">
<meta name="description" content="Play, practise and master songs offline.">
<meta name="application-version" content="{APP_VERSION}">
<title>RiffReady Music Practice</title>
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%232a7a78' stroke-width='2'%3E%3Cpath d='M9 18v-6a3 3 0 0 1 6 0v6'/%3E%3Cpath d='M6 8v12'/%3E%3Cpath d='M18 8v12'/%3E%3C/svg%3E">
<style>
{style_block}
</style>
</head>
<body>
<a class="skip" href="#main">Skip</a>
<div class="wrap">
  <header class="ph">
    <a class="ib tb" id="back-to-hub" href="../" aria-label="Omnevum home" title="Omnevum home"><svg class="tb" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">{tb_home}</svg></a>
    <h1>RiffReady Music Practice</h1>
    <p class="tag">Play, practise and master songs offline</p>
    <button class="ib tb" id="look" type="button" aria-label="Look" title="Look"><svg class="tb" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">{tb_look}</svg></button>
  </header>
  <nav class="tabs" aria-label="Sections">
    <button type="button" class="tab on" data-panel="practice" aria-current="page">Practice</button>
    <button type="button" class="tab" data-panel="tools">Tools</button>
  </nav>
  <main id="main" tabindex="-1">
    <section class="panel on" id="panel-practice" aria-labelledby="practice-h">
      <h2 id="practice-h" class="vh">Practice</h2>
      <div class="card row-actions">
        <label class="file-btn"><span>Import</span><input type="file" id="import-file" accept=".gp,.gp3,.gp4,.gp5,.gpx,.xml,.musicxml,.mxl,.tex,.atx,.alphatex,.txt,application/octet-stream"></label>
        <button type="button" class="btn" id="export-tex" disabled title="Export alphaTex">Export alphaTex</button>
        <span id="status" class="status" role="status"></span>
      </div>
      <details class="card" id="library-panel">
        <summary>Recent scores and backup</summary>
        <p class="hint">Import up to 50 MB. This browser keeps the last 10 scores, up to 1 MB each and 1 MB total. Oldest scores go first. Backing files stay outside the library.</p>
        <div id="library"></div>
        <div class="row-actions">
          <button class="btn" id="demo">Open demo</button>
          <button class="btn" id="backup">Save library and log</button>
          <label class="ctl">Restore JSON (4 MB max)<input type="file" id="restore" accept=".json"></label>
        </div>
      </details>
      <p class="hint" role="status" id="save-note"></p>
      <div class="card" id="audio-hint" hidden>
        <p>Tap play to start audio.</p>
      </div>
      <div class="card transport" id="transport">
        <button type="button" class="ib tb" id="btn-play" aria-label="Play" title="Play"><svg class="tb" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">{tb_play}</svg></button>
        <button type="button" class="ib tb" id="btn-pause" disabled aria-label="Pause" title="Pause"><svg class="tb" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">{tb_pause}</svg></button>
        <button type="button" class="btn" id="btn-stop" disabled>Stop</button>
        <label class="ctl" for="speed"><span>Speed <output id="speed-value">100%</output></span> <input type="range" id="speed" min="25" max="200" value="100" disabled></label>
      </div>
      <div class="card score-wrap" tabindex="0" role="region" aria-label="Musical score">
        <div id="score" class="score" role="group" aria-label="Score"></div>
      </div>
      <details class="card" id="reference">
        <summary>Fretboard, scales and chords</summary>
        <div class="row-actions checks">
          <label class="ctl">Root<select id="root"></select></label>
          <label class="ctl">Pattern<select id="scale"></select></label>
          <label class="ctl">Tuning<select id="neck-tuning"></select></label>
          <label class="ctl">Capo<input id="capo" type="number" min="0" max="12" value="0"></label>
          <label><input type="checkbox" id="left"> Left-handed</label>
        </div>
        <p>Pattern <strong id="tones"></strong> · Playing <strong id="playing">—</strong></p>
        <p class="hint">Bold notes belong to the pattern. Highlighted notes show all places to play the current pitches, up to fret 24.</p>
        <div class="neck-wrap" tabindex="0" role="region" aria-label="Guitar fretboard"><table id="neck"></table></div>
      </details>
      <div class="card" id="practice-ctl">
        <h3>Loop, count-in and click</h3>
        <div class="row-actions">
          <label class="ctl">From bar <input type="number" id="loop-from" min="1" value="1" inputmode="numeric" disabled></label>
          <label class="ctl">To bar <input type="number" id="loop-to" min="1" value="1" inputmode="numeric" disabled></label>
        </div>
        <div class="row-actions checks">
          <label><input type="checkbox" id="loop-on" disabled> Loop these bars</label>
          <label><input type="checkbox" id="count-in" disabled> Count in one bar</label>
          <label><input type="checkbox" id="metro-on" disabled> Metronome click</label>
        </div>
        <div class="row-actions checks">
          <label><input type="checkbox" id="trainer"> Speed trainer</label>
          <label>Step (%) <input type="number" id="step" min="1" max="25" value="5"></label>
          <label>Goal (%) <input type="number" id="goal" min="25" max="200" value="120"></label>
          <button class="btn" id="retry" disabled>Repeat at this speed</button>
        </div>
        <p class="hint">Turn on looping and start below your goal. Each finished loop counts as clean unless you press Repeat during that pass.</p>
        <p class="hint" id="trainer-note" role="status"></p>
        <p class="hint" id="loop-note" role="status"></p>
      </div>
      <details class="card" id="view-options">
        <summary>Notation and pitch</summary>
        <div class="row-actions">
          <label class="ctl">Notation<select id="notation">
            <option value="both">Both</option><option value="standard">Standard</option><option value="tab">Tab</option>
            <option value="slash">Slash</option><option value="numbered">Numbered</option>
          </select></label>
          <label class="ctl">Layout<select id="layout"><option value="horizontal">Horizontal</option><option value="page">Page</option></select></label>
          <label class="ctl">All tracks, semitones<input id="transpose" type="number" min="-12" max="12" value="0"></label>
        </div>
        <p class="hint">Add up to 12 semitones either way here and on each track. Drums and backing files keep their pitch. Tab needs strings and may show negative frets below the open string.</p>
      </details>
      <details class="card" id="tinker">
        <summary>Tex Tinker: type a score</summary>
        <p class="hint">A small alphaTex text editor. Notes are pitch.length (C4.4 is a quarter note) and | ends a bar. What you type is drawn in the score above after a short pause. It is not saved until you press Keep.</p>
        <label class="ctl">Score text<textarea id="tx-text" spellcheck="false" autocapitalize="off" autocomplete="off"></textarea></label>
        <p id="tx-status" role="status"></p>
        <div class="row-actions">
          <button type="button" class="btn" id="tx-load">Load the score on screen</button>
          <label class="ctl">Name<input type="text" id="tx-name" maxlength="60" value="My tune"></label>
          <button type="button" class="btn primary" id="tx-keep">Keep in library</button>
        </div>
      </details>
      <div class="card" id="mixer-card" hidden>
        <h3>Tracks</h3>
        <p class="hint">Mute, solo or turn down a part. Solo plays only the soloed tracks.</p>
        <div id="mixer" class="mixer"></div>
      </div>
      <details class="card" id="backing-panel">
        <summary>Backing audio or video</summary>
        <div class="row-actions">
          <label class="ctl">Local file<input type="file" id="backing-file" accept="audio/*,video/*"></label>
          <label class="ctl">Start in file (seconds)<input type="number" min="-600" max="3600" value="0" step="0.1" id="offset"></label>
          <label class="ctl">Volume<input type="range" id="back-volume" min="0" max="100" value="70"></label>
          <button class="btn" id="detach">Remove</button>
        </div>
        <p class="hint">Play the score to start both. Use a negative start to delay the recording. Match the original tempo.</p>
        <video id="backing" hidden playsinline aria-label="Backing track"></video>
        <p role="status" id="back-note"></p>
        <label class="ctl">Lyrics file (.lrc)<input type="file" id="lyric-file" accept=".lrc,text/plain"></label>
        <p id="lyric-line" role="status" aria-live="polite"></p>
        <p id="voice-legend" aria-label="Voice colours and symbols"></p>
      </details>
      <details class="card" id="journal">
        <summary>Practice log and passage reviews</summary>
        <p class="hint">Playback time by piece and local day. Keeps the latest 365 daily entries and 100 passages. Oldest entries go first.</p>
        <p id="streak"></p><div id="minutes"></div>
        <h3>Rate the bars selected above</h3>
        <p id="selection"></p>
        <div class="row-actions" id="ratings">
          <button class="btn">Again</button><button class="btn">Hard</button><button class="btn" id="rate-good">Good</button><button class="btn">Easy</button>
        </div>
        <p role="status" id="review-note"></p>
        <h3>Next reviews</h3><div id="reviews"></div>
      </details>
    </section>
    <section class="panel" id="panel-tools" hidden>
      <h2 class="vh" id="tools-h">Tools</h2>
      <div class="card">
        <h3 id="tool-reference-tone">Reference tone</h3>
        <p class="hint">No microphone. Tap a note.</p>
        <div class="tone-grid" id="tone-grid"></div>
      </div>
      <div class="card">
        <h3 id="tool-metronome">Metronome</h3>
        <label class="ctl">Tempo <input type="number" id="metro-bpm" min="30" max="240" value="96"></label>
        <div class="row-actions">
          <label class="ctl">Meter<select id="meter"><option>4/4</option><option>2/4</option><option>3/4</option><option>5/4</option><option>6/8</option><option>7/8</option><option>12/8</option></select></label>
          <label class="ctl">Clicks per beat<select id="subdivision"><option>1</option><option>2</option><option>3</option><option>4</option></select></label>
          <strong id="metro-beat">—</strong>
        </div>
        <p class="hint">Tempo counts the lower note value per minute. Beat 1 has a high click.</p>
        <button type="button" class="btn" id="metro-tap">Tap tempo</button>
        <button type="button" class="btn primary" id="metro-start">Start</button>
        <button type="button" class="btn" id="metro-stop" disabled>Stop</button>
      </div>
      <div class="card">
        <h3 id="tool-tuner">Chromatic tuner</h3>
        <p class="hint">Microphone is optional. Nothing is recorded.</p>
        <div class="row-actions">
          <label class="ctl">Tuning<select id="tuning"><option value="auto">Chromatic</option></select></label>
          <label class="ctl">A4 (400–480 Hz)<input type="number" id="pitch" min="400" max="480" value="440"></label>
        </div>
        <p class="hint">A4 also sets the reference tones. Tap a string to hear its target pitch. Cents show the distance from the nearest target.</p>
        <div id="strings" class="row-actions"></div>
        <button type="button" class="btn primary" id="tuner-mic">Use microphone</button>
        <button type="button" class="btn" id="tuner-stop" disabled>Stop mic</button>
        <dl class="readout" id="tuner-readout">
          <div><dt>Note</dt><dd id="tuner-note">--</dd></div>
          <div><dt>Cents</dt><dd id="tuner-cents">--</dd></div>
          <div><dt>Hz</dt><dd id="tuner-hz">--</dd></div>
          <div><dt>Confidence</dt><dd id="tuner-conf">--</dd></div>
        </dl>
      </div>
      <div class="card">
        <h3 id="tool-chord-finder">Chord finder</h3>
        <p class="hint">Guitar in standard tuning, low E on the left. Numbers are fingers; × means do not play, ○ means open.</p>
        <div class="row-actions">
          <label class="ctl">Root<select id="chord-root"></select></label>
          <label class="ctl">Type<select id="chord-type"></select></label>
        </div>
        <div id="chord-diagram"></div>
        <p role="status"><span id="chord-count"></span> · Frets <span id="chord-frets"></span></p>
        <div class="row-actions">
          <button type="button" class="btn" id="chord-prev">Previous shape</button>
          <button type="button" class="btn" id="chord-next">Next shape</button>
        </div>
      </div>
      <details class="card" id="plummet">
        <summary>Plinky Plummet: piano notes that wait</summary>
        <p class="hint">The next note sits at the bottom and waits until you play it. Play it on the screen keys, a MIDI keyboard or a real piano heard by the microphone. One hand at a time. Finger numbers are a simple suggestion, not a teacher's fingering. The tunes are old public-domain melodies; the left-hand bass notes are simple ones made for this app.</p>
        <div class="row-actions">
          <label class="ctl">Tune<select id="pp-tune"><option value="twinkle">Twinkle Twinkle</option><option value="mary">Mary Had a Little Lamb</option><option value="joy">Ode to Joy</option><option value="buns">Hot Cross Buns</option><option value="clair">Au Clair de la Lune</option><option value="bridge">London Bridge</option></select></label>
          <label class="ctl">Hand<select id="pp-hand"><option value="right">Right hand</option><option value="left">Left hand</option></select></label>
          <button type="button" class="btn primary" id="pp-start">Start</button>
        </div>
        <div class="row-actions">
          <button type="button" class="btn" id="pp-midi">Connect MIDI keyboard</button>
          <button type="button" class="btn" id="pp-mic" aria-pressed="false">Use microphone</button>
        </div>
        <p class="hint">With the microphone, any octave counts. For a repeated note, let the first one stop.</p>
        <p class="big" id="pp-next" role="status"></p>
        <p><span id="pp-count"></span> <span id="pp-note-msg" role="status"></span></p>
        <div class="pp-scroll" id="pp-scroll" tabindex="0" role="region" aria-label="Falling notes and piano keys"><div class="pp-board"><div id="pp-lane" aria-hidden="true"></div><div id="pp-keys" role="group" aria-label="Piano keys"></div></div></div>
        <p id="pp-review" role="status"></p>
      </details>
      <details class="card" id="warble">
        <summary>Warble Warden: singing practice</summary>
        <p class="hint">Sing the target note, in any octave that suits your voice. The microphone starts only when you press the button, and nothing is recorded. Pitch detection is approximate; a quiet room helps.</p>
        <div class="row-actions">
          <label class="ctl">Start note<select id="ww-note"></select></label>
          <label class="ctl">Exercise<select id="ww-kind"><option value="hold">Hold one note</option><option value="steps">Three steps: do, mi, so</option></select></label>
        </div>
        <div class="row-actions">
          <button type="button" class="btn" id="ww-play">Hear the note</button>
          <button type="button" class="btn primary" id="ww-start">Start singing (microphone)</button>
          <button type="button" class="btn" id="ww-stop" disabled>Stop mic</button>
        </div>
        <p class="big" id="ww-now">Sing: —</p>
        <p id="ww-steady" role="status"></p>
        <progress id="ww-held" max="2" value="0" aria-label="Seconds held on the target"></progress>
        <p id="ww-summary" role="status"></p>
      </details>
      <details class="card" id="lasso">
        <summary>Loop Lasso: loop and slow your own audio</summary>
        <p class="hint">Pick an audio file from this device; it is not uploaded or saved. Set A and B to repeat that part. Slower speeds keep the pitch using the browser's own player, so sound quality varies by browser.</p>
        <label class="ctl">Audio file<input type="file" id="ll-file" accept="audio/*"></label>
        <audio id="ll-audio" controls preload="metadata" aria-label="Your audio"></audio>
        <label class="ctl" for="ll-speed"><span>Speed <output id="ll-speed-out">100%</output></span><input type="range" id="ll-speed" min="30" max="150" step="5" value="100"></label>
        <div class="row-actions">
          <label class="ctl">A (seconds)<input type="number" id="ll-a" min="0" step="0.1" value="0"></label>
          <button type="button" class="btn" id="ll-seta">Set A here</button>
          <label class="ctl">B (seconds)<input type="number" id="ll-b" min="0" step="0.1" value="0"></label>
          <button type="button" class="btn" id="ll-setb">Set B here</button>
        </div>
        <div class="row-actions checks"><label><input type="checkbox" id="ll-on"> Loop from A to B</label></div>
        <p id="ll-status" role="status"></p>
      </details>
      <details class="card" id="turner">
        <summary>Tandem Turner: timed page turns for a band</summary>
        <p class="hint">Pages turn by the clock from tempo and bar counts. Send the link so each player opens the same settings and start time. This is not live sync: there is no server, each device follows its own clock, and a stop or tempo change on one device does not reach the others. Check the clocks match. Each player pastes their own chart; it stays on this screen and is not saved or put in the link.</p>
        <div class="row-actions">
          <label class="ctl">Beats per minute<input type="number" id="tn-bpm" min="30" max="300" value="96"></label>
          <label class="ctl">Beats per bar<input type="number" id="tn-beats" min="1" max="12" value="4"></label>
          <label class="ctl">Bars per page<input type="number" id="tn-bars" min="1" max="64" value="8"></label>
          <label class="ctl">Pages<input type="number" id="tn-pages" min="1" max="40" value="4"></label>
        </div>
        <label class="ctl">Your chart (a line with --- starts the next page)<textarea id="tn-chart" spellcheck="false"></textarea></label>
        <div class="row-actions">
          <button type="button" class="btn primary" id="tn-now">Start here now</button>
          <button type="button" class="btn" id="tn-soon">Start together in 20 s</button>
          <button type="button" class="btn" id="tn-stop">Stop</button>
        </div>
        <label class="ctl">Link to these settings<input type="text" id="tn-link" readonly></label>
        <div class="row-actions">
          <button type="button" class="btn" id="tn-copy">Copy link</button>
          <button type="button" class="btn" id="tn-prev">Page back</button>
          <button type="button" class="btn" id="tn-next">Page on</button>
        </div>
        <p class="big" id="tn-page">Page 1 of 4</p>
        <p id="tn-count" role="status"></p>
        <div id="tn-show"></div>
      </details>
    </section>
  </main>
  <section aria-label="Related tools and notices">
  <p class="modes"><a class="link" href="../riffready-music-practice/tuneturtle/">TuneTurtle ear training</a></p>
  <details class="card notices" id="notices">
    <summary>Third-party notices</summary>
    <ul>
      <li>alphaTab 1.9.0: Mozilla Public License 2.0. Embedded workers retain upstream MPL headers.</li>
      <li>SONiVOX soundfont: Apache License 2.0.</li>
      <li>Bravura notation font: SIL Open Font License 1.1.</li>
      <li>Tabler Icons (outline): MIT.</li>
      <li>Chord shapes from chords-db (tombatossals/chords-db, commit df06fa7b425c): MIT License. Copyright (c) 2016 David Rubert. Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions: The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software. THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.</li>
    </ul>
  </details>
  </section>
</div>
<script type="application/json" id="rr-vendor">{vend}</script>
<script type="application/json" id="rr-chords">{chords}</script>
<script type="text/plain" id="rr-worker">{worker.replace("</script>", "<\\/script>")}</script>
<script type="text/plain" id="rr-worklet">{worklet.replace("</script>", "<\\/script>")}</script>
<script id="rr-engine">
{at_js.replace("</script>", "<\\/script>")}
</script>
<script>
@@FSRS5@@
</script>
<script>
{app_js.replace("</script>", "<\\/script>")}
</script>
</body>
</html>
"""

    html = html.replace("\r\n", "\n")
    html, _ = repair_csp(html)
    guard_overwrite(DEST, html, "--force" in sys.argv)
    open(DEST, "w", encoding="utf-8", newline="\n").write(html)
    size = os.path.getsize(DEST)
    print("Wrote %s (%d bytes, %.2f MB)" % (DEST, size, size / 1_000_000))
    meta = {
        "output_bytes": size,
        "app_budget_soft": 3_000_000,
        "registry_big_recommended": size > 3_000_000,
        "under_25mb": size < 25_000_000,
    }
    print(json.dumps(meta, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())