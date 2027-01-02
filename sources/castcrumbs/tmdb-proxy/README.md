# CastCrumbs TMDB proxy

The static GitHub Pages app calls this small, read-only Cloudflare Worker. The Worker keeps TMDB's v4 API Read Access Token in a Cloudflare secret and never sends it to the browser. It only accepts five fixed route shapes, validates IDs, returns a reduced response, disables HTTP caching, and allows the exact CastCrumbs Pages origin. A Cloudflare rate-limit binding is required.

## Deploy

Use a Cloudflare account authorized to deploy Workers. Wrangler is pinned in this directory's `package.json` and `package-lock.json` at `4.177.0`. From this directory:

```sh
npm ci
npm run deploy
npm run secret:tmdb
```

Deploy once to create the Worker, then add the secret. Wrangler prompts for the token in the terminal. Do not put it in `wrangler.toml`, a GitHub variable, a Pages build, or a public bundle. Store the resulting HTTPS Worker URL as the repository variable `CASTCRUMBS_TMDB_PROXY_URL`; the URL is public configuration, not a secret. CastCrumbs' site build adds only that exact HTTPS origin to `connect-src`.

The default rate limit is 120 requests per minute per client IP and Cloudflare location. Cloudflare documents these limits as approximate and per location, so this binding is an abuse brake, not a strict global quota.

## API routes

- `GET /v1/title/tv/{imdb_id}` — exact external-ID lookup, series details, aggregate credits, and poster paths.
- `GET /v1/title/movie/{imdb_id}` — exact external-ID lookup, movie credits, and poster paths.
- `GET /v1/art/{tv|movie}/{imdb_id}` — single-result poster lookup for a title card with no local art.
- `GET /v1/tv/{tmdb_id}/season/{season_number}` — season episodes and season cast.
- `GET /v1/tv/{tmdb_id}/season/{season_number}/episode/{episode_number}` — episode guest stars/cast.

No user-provided upstream path or query string is forwarded. Returned TMDB records are displayed at runtime and are not added to the CastCrumbs corpus or guide downloads.

## Local tests

```sh
node --test tests/*.test.mjs
```

Tests use stubbed TMDB responses; they do not need a key or Cloudflare account.
