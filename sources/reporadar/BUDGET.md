# RepoRadar vendor size and load plan

Measured on 2026-12-02 from `vendor-lock.json` (minified legacy PDF.js build). Catalogue source size is the v4.5.1 single-file HTML on the refresh branch (`wc -c` ≈ 2,366,404 bytes); built size will be checked at wire time.

## Vendored file bytes

| Path | Bytes | Lazy load |
| --- | ---: | --- |
| `vendor/qrcode.min.js` | 19,927 | yes (QR / device sync UI only) |
| `vendor/qrcodejs-LICENSE` | 1,098 | n/a |
| `vendor/pdf.min.mjs` | 537,769 | yes (PDF extract feature only) |
| `vendor/pdf.worker.min.mjs` | 1,327,591 | yes (with `pdf.min.mjs`) |
| `vendor/pdfjs-LICENSE` | 10,174 | n/a |
| `vendor/en/index.aff` | 3,086 | yes (spellcheck feature only) |
| `vendor/en/index.dic` | 551,762 | yes (with aff) |
| `vendor/en/license` | 15,731 | n/a |
| **Vendor total** | **2,467,138** (~2.35 MiB) | |

PDF.js main plus worker alone: **1,865,360** bytes (~1.78 MiB).

## Soft budgets (FRAMEWORK P-11 / `docs/rebuild/PLAN.md`)

| Budget | Limit | Wired first load (lazy plan) | All vendors inlined (do not ship) |
| --- | ---: | ---: | ---: |
| Hub HTML | 300 KB warn | unchanged (vendors not on hub) | unchanged |
| App page | 3 MB warn | catalogue only (~2.37 MB source; monitor built `index.html`) | ~4.78 MB (over warn) |
| Single file | 25 MB warn | largest file worker **1.33 MB** | worker **1.33 MB** |

## Load and precache policy (required at wire time)

1. **Do not** embed `pdf.min.mjs` or `pdf.worker.min.mjs` in the catalogue inline script. Fetch both only after the user starts PDF readme extract; set `GlobalWorkerOptions.workerSrc` to the vendored worker URL on same origin.
2. **Do not** add vendor paths to the service worker precache lists for RepoRadar until a release measures built HTML plus lazy fetches and documents headroom under P-11. The catalogue stays `big: true`; optional offline save remains user-tapped precache of the HTML shell first.
3. QR and dictionary payloads load on feature entry only, not on first paint.
4. Hub shell stays within the 300 KB guideline; these files live under the RepoRadar app route only.

## Footprint summary

| Scenario | Approximate bytes | vs 3 MB app warn |
| --- | ---: | --- |
| First paint (catalogue, no vendors) | ~2.37 MB (source; verify built) | under |
| User opens PDF feature (one-time fetch) | +1,865,360 | separate files, not added to first paint |
| User opens spellcheck | +554,848 | lazy |
| User opens QR sync | +19,927 | lazy |
| Naive inline everything | ~4,784,005 | **over** |