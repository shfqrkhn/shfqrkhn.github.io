"""Build sources/apps/APPS-EDUC-RiffReady-v0.1.0.html from template + vendor blobs.
  python3 sources/riffready/build_page.py
Requires npm install of @coderline/alphatab@1.9.0 (see embed_vendor.py)."""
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
APP_VERSION = "0.1.0"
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


def _kit_css() -> str:
    raw = open(os.path.join(OUT, "scripts", "ui.css"), encoding="utf-8").read()
    raw = re.sub(r"/\*.*?\*/", "", raw, flags=re.S)
    return "/* OMNEVUM KIT:BEGIN */\n" + raw.strip() + "\n/* OMNEVUM KIT:END */"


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
    return open(os.path.join(RR, "fixtures", "etude-a.alphatex"), encoding="utf-8").read().strip()


def _sample_payload() -> list:
    meta = json.loads(open(os.path.join(RR, "fixtures", "samples.json"), encoding="utf-8").read())
    out = []
    for row in meta:
        tex = open(os.path.join(RR, "fixtures", row["file"]), encoding="utf-8").read().strip()
        out.append({k: row[k] for k in row if k != "file"} | {"tex": tex})
    return out


def _app_script() -> str:
    demo = open(os.path.join(REPO, "sources", "engine", "demo-mode.js"), encoding="utf-8").read()
    app = open(os.path.join(RR, "app.js"), encoding="utf-8").read()
    return demo + "\n" + app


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


