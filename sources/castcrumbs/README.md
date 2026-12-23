# CastCrumbs Atlas

Offline lookup of who is in a film or show, season by season, with a graph of the cast and co-stars that connect titles. It builds into one page: `sources/apps/APPS-REFE-CastCrumbs-v0.1.0.html`.

## Layout
- `src/` shell (`index.html`), styles, `logic.js` (pure, tested), `app.js`, the pure-JS Brotli decoder in `vendor/` (MIT and Apache 2.0, notices kept).
- `data/` the packed corpus, committed as the data of record: `core.b64.txt` (5,000 movies, 5,000 shows, people, credits) and `episodes.b64.txt` (season and episode casts). Each `.n` file holds the decoded byte length. Both are base64 of V5 columnar Brotli containers.
- `scripts/build_page.py` stdlib-only, deterministic. Run `python sources/castcrumbs/scripts/build_page.py`, then `python builder/build.py`.
- `tests/js/logic.test.js` run with `node --test sources/castcrumbs/tests/js/logic.test.js`.

## Notes
- Works offline. Photos load from the TMDB image CDN when online (TMDB sees those requests); offline or on failure an initials tile stands in. Only `image.tmdb.org` is allowed by the CSP.
- Dynamic markup goes through DOMPurify (`@@DOMPURIFY@@`) and `DOMParser`, never raw `innerHTML`.
- Storage: `cc-recent` (last opened titles) and `cc-look` (look choice).
- Credits: titles and cast come from IMDb non-commercial datasets and TMDB. The footer keeps the TMDB notice (text only; the logo was removed because an official copy could not be verified). The IMDb terms limit use to non-commercial; check them before any wider reuse.
- Refreshing the corpus needs the original collector and packer, which are not part of this folder. Replace the two `data/*` files and their `.n` lengths together.

## Deep links

Hash routes: `#/watch`, `#/title/<i>`, `#/people`, `#/person/<i>`, `#/graph[/<i>]`, `#/overlap[/<a>[/<b>]]`, `#/data`. Numbers index the packed corpus, so a link stays valid for this build of the data. Back and forward follow the routes.
