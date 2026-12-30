# CastCrumbs Atlas

Offline lookup of who is in a film or show, season by season, with a graph of the cast and co-stars that connect titles. It builds into one page: `sources/apps/APPS-REFE-CastCrumbs-v0.2.0.html`.

## Layout
- `src/` shell (`index.html`), styles, `logic.js` (pure, tested), `app.js`, the pure-JS Brotli decoder in `vendor/` (MIT and Apache 2.0, notices kept).
- `data/` the packed corpus, committed as the data of record: `core.b64.txt` (movies, shows, people, credits) and `episodes.b64.txt` (season and episode casts). Each `.n` file holds the decoded byte length. Both are base64 of V5 columnar Brotli containers.
- `scripts/collect.js` asks QLever for Wikidata and writes `data/`; `scripts/pack.js` packs the V5 containers. Downloads are kept in `.cache/` (ignored).
- `scripts/build_page.py` stdlib-only, deterministic. Run `python sources/castcrumbs/scripts/build_page.py`, then `python builder/build.py`.
- `tests/js/` run with `node --test sources/castcrumbs/tests/js/*.test.js`.

## Notes
- Works offline. Photos load from Wikimedia Commons when online (Wikimedia sees those requests); offline or on failure an initials tile stands in. The CSP allows images from `commons.wikimedia.org`, `upload.wikimedia.org` and `thumb.wikimedia.org` (where Commons redirects thumbnails).
- Dynamic markup goes through DOMPurify (`@@DOMPURIFY@@`) and `DOMParser`, never raw `innerHTML`.
- Storage: `cc-recent` (last opened titles, by Wikidata id) and `cc-look` (look choice).
- Credits: titles and cast are from Wikidata (CC0); each photo has its own licence on Wikimedia Commons.
- Limits of the data: Wikidata keeps no billing order (credits naming a character come first, then the best-known actor), names characters for only some credits, and lists few casts for many titles.
- Refresh: `node sources/castcrumbs/scripts/collect.js` (delete `.cache/` first), then `build_page.py` and `builder/build.py`. A workflow does this every month and opens a pull request (or, where Actions may not open one, pushes a branch and fails with a link to open it); nothing publishes by itself.

## Deep links

Hash routes: `#/watch`, `#/title/<i>`, `#/people`, `#/person/<i>`, `#/graph[/<i>]`, `#/overlap[/<a>[/<b>]]`, `#/data`. Numbers index the packed corpus, so a link stays valid for this build of the data. Back and forward follow the routes.