def main() -> int:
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

    worker = _read(os.path.join(DIST, "alphaTab.worker.min.mjs")).decode("utf-8")
    worklet = _read(os.path.join(DIST, "alphaTab.worklet.min.mjs")).decode("utf-8")
    sf3_b64 = _b64(_read(os.path.join(DIST, "soundfont", "sonivox.sf3")))
    woff2_b64 = _b64(_read(os.path.join(DIST, "font", "Bravura.woff2")))
    demo = _demo_tex()
    sample_list = _sample_payload()
    app_js = _app_script()
    at_js = AT_LICENSE_BANNER + _esbuild_at()
    at_js = re.sub(
        r"^.*@coderline/alphatab.*\n",
        "",
        at_js,
        flags=re.MULTILINE,
    )

    extra_css = open(os.path.join(RR, "app.css"), encoding="utf-8").read()
    style_block = _kit_css() + "\n" + extra_css
    at_hash = _sha256_csp(at_js)
    app_hash = _sha256_csp(app_js)

    tb_home = _tabler_inner("home")
    tb_look = _tabler_inner("sun")
    tb_volume = _tabler_inner("volume")
    tb_play = _tabler_inner("player-play")
    tb_pause = _tabler_inner("player-pause")

    demo_json = json.dumps(demo)
    vend = json.dumps(
        {"sf3": sf3_b64, "woff2": woff2_b64, "demo": demo, "samples": sample_list, "engine": "alphatab-1.9.0"}
    )
    html = f"""<!doctype html>
<html lang="en" data-app data-omn-demo="ready" data-look="auto" style="--hue:168">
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
    <h1 class="rr-title">RiffReady</h1>
    <button class="ib tb" id="look" type="button" aria-label="Look" title="Look"><svg class="tb" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">{tb_look}</svg></button>
  </header>
  <nav class="tabs" aria-label="Sections">
    <button type="button" class="tab on" data-panel="practice" aria-current="page">Practice</button>
    <button type="button" class="tab" data-panel="tools">Tools</button>
  </nav>
  <div id="rr-demo-strip" class="rr-demo-strip" hidden role="status">
    <p><strong id="rr-demo-strip-title">Practice room</strong> <span id="rr-demo-strip-body">Demo scores only. Your imports stay separate.</span></p>
    <button type="button" class="btn" id="rr-demo-exit">Leave demo</button>
  </div>
  <main id="main" tabindex="-1">
    <section class="panel on" id="panel-practice" aria-labelledby="practice-h">
      <h2 id="practice-h" class="vh">Practice</h2>
      <div class="rr-hero">
        <button type="button" class="btn primary rr-primary" id="omnDemoEntry" data-demo-tour="try">Try practice room</button>
        <div class="rr-secondary">
          <label class="file-btn rr-ghost"><span>Import file</span><input type="file" id="import-file" accept=".gp,.gp3,.gp4,.gp5,.gpx,.xml,.musicxml,.mxl,.tex,.atx,.txt,application/octet-stream" hidden></label>
          <button type="button" class="btn rr-ghost" id="export-tex" disabled title="Export alphaTex">Export alphaTex</button>
        </div>
        <p id="status" class="status" role="status"></p>
      </div>
      <section class="rr-block" id="sample-card" aria-labelledby="sample-h">
        <h2 id="sample-h" class="rr-h">Samples</h2>
        <div class="sample-list" id="sample-list" role="list"></div>
        <p class="rr-lic" id="sample-license" aria-live="polite"></p>
      </section>
      <div id="audio-hint" class="rr-hint" hidden>
        <p>Tap play to start audio.</p>
      </div>
      <section class="rr-score-pane">
        <div class="transport" id="transport">
          <div class="transport-play">
            <button type="button" class="btn sq" id="btn-play" disabled aria-label="Play" title="Play"><svg class="tb" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">{tb_play}</svg></button>
            <button type="button" class="btn sq" id="btn-pause" disabled aria-label="Pause" title="Pause"><svg class="tb" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">{tb_pause}</svg></button>
            <button type="button" class="btn rr-ghost" id="btn-stop" disabled>Stop</button>
          </div>
          <label class="ctl-inline">Speed <input type="range" id="speed" min="25" max="200" value="100" disabled></label>
          <label class="loop-row" for="loop-on"><input type="checkbox" id="loop-on"><span>Loop opening bars</span></label>
          <div class="transpose" id="transpose" data-demo-tour="transpose">
            <span class="transpose-label">Transpose</span>
            <button type="button" class="btn sq" id="transpose-down" aria-label="Down one semitone">-</button>
            <span id="transpose-val" aria-live="polite">0</span>
            <button type="button" class="btn sq" id="transpose-up" aria-label="Up one semitone">+</button>
            <button type="button" class="btn rr-ghost" id="transpose-reset">Reset</button>
          </div>
        </div>
        <div class="score-wrap">
          <div id="score" class="score" aria-label="Score"></div>
        </div>
      </section>
    </section>
    <section class="panel" id="panel-tools" hidden>
      <h2 class="vh">Tools</h2>
      <div class="rr-tools-card">
        <h3 class="rr-h">Reference tone</h3>
        <div class="tone-grid" id="tone-grid"></div>
      </div>
      <div class="rr-tools-card">
        <h3 class="rr-h">Metronome</h3>
        <label class="ctl">Tempo <input type="number" id="metro-bpm" min="30" max="240" value="96"></label>
        <button type="button" class="btn" id="metro-tap">Tap tempo</button>
        <button type="button" class="btn primary" id="metro-start">Start</button>
        <button type="button" class="btn" id="metro-stop" disabled>Stop</button>
      </div>
      <div class="rr-tools-card" id="rr-data-card" data-omn-frame-placeholder="reset">
        <h3 class="rr-h">Your data</h3>
        <button type="button" class="btn" id="export-app-data">Export data</button>
        <button type="button" class="btn" id="factory-reset" data-testid="factory-reset">Reset app</button>
      </div>
      <div class="rr-tools-card">
        <h3 class="rr-h">Chromatic tuner</h3>
        <button type="button" class="btn primary" id="tuner-mic">Use microphone</button>
        <button type="button" class="btn" id="tuner-stop" disabled>Stop mic</button>
        <dl class="readout" id="tuner-readout">
          <div><dt>Note</dt><dd id="tuner-note">--</dd></div>
          <div><dt>Cents</dt><dd id="tuner-cents">--</dd></div>
          <div><dt>Hz</dt><dd id="tuner-hz">--</dd></div>
          <div><dt>Confidence</dt><dd id="tuner-conf">--</dd></div>
        </dl>
      </div>
    </section>
  </main>
  <details class="notices" id="notices">
    <summary>Third-party notices</summary>
    <ul>
      <li>alphaTab 1.9.0: Mozilla Public License 2.0. Embedded workers retain upstream MPL headers.</li>
      <li>SONiVOX soundfont: Apache License 2.0.</li>
      <li>Bravura notation font: SIL Open Font License 1.1.</li>
      <li>Tabler Icons (outline): MIT.</li>
    </ul>
  </details>
</div>
<dialog id="rr-tour" class="rr-tour" aria-labelledby="rr-tour-title">
  <h2 id="rr-tour-title"></h2>
  <p id="rr-tour-body"></p>
  <div class="rr-tour-actions">
    <button type="button" class="btn" id="rr-tour-skip">Skip tour</button>
    <button type="button" class="btn primary" id="rr-tour-next">Next</button>
  </div>
</dialog>
<script type="application/json" id="rr-vendor">{vend}</script>
<script type="text/plain" id="rr-worker">{worker.replace("</script>", "<\\/script>")}</script>
<script type="text/plain" id="rr-worklet">{worklet.replace("</script>", "<\\/script>")}</script>
<script id="rr-engine">
{at_js.replace("</script>", "<\\/script>")}
</script>
<script>
{app_js.replace("</script>", "<\\/script>")}
</script>
</body>
</html>
"""

    html = html.replace("\r\n", "\n")
    html, _ = repair_csp(html)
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
