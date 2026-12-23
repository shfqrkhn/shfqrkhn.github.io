---
title: MellowMuffle decisions log
version: 0.2.0
date: 2026-12-13
governs: specification v0.3.0 (0.2.0, radio only); B1 to B14 record the 0.1.0 build under the working name HumHaven
---

# MellowMuffle decisions log

Each entry gives the decision and the reason. The specification decisions D1 to D7 still stand. The entries below add to them.

## Build decisions (B)

- **B1. Version 0.1.0.** This is the first working release. 1.0.0 waits until the owner has accepted it and checked it on a phone (see O5).
- **B2. One HTML file, no runtime dependencies.** The output is `dist/APPS-LIFE-MellowMuffle-v0.1.0.html`, about 117 KB, well within the section 10 budget. There are no frameworks or CDNs. The CSP allows only one inline script and one style, each pinned by its sha256 hash, which `tools/build.py` computes. No dependencies means nothing downloaded to audit, and the page works from `file://`.
- **B3. Build-time checks** (`tools/build.py`). The build fails on any of these: duplicate ids, `style=` attributes, inline `on*` handlers, en or em dashes, size over 6 MB, or a script syntax error (`node --check`).
- **B4. O2 audio is generated in the page, not bundled** (this follows the coordinator note on D6). Ambient loops come from seeded noise generators. The three Focus library pieces ("Paper Lanterns", "Slow Tram", "Window Seat") are composed by code and rendered with `OfflineAudioContext`. They are original work dedicated to CC0 1.0, and the page says so.
  - No third-party audio file is bundled. That means no Freesound, no Moodist and no Pixabay, so there are no third-party licences to track.
  - Cost: the timbre is plainer than recorded sound. If recorded loops are added later, use the Freesound CC0 filter or Moodist's CC0 subset only, and record each item's licence and the date it was read.
- **B5. Media Session is progressive enhancement.** webstatus.dev rates it Baseline "limited". Every use checks `'mediaSession' in navigator` first. Test "HV-040/041b" deletes `Navigator.prototype.mediaSession` and passes.
- **B6. No HLS library (D3 kept).** HLS stations are hidden unless `canPlayType("application/vnd.apple.mpegurl")` is non-empty, and the page says how many were hidden and why.
- **B7. Schema 1 is a defined legacy shape, used for the migration oracle (HV-003).** The shape is `{schema:1, favs, custom, mixes, theme}`. The specification asks for a migration test, but no version 1 ever shipped, so the shape is defined here.
  - A failed migration leaves the stored data as it was. The app then goes read-only and offers "Export saved data as is".
- **B8. Fallback directory server.** If the server list cannot be fetched, the app uses `de1.api.radio-browser.info`. The server list is cached for 24 h and each server is checked against `*.api.radio-browser.info`.
- **B9. The backup leaves out "recently played".** Recently played is history, not data the user made. Leaving it out keeps the backup small and private. Timers are also left out, because they are moments in time.
- **B10. Merge keeps local settings; Replace takes the file's settings.** Replace needs a second press, and the warning names what will be lost.
- **B11. Added a "Delete all saved data" control.** Section 7 promises the user control over their data, and the backup round trip (4.4) needs a clean state. The control asks for confirmation and gives the counts.
- **B12. The curated list is checked by a test play.** `tools/check_curated.py` plays each station for 4 s. On 2026-11-29, "0R Lo-Fi" failed ("no supported source") and was removed, leaving 9 stations. The other 9 advanced 4.0 s each.
- **B13. Test-only choices.**
  - Chromium runs with `--autoplay-policy=no-user-gesture-required` so a test can start audio without a real gesture. Real users press Play.
  - The HLS case overrides `canPlayType`, because Chromium's answer depends on the platform.
  - All directory and stream traffic in the test suite is served by local fixtures.
- **B14. D7 still holds.** HumHaven is a separate git repo outside `shfqrkhn.github.io-main`, so the reviewed site commit is unchanged. Adding HumHaven to the site waits until after the ASSURED deadline. That step belongs to the owner.

## 0.2.0 decisions (2026-12-13, owner accepted all recommendations)

