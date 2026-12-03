# Uniform Tabler iconography (owner rule)

One **Tabler outline** icon per app, same stroke weight and 24×24 grid everywhere:

| Surface | Source |
| --- | --- |
| Hub tile | `builder/icons/tabler/map.json` → `apps.<id>` (fallback: `icons.json` via registry `icon` key) |
| In-app chrome | Same slug in `svg.tb` markup (`viewBox="0 0 24 24"`) |
| Favicon | Built `icon.svg` with `@media (prefers-color-scheme)` plate and stroke tokens (AA in light and dark) |
| Install PNGs | `icons/icon-192.png`, `icon-512.png`, `icon-maskable-512.png`, `apple-touch-icon.png` |
| Manifest | `manifest.webmanifest` per app folder |

`builder/app_icons.py` copies committed packs from `builder/app-icon-packs/` (PNG plus `pack.json` hashes). The site build verifies `favicon_svg_sha256` and copies files into each shipped app. Maintainers refresh packs locally: `python builder/app_icons.py --all` (uses `resvg` when on PATH, else Playwright). CI runs `check_app_icons.py` only; no browser on the site job.

**Gate:** `site/scripts/check_app_icons.py` **fails** on a missing file set, Phosphor chrome, or `icons.json` / `map.json` slug mismatch. `check_icons.py` still scans sources for legacy Phosphor viewBox.

**Rebuild PRs:** wire the hub slug in `map.json` `apps`, keep header chrome on Tabler, and record any KPI-driven layout that moves the signature icon away from `.ph` in `specs/<slug>.md` (warn-only via the frame gate on PR #49).