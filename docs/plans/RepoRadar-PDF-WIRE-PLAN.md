# RepoRadar PDF lazy wiring (after #54)

**Trigger:** #54 merged to `main`. **Branch:** `cursor/reporadar-pdf-wire-1dae` off current `main`. **PR:** draft until CI green, then ready when gates pass.

## Scope

1. Serve vendored `pdf.min.mjs` and `pdf.worker.min.mjs` from the built RepoRadar app tree (copy or builder step; no inline of binaries).
2. On PDF readme extract only: dynamic `import()` or `fetch` + module load; set `GlobalWorkerOptions.workerSrc` to same-origin worker URL.
3. Call `getDocument({ data: bytes, isEvalSupported: false })`; CSP stays without `unsafe-eval`; `worker-src 'self'`.
4. No default SW precache of PDF vendor paths (per `sources/reporadar/BUDGET.md`).

## Tests

- Add `builder/test_reporadar_pdf_lazy.py` (or extend an existing gate):
  - Built catalogue HTML must **not** contain vendored PDF byte markers or inlined `pdf.worker`.
  - Source or built helper module must include `isEvalSupported: false` adjacent to `getDocument` (regex gate on catalogue or small `sources/reporadar/pdf-wire-snippet.js` if split).
  - Assert lazy-load path references `pdf.min.mjs` and worker under `vendor/` (or built equivalents).

## Out of scope

- qrcodejs / dictionary-en feature wiring (later).
- SourceSifter rename (#10 / rename PR).
- PDF.js major bump (handled in #54 at 6.5.438).

## Verify

`python3 builder/build.py` and `python3 builder/selftest.py` (Playwright optional).