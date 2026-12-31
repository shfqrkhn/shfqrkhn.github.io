# PlanePeeper single HTML distribution

PlanePeeper is a separately licensed AGPL-3.0 flight map distributed at `/apps/planepeeper-flight-map/`. Omnevum publishes its existing single-file build byte for byte, with its own content policy, Home link and source notice. The app still needs a connection for live positions and maps.

## Acceptance

- PP-01. The existing active hub tile opens the local address without a new page ID. The catalogue retains AGPL-3.0 and the fork version.
- PP-02. Publish one `index.html` and verify its exact SHA-256. The hub queues the file for an explicit offline download because of its size. The live feeds still require an internet connection.
- PP-03. Keep the fork's airport, geographic point, aircraft, first-person and callsign query handling. DrizzleDiva links to the local edition with `?city=` and keeps the plain full-screen link beside its optional map embed. PlanePeeper retains the airport forecast link back to DrizzleDiva. The separately hosted preview continues to own its existing `/planepeeper/` URLs.
- PP-04. Keep the fork's feed and tile policy, third-party notices and corresponding-source link. The file has no bundled feed credential. Omnevum does not automatically download the app in the background.

## Rebuild

Use the single-file fork at [commit ddeada3](https://github.com/shfqrkhn/planepeeper/tree/ddeada3205eb41df574a9d58da4825a4399bdceb), its locked dependencies and Node 24. Set `AERIS_SOURCE_URL` to that full GitHub tree URL and `AERIS_SINGLE_BACKUP=on`. Run `npm run build:single`. Copy the resulting `index.html` into the registered source path as bytes and update the registry digest after checking the fork's build and browser tests. Omnevum's build verifies the digest before publishing those same bytes. The file is about 7.16 MB and is isolated from the automatic hub shell cache.
