# CastCrumbs Atlas

Offline lookup of who is in a film or show, season by season, with a graph of the cast and co-stars that connect titles. It builds into one page: `sources/apps/APPS-REFE-CastCrumbs-v0.2.0.html`.

## Layout
- `src/` shell (`index.html`), styles, `logic.js` (pure, tested), `app.js`, the pure-JS Brotli decoder in `vendor/` (MIT and Apache 2.0, notices kept).
- `data/` the packed corpus, committed as the data of record: `core.b64.txt` (movies, shows, people, credits) and `episodes.b64.txt` (season and episode casts). Each `.n` file holds the decoded byte length. Both are base64 of V5 columnar Brotli containers.
- `scripts/collect.js` asks QLever for Wikidata and writes `data/`; `scripts/pack.js` packs the V5 containers. Downloads are kept in `.cache/` (ignored).
- `scripts/build_page.py` stdlib-only. Run `python sources/castcrumbs/scripts/build_page.py`, then `python builder/build.py`. TV episode guides query the public TVmaze API on demand. Set `CASTCRUMBS_TMDB_PROXY_URL` to the HTTPS Cloudflare Worker origin to enable live TMDB requests; the generated CSP includes TVmaze and adds that configured Worker origin.
- `tests/js/` run with `node --test sources/castcrumbs/tests/js/*.test.js`.

## Notes
- Core lookup works offline. Wikimedia Commons and TVmaze images load when online. TV titles include an on-demand season and episode guide: CastCrumbs uses exact IMDb lookup when available, with a selectable title-search path for missing or unmatched IMDb ids. A selected guide episode switches the local cast scope when that season or episode exists in the snapshot. Runtime TVmaze episode records are not written into the corpus or cast-note downloads. If the public build is configured with `CASTCRUMBS_TMDB_PROXY_URL`, a visible title card without local art or an opened title sends its IMDb ID to the same-purpose Cloudflare Worker and loads TMDB records at runtime. TMDB cast, seasons, episodes, and artwork are not written into the corpus or cast-note downloads.
- Dynamic markup goes through DOMPurify (`@@DOMPURIFY@@`) and `DOMParser`, never raw `innerHTML`.
- Storage: `cc-recent` (last opened titles, by Wikidata id) and `cc-look` (look choice).
- Credits and data terms: the base titles and cast are from Wikidata (CC0), queried through QLever. Selected recent TV show and cast entries are from the [TVmaze API](https://www.tvmaze.com/api) under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/); this snapshot merges them with Wikidata data. See [`DATA-NOTICE.md`](DATA-NOTICE.md). Wikimedia Commons image files retain their own author and licence; this page links rather than bundles those image files. The JSON export carries source links and a short change notice.
- TMDB is used only for non-commercial runtime enrichment after the Worker URL is configured. The Worker stores the TMDB API Read Access Token as a Cloudflare secret, allows only CastCrumbs' exact Pages origin, exposes fixed read-only routes, and has a Cloudflare rate-limit binding. Attribution and the non-endorsement notice appear in the app's credits section.
- The TMDB logo SVG is embedded unmodified from Wikimedia Commons' copy sourced from TMDB; the footer credits Travis Bell, Wikimedia Commons, and CC BY-SA 4.0.
- Limits of the data: Wikidata keeps no billing order (credits naming a character come first, then the best-known actor), names characters for only some credits, and lists few casts for many titles.
- 2027-01-01 snapshot: `13,857 / 66,958` titles have an image path (20.7%): `6,263` Wikimedia image paths, `2,327` Wikimedia logos, and `5,267` TVmaze images. Some Wikidata `P18` values are representative images rather than posters, so the UI describes them as artwork and shows typographic fallbacks when no image is recorded.
- Refresh: `node sources/castcrumbs/scripts/collect.js` (delete `.cache/` first), then `build_page.py` and `builder/build.py`. It fetches Wikidata through QLever and selected TVmaze show/cast data, caching both in `.cache/`. TVmaze lookups are rate-limited below the documented public API limit; the default cap is 450 show cast requests per run, configurable with `CASTCRUMBS_TVMAZE_CAST_LIMIT`. A cold collection run took 9m52s on 2027-01-01. The monthly workflow attaches changed files for a normal pull request; it does not push or publish.
- Worker setup and exact routes are in [`tmdb-proxy/README.md`](tmdb-proxy/README.md). Configure the public HTTPS Worker origin as the GitHub repository variable `CASTCRUMBS_TMDB_PROXY_URL`.

## Deep links

Hash routes: `#/watch`, `#/title/<i>`, `#/people`, `#/person/<i>`, `#/graph[/<i>]`, `#/overlap[/<a>[/<b>]]`, `#/data`. Numbers index the packed corpus, so a link stays valid for this build of the data. Back and forward follow the routes.
