# RepoRadar vendor security notes

## PDF.js CVE-2024-4367

Mozilla advisory [GHSA-wgrm-67xf-hhpq](https://github.com/mozilla/pdf.js/security/advisories/GHSA-wgrm-67xf-hhpq): arbitrary JavaScript via font glyph `eval` when `isEvalSupported` is true and PDF.js is **≤ 4.1.392**. Patched in **4.2.67** (eval path removed).

**Pin 6.5.438** is above the patched line and includes the fix.

Defense in depth when wiring:

```javascript
pdfjsLib.getDocument({
  data: bytes,
  isEvalSupported: false,
}).promise;
```

Keep RepoRadar CSP on PDF flows at **no `unsafe-eval`**.

**Legacy build (6.x):** Mozilla documents **Chrome 125+**, **Safari 18+**, Firefox ESR+, Chromium Edge/Opera for the `legacy` bundle ([FAQ](https://github.com/mozilla/pdf.js/wiki/Frequently-Asked-Questions#which-browsersenvironments-are-supported)). Omnevum CI browsers meet this; wire PR will use `getDocument({ ... })` parameter object (required since 6.0; [release v6.0.227](https://github.com/mozilla/pdf.js/releases/tag/v6.0.227)). Prefer `worker-src 'self'` for the vendored worker module only after the user opens PDF extract.

## Minified builds

Ship only `legacy/build/pdf.min.mjs` and `pdf.worker.min.mjs` from `pdfjs-dist@6.5.438`. Do not ship the viewer bundle or cmap packs until a feature needs them and budgets are recorded.