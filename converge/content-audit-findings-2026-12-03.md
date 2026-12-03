# Content accuracy and sanitization findings (2026-12-03)

Scanned **31** live pages plus hub. **Accuracy findings:** 0 automated (see notes). **Sanitization findings:** 0 after gate fixes in this PR.
No secret values are recorded below (V-06).

## Gate fixes (this PR)

| item | issue | source | fix |
| --- | --- | --- | --- |
| `sources/riffready/embed_vendor.py` | sanitization: `@coderline` npm scope flagged as handle | privacy gate on `sources/riffready` | Added `@coderline` to `site/scripts/privacy-allow.json` |
| `converge/.omnevum-survey-cache.json` | sanitization: agent cache pollutes registry gate | `builder/build.py` staging | Gitignore cache; exclude dotfiles from converge staging |
| `site/scripts/check_privacy.py` | sanitization: surrogate crash hid real failures | CI/local root scan | Safe UTF-8 print for FAIL lines |

## Notes (no source edit)

| item | issue | source | fix |
| --- | --- | --- | --- |
| TrendTracker About | informational: bundled React **19.2.5**; upstream latest **v19.3.1** | GitHub `releases/latest` API 2026-12-03 | About matches bundle; bump only when rebundling |
| SproutScheduler cites | accuracy: OGL dataset URLs | HTTP HEAD 2026-12-03 | **200** OK |
