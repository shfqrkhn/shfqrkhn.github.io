# RepoRadar vendor security notes

## PDF.js CVE-2024-4367

Mozilla advisory [GHSA-wgrm-67xf-hhpq](https://github.com/mozilla/pdf.js/security/advisories/GHSA-wgrm-67xf-hhpq): arbitrary JavaScript via font glyph `eval` when `isEvalSupported` is true and PDF.js is **≤ 4.1.392**. Patched in **4.2.67** (eval path removed).

**Pin 5.7.284** is above the patched line and includes the fix.

Defense in depth when wiring:

```javascript
pdfjsLib.getDocument({
  data: bytes,
  isEvalSupported: false,
}).promise;
```

Keep RepoRadar CSP on PDF flows at **no `unsafe-eval`**. Prefer `worker-src 'self'` for the vendored worker module only after the user opens PDF extract.

## Minified builds

Ship only `legacy/build/pdf.min.mjs` and `pdf.worker.min.mjs` from `pdfjs-dist@5.7.284`. Do not ship the viewer bundle or cmap packs until a feature needs them and budgets are recorded.