- **B15. Radio only.** The owner removed ambient sound, the mixer, saved mixes and the generated Focus library. Removing Web Audio for sound also lets the CSP drop `data:` from `media-src`. Schema 3 drops `mixes` and the ambient settings; older saved data and backups migrate, and the import preview says what is not imported.
- **B16. One name.** Storage, channel, backup and test hook use "mellowmuffle" / "MellowMuffle". Data under the old names is copied once and then the old copy is deleted, copy first so a failure loses nothing. Backups saying "HumHaven" still import. The registry keeps `former_names` and the old address alias.
- **B17. Purpose tabs replace the curated list.** Focus, Relax and Sleep each run a live Radio Browser tag search (exact tag, HTTPS, not broken, by votes). A hand-kept list goes stale and needs a test-play tool (`check_curated.py`, now removed); the directory's `hidebroken` and votes do that work. Tag counts read 2026-12-13: lofi 68, study 25, classical 1193, chillout 411, ambient 389, downtempo 129, sleep 49, meditation 61, relaxation 48, nature 20. Each style's last list is cached for offline viewing.
- **B18. Timers that work in a background tab.** The old 250 ms `setInterval` gets throttled in hidden tabs (Chrome: 1 s alignment, and once a minute after 5 min hidden for long chained timers on a silent page). Now: timestamps only; one timeout set to the next boundary, each set from a MessageChannel task so the timer nesting level stays 0 and never counts as a chain; a 1 s display interval only while visible. The chime has its own AudioContext unlocked by Start. If the page still wakes late (over 60 s), it says when the timer finished instead of chiming late.
- **B19. SomaFM excluded by host.** SomaFM refuses third-party apps (read 2026-12-13), and its Groove Salad was the top "sleep" result, so somafm.com and its subdomains are filtered from every list. Closes O6.
- **B20. Casting through Remote Playback, not the Google Cast SDK.** `audio.remote.prompt()` hands the stream address to a Chromecast in Chrome and Edge with no outside script, keeping the CSP and the no-third-party-code rule. Cost: no custom receiver, no queue, and the page cannot set the receiver's volume, so the sleep timer stops a cast without a fade. Where `watchAvailability` is not supported, the button shows and the browser's picker searches. Verified from the W3C spec and MDN on 2026-12-13; a real-device test is owner step O7.
- **B21. No fake fade.** Where the page cannot set volume (iOS) or while casting, the sleep timer says before the end that it will stop without a fade.
- **B22. Standalone build retired.** The site page has been the source of truth since 0.1.0; `src/`, `tools/build.py` and the 0.1.0 `dist/` are removed. Test mutants now mutate a copy of the page.
- **B23. Server fallback de1, de2, fi1.** Shuffled like the live list, used only when the list cannot be fetched.
- **B24. Precision Slab look.** The app sets `data-omn-theme="precision-slab"`, the hub's only theme. It uses square corners, hard offset shadows and mono uppercase labels. The rules live in the page itself, so the single file matches the hub without `themes.css`. Focus rings, contrast and 44 px targets are unchanged, and the suite still passes 59 of 59.
- **B25. Workout is a lazy fourth purpose tab (2026-12-22).** The plan asked for an opt-in workout preset with no request before activation. A tab that loads on first open is both: nothing is stored, no setting schema changes, and nothing is requested at start-up. Tags read from Radio Browser 2026-12-22: workout 18 stations, fitness 6, edm 200, dance 200 (a count over 200 is a cap), so the preset leads with the exact tag and widens to three genre tags. No version bump: the page and its file name stay 0.3.1 until the owner releases.
- **Review leftovers (sonnet, 2026-12-13, nothing blocking).** The `writeStore` test hook stays because the tests need it. A tab clicked before storage opens may do nothing until it is clicked again; this minor gap is left as it is.

## Open items (specification section 15)

- **O1. Name check: open** (now for "MellowMuffle"). Not done here. Trademark and store searches are an owner step.
- **O2. Closed by B15.** No audio is bundled or generated except the timer chime.
- **O3. Closed by B17.** The curated list is gone. It was built from Radio Browser tags (lofi, chillout, study, ambient) on 2026-11-29. Of the 10 stations, 9 passed the test play; see B12.
- **O4. Done.** The Radio Browser guidance at api.radio-browser.info was read on 2026-11-29. The app follows it:
  - uses the server list with random order;
  - sends `hidebroken`;
  - reports each play through `/json/url/<uuid>`;
  - fails over to the next server.

  Not done: the Radio Browser guidance also asks clients to send a descriptive User-Agent, and browsers do not let a page set one.
- **O5. Open.** Background play on current iOS and Android was not tested, because no device was available. The About dialog says the behaviour depends on the browser and device.
- **O6. Closed by B19.** SomaFM refuses third-party apps; its streams are excluded.
- **O7. Open (owner).** Cast to a real Chromecast, including a sleep timer that ends while casting.

## Sources considered

- Build; one-file app runtime; MDN knowledge, webstatus.dev via coordinator; none named; React, Preact, Lit, vanilla; vanilla JS, no pin; n/a; NOT_RUN Context7; frameworks add bytes and supply chain for a small UI; vanilla stays; 2026-11-29
- Test; browser automation; pypi.org/pypi/playwright/json; Playwright installed 1.64.1; Playwright, Selenium; Playwright for Python 1.64.1 (latest 1.65.2); Apache-2.0 read by Claude 2026-11-29; pytest absent so plain runner; Selenium needs a driver setup; manual browser checks; 2026-11-29
- Build; station directory; api.radio-browser.info docs; Radio Browser; Radio Browser only; Radio Browser JSON API, no pin; service terms read by Claude 2026-11-29; User-Agent advice not met by browsers; none other free and open; cached last results; 2026-11-29
- Build; bundled audio; Freesound CC0 filter, Moodist (coordinator note); none; Freesound CC0, Moodist CC0 subset, generated; generated in page, CC0 1.0 original; n/a own work; none; recorded loops need per-item licence tracking and bytes; Freesound CC0 later; 2026-11-29

## Capabilities and review

- CAPABILITY_ABSENT(context7, web primary sources). Context7 was not available. Only the Radio Browser docs and PyPI were read on the web. Browser API behaviour (Web Audio, IndexedDB, Media Session, CSP hashes) was checked by running it in Chromium (Playwright 1.64.1), not against current MDN pages.
- Review (0.1.0): all checks are self-review by the building model (Claude Opus 5.5). No independent or other-model review was done.
- 0.2.0 (2026-12-13): Context7 still unavailable; platform facts (Chrome timer throttling, Remote Playback, iOS volume, Playwright clock) were read from primary pages by a web subagent. Browser tests: 59 of 59 pass; 18 of 18 page mutants killed.
