# Safari and WebKit playback (owner checklist — MellowMuffle)

MellowMuffle Radio is validated in **Chromium and Firefox** (Playwright). **Physical Safari** and **mobile Safari** playback are not gated in CI.

## What CI already covers

- `sources/mellowmuffle/tests/run_tests.py` — pass `--browser webkit` for WebKit smoke with known limitations.
- WebKit **console filter**: internal `<select>` UA shadow DOM triggers a CSP `style-src` hash false-positive; the harness ignores that specific message (see `run_tests.py`, `wk_select_csp`).
- **Windows Playwright WebKit** often lacks reliable **WAV** playback for timer chime tests; treat chime/hear checks as best-effort under webkit.

## Owner manual checklist (real device)

1. Install/open the built hub PWA or `site/apps/mellowmuffle-radio/index.html` over **HTTPS** (or localhost).
2. Pick a known **HTTPS stream** from the directory; tap **Start**.
3. Confirm audio plays with screen on; lock screen and note whether OS allows background radio (platform-dependent).
4. Exercise **sleep timer** start/cancel; confirm chime if enabled and **not** in `ink` look / reduced motion.
5. Test **favorites** and **recent** (when history enabled); confirm no unexpected data loss after reload.
6. If casting is used, exercise Remote Playback once (browser + TV dependent).

## Record results

Note iOS/iPadOS version, Safari version, stream URL class (Icecast, HLS, etc.), and whether failures are **CORS**, **codec**, or **autoplay policy**. File issues or backlog lines only after repro on hardware.

## Related docs

- `sources/mellowmuffle/docs/MPES.md` — audio architecture (element vs Web Audio chime)
- `docs/BACKLOG.md` — environment-blocked Safari playback disclosure