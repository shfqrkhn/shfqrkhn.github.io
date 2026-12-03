# Committed app icon packs

One directory per live page. Filenames are a stable hash of app id, Tabler slug, and registry hue.

Each pack holds `icon.svg`, four PNG sizes, `manifest.webmanifest`, and `pack.json` with `favicon_svg_sha256` and `png_sha256` for CI.

Regenerate after slug or hue changes:

```bash
python builder/app_icons.py --all
```

Uses `resvg` when on PATH; otherwise Playwright (local maintainer only).