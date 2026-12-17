# TrimTuck Tools — Third-Party Notices

TrimTuck Tools (`sources/apps/APPS-TOOL-TrimTuck-v1.2.0.html`) vendors the following open-source libraries inline with zero external CDN requests (`default-src 'none'`).

## pdf-lib 1.17.1

- Licence: MIT
- Source: https://github.com/Hopding/pdf-lib
- File embedded: `dist/pdf-lib.min.js` (525,099 bytes)
- Usage: Batch B offline PDF merge and split.

```text
MIT License

Copyright (c) 2019 Andrew Dillon

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## pica 10.0.3

- Licence: MIT
- Source: https://github.com/nodeca/pica (npm `pica@10.0.3`, tarball sha512 matches the registry integrity)
- File embedded: `dist/pica_main.js` without its sourceMappingURL line, kept once as `sources/vendor/pica-main.js` and inlined by the `PICA` build marker
- Usage: image resize (longest side), run with `features: ["js"]` only, so no web worker or WebAssembly is started.

```text
(The MIT License)

Copyright (C) 2014-2017 by Vitaly Puzrin

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.
```

## ZIP writer

The "Save all as ZIP" button uses Omnevum's own `sources/engine/ENGN-ZipStore.js` (stored entries, UTF-8 names, CRC-32); no third-party code.

## Rough.js 4.6.6

- Licence: MIT
- Source: https://github.com/rough-stuff/rough
- File embedded: `bundled/rough.js` (27,762 bytes)
- Usage: Batch D offline sketch flowchart/diagram rendering.

```text
MIT License

Copyright (c) 2019 Preet Shihn

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Batch E OCR Measurement (`tesseract.js` 7.0.0 + `tesseract.js-core` 6.1.2)

- Licence: Apache-2.0
- Measured unpacked runtime: `tesseract.min.js` (62,961 B) + `worker.min.js` (111,307 B) + `tesseract-core-lstm.wasm` (2,855,361 B) + `tesseract-core-lstm.js` (89,261 B) = 3,118,890 bytes, plus `eng.traineddata.gz` (~1.9 MB fast / ~15 MB best).
- Decision (per `docs/rebuild/foss/expansion-survey.md`): **Deferred**. WASM OCR requires `wasm-unsafe-eval`, a Web Worker, and `fetch()` of traineddata (blocked by `connect-src 'none'`), and pushes the site's auto-precache past the 15 MB PWA budget.
