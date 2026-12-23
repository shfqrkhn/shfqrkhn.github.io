# alphaTab DOM writes (embedded 1.9.0)

`build_page.py` hardens the bundled core after esbuild: `replaceChildren` polyfill and renderer clears use `removeChild`; injected stylesheet blocks use `textContent` instead of `innerHTML`.

One upstream sink remains in the minified engine:

- **Score surface render** (`e2.innerHTML = s2` when `s2` is a string): alphaTab writes SVG/HTML fragments produced by its parser from the active score (demo alphaTex or a user-imported Guitar Pro / MusicXML / alphaTex file). This path is required by the upstream renderer; CSP on the page allows no remote script and no `default-src` HTML injection from elsewhere. Treat imported scores as untrusted layout input (offline-only, no upload).

Print/export uses `document.write` in a detached window, not `innerHTML`, for the print workflow.