# RiffReady measured size exception

Owner decision (2026-12-01): the 3 MB single-file app budget is soft for RiffReady. Audio, notation and the score engine are not cut to satisfy it.

## Measured components (alphaTab 1.9.0)

See `MEASUREMENTS.json` for the latest numbers from `embed_vendor.py`.

Typical full-quality stack in one HTML file:

| Part | Raw bytes |
| --- | ---: |
| alphaTab core (min) | ~1,205,548 |
| worker + worklet | ~2,908 |
| SONiVOX sf3 (Apache-2.0) | ~977,208 |
| Bravura woff2 (OFL) | ~313,348 |
| App shell + native audio tools | ~150,000+ |

Base64 inlining adds roughly one third on binaries. Measured published source HTML (2026-12-01): **3,489,820 bytes** (about **3.49 MB**), over the 3 MB soft budget by design.

## Hub exception (not a gate change)

- Registry: `"big": true` so the page quality gate reads the worker table (same pattern as HandheldHunter and RepoRadar).
- Registry: `"lazy": true` so the hub catalog marks the tile; the file is still one self-contained HTML for direct disk open.
- Under 5 MB: worker precache runs with other normal pages (only over 5 MB forces tap-to-save).

## Owner decisions still open

- **MPL-2.0** runtime for alphaTab (weak copyleft; not on the permissive-only list without approval).
- **Trademark**: RiffReady Pty Ltd ships an iPhone app named RiffReady (chord practice); owner approved this hub name anyway.