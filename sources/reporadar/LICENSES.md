# RepoRadar third party licences

| Component | Version | Licence | Upstream | Role |
| --- | --- | --- | --- | --- |
| qrcodejs | 1.0.0 | MIT | https://github.com/davidshimjs/qrcodejs | QR offer strings; `vendor/qrcodejs-LICENSE` |
| PDF.js | 4.10.38 | Apache-2.0 | https://github.com/mozilla/pdf.js | PDF extract; full text in `vendor/pdfjs-LICENSE` |
| dictionary-en (npm) | 4.0.0 | MIT (packaging only) | https://github.com/wooorm/dictionaries | Ships Hunspell `index.aff` / `index.dic` |
| en_US Hunspell data | 2020.12.07 | SCOWL / Hunspell-derived (permissive; see file) | Kevin Atkinson via SCOWL | **Full terms in `vendor/en/license`** |

The dictionary npm package is MIT for packaging scripts. The word data are not a generic MIT grant: follow `vendor/en/license` (SCOWL collective work, Ispell BSD portions, WordNet licence text, and public-domain list credits).

Recheck upstream licence files before each pin change (O-11, P-15).