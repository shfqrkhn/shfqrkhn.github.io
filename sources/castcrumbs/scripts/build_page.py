#!/usr/bin/env python3
"""Assemble the CastCrumbs Atlas single-file page (stdlib only, deterministic).

    python sources/castcrumbs/scripts/build_page.py

Inputs : src/ (shell, css, js, vendor decoder), data/ (packed corpus, B125 text).
Output : sources/apps/APPS-REFE-CastCrumbs-v<VERSION>.html
The Omnevum site build then expands the @@ markers and pins the inline scripts.
"""
import base64, hashlib, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC, DATA = ROOT / "src", ROOT / "data"
OUT_DIR = ROOT.parent / "apps"
VERSION = "0.2.0"
OUT = OUT_DIR / f"APPS-REFE-CastCrumbs-v{VERSION}.html"


def rd(p):
    return Path(p).read_text(encoding="utf-8").replace("\r\n", "\n")


def pin(js):
    return "'sha256-" + base64.b64encode(hashlib.sha256(js.encode("utf-8")).digest()).decode() + "'"


def decoder():
    v = rd(SRC / "vendor" / "brotli-decompress-pure.mjs")
    m = re.search(r"export\s*\{\s*(\w+)\s+as\s+decompress\s*\}\s*;?", v)
    if not m:
        sys.exit("decoder export not found")
    v = v[: m.start()] + v[m.end():]
    lic = rd(SRC / "vendor" / "brotli-decompress-LICENSES.txt").strip().replace("*/", "* /")
    return f"/*! brotli.js 2.2.0 pure-JS decoder. Notices:\n{lic}\n*/\n(function(){{\n{v}\nwindow.CCBrotliDecompress={m.group(1)};\n}})();"


BOOT = r"""
/* Brotli: native DecompressionStream when present, else the bundled pure-JS decoder. */
window.CCInflate = async function (bytes) {
  if (typeof DecompressionStream !== 'undefined') {
    try { return new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('brotli'))).arrayBuffer()); } catch (_) {}
  }
  if (typeof window.CCBrotliDecompress !== 'function') throw new Error('Brotli decoding is unavailable in this browser.');
  return window.CCBrotliDecompress(bytes);
};
"""


def main():
    css = rd(SRC / "app.css").strip()
    scripts = [rd(SRC / "logic.js").strip(), decoder(), BOOT.strip(), rd(SRC / "app.js").strip()]
    for s in scripts:
        assert "</script" not in s.lower()
    pins = " ".join(pin(s) for s in scripts)
    csp = ('<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src ' + pins +
           "; style-src 'unsafe-inline'; img-src data: https://commons.wikimedia.org https://upload.wikimedia.org https://thumb.wikimedia.org https://static.tvmaze.com; connect-src 'none'; base-uri 'none'; form-action 'none'\">")
    html = rd(SRC / "index.html")
    core = (DATA / "core.b64.txt").read_bytes().decode("utf-8")
    eps = (DATA / "episodes.b64.txt").read_bytes().decode("utf-8")
    rep = {
        "{{CSP}}": csp, "{{CSS}}": css, "{{VERSION}}": VERSION,
        "{{N}}": (DATA / "core.n").read_text().strip(), "{{EPN}}": (DATA / "episodes.n").read_text().strip(),
        "{{SCRIPTS}}": "\n".join("<script>\n" + s + "\n</script>" for s in scripts),
        "{{DATA}}": core, "{{EPDATA}}": eps,
    }
    for k, v in rep.items():
        assert k in html, k
        html = html.replace(k, v)  # data last-ish: values never contain {{ }} markers
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(html.encode("utf-8"))
    print(f"wrote {OUT} ({len(html.encode('utf-8'))} bytes)")


if __name__ == "__main__":
    main()
