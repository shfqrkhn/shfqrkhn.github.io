# Walzer WASM pilot

[Walzer](https://github.com/DominikScholz/walzer) / [walzerjs](https://www.npmjs.com/package/walzerjs) 0.2.0 (MIT). Licence + worklet live under `sources/vendor/walzer/`.

## Status

- **Vendored:** `worklet.js`, `LICENSE`.
- **WASM binary / third-party notice dump:** not checked in (privacy: absolute build paths; author emails in notices). Keep upstream copies for licence review.
- **App inline:** not yet (CSP `wasm-unsafe-eval` + `worker-src blob:` on one pilot page).
- **Cue contract:** `sources/engine/ENGN-Cue-Walzer-Pilot.js` (mute under `ink` / reduced motion; fallback to existing beeps).

## Owner / next ship

1. Produce a path-clean `music-engine.wasm` and place it in `sources/vendor/walzer/`.
2. Add `@@WALZER@@` in `builder/vendor_inline.py` (RiffReady-style base64 embed if single-file).
3. Pilot on SpoonSpool or DiceDigest completion cue; Help toggle default **off**.
4. Licences panel + sample licence pass per Walzer `docs/LICENSING.md`.
