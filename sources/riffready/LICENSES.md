# RiffReady third party licences

| Component | SPDX | Notes |
| --- | --- | --- |
| alphaTab `@coderline/alphatab` 1.9.0 | MPL-2.0 | Score engine inlined by `build_page.py`; worker and worklet blocks retain MPL headers. Attribution: keep alphaTab.net in rendered scores per upstream licence. See `VENDOR-DOM.md` for DOM hardening. |
| SONiVOX `sonivox.sf3` | Apache-2.0 | Bundled playback soundfont. |
| Bravura (SMuFL) woff2 | OFL-1.1 | Notation glyphs. |
| pitchy | 0BSD | Optional; feasibility tuner uses native autocorrelation instead. |
| Tabler Icons outline | MIT | UI icons only. |
| chords-db (`tombatossals/chords-db`, commit `df06fa7b425c`) | MIT | Data only, from `lib/guitar.json`. Full notice below and in the page. |

Public demo scores are original alphaTex in `fixtures/`. Users import their own Guitar Pro, MusicXML or alphaTex locally.

## chords-db

`chords.json` holds up to four shapes for 12 roots and 9 types, taken from `lib/guitar.json`. Each row is frets, fingers, base fret, barres. Entries whose notes did not match their chord were dropped.

```text
MIT License

Copyright (c) 2016 David Rubert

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
