---
title: MellowMuffle Radio product specification
type: product specification
version: 0.3.0
status: draft
date: 2026-12-13
app: MellowMuffle Radio (formerly HumHaven Radio)
---

# MellowMuffle Radio: product specification

This document lets a qualified implementer build MellowMuffle Radio from it alone. It holds no code. "Must" is a requirement; "should" is a default that may change by recorded decision. Where it describes intended behaviour it says so; there is no as-built behaviour yet. The companion Codebase document is written once code exists.

## 1. Mission

One page for listening while you work, study, relax or sleep: live internet radio picked by purpose, with focus and sleep timers and casting to a speaker or TV. It runs in the browser, keeps everything on the device, needs no account, shows no ads and tracks nothing.

Primary users: a student or worker who wants background sound in one tap; a listener who wants to find and keep radio stations; someone who wants a sleep sound that stops by itself.

Top tasks, in priority order:
1. Start a station for focus, relaxing or sleep in one tap on first open.
2. Find any radio station, play it, and save it.
3. Run a focus timer that chimes at each phase, or a sleep timer that fades out and stops, even with the tab in the background.
4. Cast the station to a Chromecast or similar device.
5. Back up and restore favorites, streams and settings.

## 2. Scope

In scope (v1):
- **Focus, Relax and Sleep tabs, and the opt-in Workout tab.** Each runs a live Radio Browser tag search (exact tag, HTTPS only, not broken, most voted first, 40 results) for one of four styles shown as chips. Focus: lofi, study, classical, jazz. Relax: chillout, downtempo, lounge, ambient. Sleep: sleep, meditation, relaxation, nature. Workout: workout, edm, dance, fitness; it is a preset the user opts into, so it asks the directory only when its tab is first opened (a link to #workout counts), never at start-up. The last list for each style is kept for offline viewing, labelled with its age.
- **Search tab.** Search the Radio Browser directory by name, tag, country and language; sort by popularity or name; play; save to favorites; add a custom HTTPS stream address after a test play.
- **Timers.** Focus timer (work and break lengths, chime, count of sessions) and sleep timer (preset lengths, fade-out over the last 30 seconds by default, then stop). Timers keep time in a background tab and say when one finished while the page was away or closed.
- **Now playing.** One player bar; play, pause, stop, volume; station name and source; lock-screen and headset controls through the Media Session API.
- **Casting.** A Cast button through the browser's Remote Playback API (Chrome and Edge); no Google script.
- **Library.** Favorites, your streams, recently played (last 50).
- **Backup.** Export to one JSON file; import with preview, merge or replace.
- Light and dark themes following the system, with a manual override.

Out of scope (v1), with reason:
- Android Auto, home-screen widgets, quick tiles, scheduled wake-up alarms: not available to web pages.
- Google Cast SDK (custom receiver, queue, volume sync): needs a Google script loaded from outside; the browser's Remote Playback API covers casting without it.
- Ambient sound, a sound mixer and generated music: removed in 0.2.0 by owner decision (DECISIONS B15); the app is radio only.
- Stations whose broadcasters refuse third-party apps (SomaFM): excluded by host (B19).
- Equalizer, spectrum, live rewind and song titles from stream metadata: need the broadcaster to allow cross-site reads, which most do not; routing a stream that does not allow it through Web Audio produces silence.
- Plain HTTP streams: browsers block them on an HTTPS page (mixed content).
- HLS streams in browsers without native HLS: v1 adds no streaming library (decision D3).
- Station logos: loading them would contact every station's server (decision D4).
- Accounts, sync, recommendations, analytics, ads, purchases.

## 3. Runtime class and architecture

- **Delivery.** One HTML file in the Omnevum site, `sources/apps/APPS-LIFE-MellowMuffle-v<version>.html`, built and gated by the site builder like every other app, using the site's shared app chrome and engine. No sibling files at runtime.
- **Runtime class: SELF_CONTAINED** (s.14.1). Offline journeys: timers, library management, backup and restore, settings, and viewing the last list of each style. Online journeys: every station list refresh, search and playback. When offline or when a server fails, online journeys show a clear state and the offline journeys keep working.
- **Parts.**
  - *Directory client*: finds a Radio Browser server, searches, reports clicks, caches the last results.
  - *Player*: one HTML audio element for streams; never routed through Web Audio (see Out of scope). Its `remote` (Remote Playback) carries casting.
  - *Chime*: a short tone made with Web Audio, unlocked by the Start press.
  - *Timer service*: state is timestamps only. The page sets one timeout for the next moment that matters (phase end, fade start, sleep end), each set from a fresh task so the browser does not treat it as a long timer chain, plus a 1 s display tick only while visible. Every wake recomputes from the timestamps.
  - *Store*: local persistence with a schema version.
  - *Backup*: export and import.
- **Single source of state** (s.14.3 three-consumers rule). What is playing is held in one place; the player bar, the lock-screen controls and the stored "last played" all read from it and are tested against each other.

## 4. Interfaces

### 4.1 Radio Browser (outside service)
Facts read at api.radio-browser.info on 2026-11-29; they age and must be read again at build.
- **Server discovery.** The service asks clients to find servers through DNS (`all.api.radio-browser.info` or the SRV record `_api._tcp.radio-browser.info`). A page cannot do DNS, so the app fetches `https://all.api.radio-browser.info/json/servers`, shuffles the list, and keeps it for 24 hours. On 2026-11-29 that list held one server (`de1`). A built-in fallback list holds de1, de2 and fi1, shuffled.
- **Failover.** A request that fails or takes over 8 seconds moves to the next server; after all fail, the app shows the offline or unavailable state and keeps the last cached results, labelled with their age.
- **Search.** `/json/stations/search` with name, tag, country code, language, order, `hidebroken=true`, limit 50 per page, offset for more. Only stations whose resolved address starts with `https://` are shown; a count of hidden HTTP stations is shown with a one-line reason.
- **Clicks.** The service asks clients to call `/json/url/<stationuuid>` on each play; the app does this, and says so in its privacy note.
- **Client name.** The service asks for a descriptive user agent. Browsers do not let a page set it; this is a known limit, recorded, not worked around.
- **Fields used.** stationuuid, name, url_resolved, homepage (shown as a link the user may open), tags, countrycode, language, codec, bitrate, hls, lastcheckok, clickcount, votes. Everything from the service is untrusted text: shown as text, never as markup; addresses are checked as HTTPS before use.

### 4.2 Broadcasters
The audio element loads the stream address directly. The app sends nothing else to them. A stream that fails to start within 15 seconds, or stops and cannot reconnect after 3 tries with growing waits, shows an error with the cause in words and offers "Try again" and "Next station".

### 4.3 Browser features
Media Session (title, source, play, pause, stop, previous and next within the current list), Web Audio (the timer chime only), Remote Playback (casting; `watchAvailability` where supported, else the button shows and the picker searches), local storage (IndexedDB preferred, localStorage fallback), Screen Wake Lock not used, Notifications not used. Background play depends on the browser and platform and is stated as such.

### 4.4 Backup file
JSON with `app` ("MellowMuffle"), `schema` (3), `exported`, arrays `favorites` and `customStations`, plus `settings`. Older files (app "HumHaven", schema 1 or 2) are accepted; their mixes and ambient settings are dropped and the preview says so. Import validates the whole file first; a file that fails validation changes nothing and says which part failed. A preview lists what will be added, updated or kept; the user picks merge or replace; replace asks once more and states what will be lost.

## 5. Requirements

Each requirement has an id used by tests.

**First use and update**
- HV-001. On first open, the Focus tab shows the most voted lofi stations, each with one Play button. Offline, it shows a designed offline state with the last list (if any) and its age, and Try again.
- HV-002. A first-time user can play a radio station within three actions from first open.
- HV-003. Stored data carries a schema version; an update migrates old data before first use and never loses favorites, custom stations or mixes; a failed migration keeps the old data untouched and says so.
- HV-004. Data saved under the former name (IndexedDB "humhaven", localStorage "humhaven:*") is copied once to the new names, then the old copy is deleted; a failed copy keeps the old data.

**Radio**
- HV-010. Search returns results within the failover rules of 4.1; empty results say "No stations match" with the filters shown; a failed search says the service could not be reached, never "No stations".
- HV-011. Only HTTPS stations play; HTTP stations are counted, not listed.
- HV-012. HLS stations are listed only where the browser reports native HLS; elsewhere they are counted with the HTTP ones.
- HV-013. A custom stream is saved only after a successful test play of at least 3 seconds.
- HV-014. Favorites can be reordered, renamed and removed; removal can be undone for 10 seconds.

**Focus, Relax, Sleep and Workout**
- HV-020. Each purpose tab loads its first style on first view, shows the styles as toggle chips (one pressed), and loads another style on press with the query of section 2.
- HV-020w. The Workout tab is an opt-in preset: no request names its styles until the tab (or a #workout link) is opened. A directory failure shows the error state with Try again; a station whose stream refuses shows the player error with Try again and Next station.
- HV-021. Stations on excluded hosts (somafm.com and its subdomains) are never listed.
- HV-022. A failed load shows "Could not reach the station directory" (or offline), the cached list for that style with its age, and Try again.

**Timers**
- HV-030. The focus timer keeps correct time while the tab is in the background, by computing from start time, not by counting ticks.
- HV-031. The sleep timer fades the stream to silence over the fade length, then stops playback and releases the lock-screen session.
- HV-031b. Where page volume does not work (iOS) or while casting, the sleep timer stops without a fade and says so before it ends.
- HV-032. Timers survive a page reload within their running time; one that ended while the page was closed is not resumed and its end time is shown.
- HV-033. The focus chime sounds at each phase boundary, including with the tab hidden, from a one-shot timeout set for that boundary; no fixed fast polling.
- HV-034. A focus timer that ended more than a minute before the page could react says "finished at <time> while this page was in the background".

**Player**
- HV-040. One player bar shows what is playing and its source; lock-screen controls match it (HV-041 test: player bar, Media Session and stored last played agree).
- HV-042. Volume changes take effect within 100 ms; where the platform ignores page volume (iOS), the app says the device buttons control it.
- HV-043. The Cast button is hidden where Remote Playback is missing; shown when a device may be available and a station is loaded; pressed state and "casting" in the source line while connected; "No cast device was found" when the picker finds none; a cancelled picker says nothing.

**Quality**
- HV-050. Keyboard: every control reachable in reading order with a visible focus ring in the palette; Space toggles play; Escape closes dialogs.
- HV-051. Screen reader: every control has a name; play state and errors are announced.
- HV-052. Contrast 4.5:1 for text, 3:1 for controls and large text, in light and dark.
- HV-053. No horizontal scroll at 375 px; content capped and centred at 1920 px; usable at 200% zoom.
- HV-054. Reduced motion: no animation beyond opacity when the user asks for reduced motion; transitions name their properties (no `transition: all`).
- HV-055. Empty, loading, error, offline and success states are designed for every list and the player.
- HV-056. No em or en dashes in visible text.

### 5.1 Acceptance examples (oracles, written before code)

Each line is input or state, then the expected observation. Tests take their oracle from here, not from the code.

| Id | Given / do | Expect |
|---|---|---|
| HV-001 | Fresh profile, fixture directory | Focus tab current; lofi chip pressed; list shows the fixture's HTTPS lofi stations by votes. Network off: offline state with Try again, no station list error text "No stations" |
| HV-002 | Fresh profile, fixture directory | Radio tab, type "jazz", press a result's Play: 3 actions; player bar shows that station |
| HV-003 | Store holds schema 1 or 2 data with 2 favorites, 1 custom station, 1 mix | After load: schema 3, app "MellowMuffle", the same 2 favorites and 1 custom station, no mixes, no ambient settings; a migration that throws leaves the stored bytes unchanged and shows "Could not update saved data" |
| HV-004 | Old "humhaven" IndexedDB (or "humhaven:" localStorage) holds a state with 1 favorite; open page | The favorite is shown; the new store holds it; the old database or keys are gone |
| HV-010 | Search "zzzz" (fixture empty) | "No stations match" plus the filters used. Every server fails: "Could not reach the station directory", never "No stations match" |
| HV-011 | Fixture: 3 https, 2 http stations | 3 listed; note "2 stations hidden: not secure (HTTP)" |
| HV-012 | Fixture: 1 hls station, browser without native HLS | Not listed; counted in the hidden note |
| HV-013 | Custom address `http://x` | Refused: "Only secure (https) streams can play here". `https://` stream that plays 3 s: saved. One that errors: not saved, error shown |
| HV-014 | Remove a favorite | Gone from list; "Undo" shown 10 s; Undo restores it at the same position |
| HV-020 | Open Relax; press "lounge" | The request has tag=chillout first, then tag=lounge, tagExact=true, is_https=true, order=votes, reverse=true; "lounge" pressed, the others not |
| HV-020w | Fresh profile; request log read before opening Workout. Directory down, open Workout, Try again. Open fitness, play a refused stream, Next station. Open #workout/edm | Only lofi was requested at start and Workout is hidden. Error state names the directory and offers Try again; then the list, four chips (workout pressed), title and hash follow. The refused stream shows Try again and Next station and the next one plays. The link opens edm |
| HV-021 | Fixture tag list includes a somafm.com stream | Not listed |
| HV-022 | Load Sleep online, then every server fails, press Try again | Error state names the directory, the earlier list is still shown with "saved ... ago" |
| HV-030 | Focus 25 min started at t0; clock advanced 10 min with the tab hidden | Shows 15:00 remaining (computed from t0) |
| HV-031 | Sleep 1 min, fade 30 s | At 30 s remaining the volume starts to fall; at 0 the audio is paused, Media Session state "none" |
| HV-031b | Volume not settable (fixture), sleep 1 min | Text says it will stop without a fade; at 29 s left the volume is unchanged; at 0 audio paused |
| HV-032 | Sleep timer with 5 min left; reload | Timer shows about 5 min left and keeps running; one already past its end is cleared, not resumed, and its end time is shown |
| HV-033 | Focus 1 min work, 1 min break, 2 sessions, chime on; tab hidden; clock runs 61 s | Chime count 1; phase is break. No 250 ms interval exists |
| HV-034 | Focus 1 min, 1 session; page hidden, clock jumps 5 min | "finished at" message with the end time; no chime |
| HV-043 | No `audio.remote` / fake remote with a device, station loaded / prompt rejects NotFoundError | Button hidden / shown, then pressed with "casting" after connect / toast "No cast device was found" |
| HV-040/041 | Play station S | Player bar title, `navigator.mediaSession.metadata.title` and stored last-played all equal S's name |
| HV-042 | Move level slider | Element volume changes in the same task (under 100 ms) |
| HV-050 | Tab through the page | Every control reached in reading order with a visible focus ring; Space on body toggles play; Escape closes an open dialog |
| HV-051 | Accessibility scan | Every control has an accessible name; play state changes and errors go to a live region |
| HV-052 | Contrast check, light and dark | Text 4.5:1, controls 3:1 |
| HV-053 | 375 px and 1920 px, 200% zoom | No horizontal scroll; content capped and centred |
| HV-054 | prefers-reduced-motion | No transform animation; no `transition: all` in the file |
| HV-055 | Each list empty, loading, failed, offline | A designed message with the next action |
| HV-056 | Scan visible text | No U+2013 or U+2014 |
| Backup | Seed, export, clear all, import (replace) | Favorites, custom stations and settings identical. A schema 2 HumHaven backup imports, and its preview says its mixes are not imported. Malformed, newer-schema, 6 MB, prototype-key files: refused with the reason, data unchanged |

## 6. Security

- Content Security Policy, set by the site builder with script hashes: `default-src 'none'`; `connect-src https://all.api.radio-browser.info https://*.api.radio-browser.info`; `media-src https:`; `img-src data:`; no remote scripts, styles or fonts. The built page also carries the site shell, so its policy adds `'self'` to `connect-src` (the reset tool reads one same-origin file) and `style-src-attr 'unsafe-inline'` (style attributes only). The browser test names those two additions, takes them off, and holds the rest to the claims above.
- `media-src https:` is wider than any Omnevum page allows today. It is needed because broadcasters are open-ended. It is disclosed on the page (section 7).
- All outside text is rendered as text. Addresses are parsed and must be HTTPS. Imported files are size-capped (5 MB) and validated before use.
- The site service worker must never cache stream responses or Radio Browser responses; only the page itself is cached.

## 7. Privacy

- No account, no analytics, no ads, no identifiers. Everything stays in this browser.
- The page contacts only: the Radio Browser servers (searches and play clicks) and the broadcaster of the station being played. Both see the device's network address, as any website would. When casting, the cast device fetches the stream itself. Timers contact nothing.
- A short privacy note in the page says exactly this. The site-wide "data stays on your device" wording applies to stored data; the note states the network contacts plainly.

## 8. Rights

- **Name and look.** Own name and own visual design. Nothing from Nipper FM's name, logo or branding (its licence keeps them). The name "MellowMuffle" replaced the working name "HumHaven"; a fuller trademark and store check is an open item.
- **Code.** Written fresh for Omnevum. Ideas studied from MIT-licensed projects (Moodist, OpenRadio, world-radio, RadioDock, lofi-radio-web); if any code is copied, its MIT notice goes into the page's licence section. Nothing copied from GPL projects (Blanket) or from repositories without a licence (mogankat/lofi, MojeRadio). No code from Nipper FM (Apache-2.0) unless its notice is carried.
- **Audio.** The page bundles no audio. The chime is a tone made in the page. SomaFM streams are excluded: SomaFM refuses third-party apps (read 2026-12-13). YouTube streams are excluded.
- **Stations.** The app is a directory client and player; it hosts nothing and curates nothing. Station names and streams belong to their broadcasters. Lists come live from Radio Browser by tag.

## 9. State

| Item | Where | Kept |
|---|---|---|
| Favorites, custom stations, settings | IndexedDB "mellowmuffle" (localStorage "mellowmuffle:" fallback) | Until the user deletes them |
| Recently played (50) | Same | Rolling |
| Radio Browser server list | Same | 24 hours |
| Last search results | Same | Until next search; labelled with age |
| Last list per style (`purpose:<tab>:<tag>`) | Same | Until next load of that style; labelled with age |
| Timer state | Same | Until the timer ends |

Writes are validate-then-commit. A storage failure (quota, private mode) is shown once with what will not be saved; the app keeps working for the session.

## 10. Media and size budget

- Page total at most 6 MB. The page bundles no audio; 0.2.0 is about 116 KB before the site kit.

## 11. Tests and validation

Run on the built file as distributed, through the site's own gates.
- **Site gates.** Build prints "OK <n> pages"; the self-test passes; `node --check` on every inline script; CSP repaired after inline edits; privacy, pages, PWA, kit, JS and site checks pass.
- **Browser tests** with Radio Browser and broadcaster responses served from local fixtures (no live service in tests):
  - search, paging, filters; HTTP and HLS counting (HV-010 to 012);
  - first server fails, second answers; all fail, cached results shown with age;
  - stream that never starts; stream that drops and reconnects; stream that drops for good (4.2);
  - purpose tabs, chips, exclusion, failure with cache (HV-001, 020 to 022); offline: timers and backup still work;
  - focus timer with the tab hidden, boundary chime, finished-away message; sleep timer fade, no-fade, stop; reload mid-timer (HV-030 to 034), all on a controlled clock;
  - casting with a fake `remote` (HV-043); a real Chromecast is a by-hand check;
  - old storage adopted (HV-004);
  - player bar, Media Session and stored last played agree (HV-041);
  - export, clear all, import, compare: identical; malformed and oversized imports change nothing (4.4);
  - schema migration from a fixture of the previous version (HV-003);
  - keyboard walk, focus ring, names, contrast, 375 and 1920 px, 200% zoom, light, dark, reduced motion (HV-050 to 055).
- **Live check, by hand, recorded with date:** five real stations from the Focus tab play in Chrome, Firefox and Safari; lock-screen controls on one phone; cast to one real Chromecast and let a sleep timer stop it.
- **Delivery class** claimed no higher than the evidence (s.14.2): BROWSER_VERIFIED once the browser tests pass.

## 12. Operation, maintenance and recovery

- **List upkeep.** None: purpose lists are live tag searches with `hidebroken=true`. Revisit the style tags if a tag's results thin out.
- **Service change.** If Radio Browser changes its API or goes away, every list shows the unavailable state with its last saved copy; timers keep working. Recovery is a release with the new interface.
- **User recovery.** Backup is the dependable copy, said on the page; a browser page-save is not the save workflow.
- **Versioning.** MAJOR for schema or behaviour breaks, MINOR for compatible features, PATCH for fixes; no release without a material change.

## 13. Acceptance

v1 is accepted when all of these hold:
1. Every HV requirement has a passing test or a recorded, reasoned exception.
2. Site gates and browser tests pass on the published commit, and the deploy is green.
3. A cold run by someone new: a Focus station plays in one tap; a station found and saved within three actions; a sleep timer stops sound; a backup restores on a fresh browser profile. The result is recorded as evidence.
4. Rights record complete: no bundled audio; any copied code with its notice.
5. Privacy note and CSP match each other and the real network contacts seen in the browser test.
6. The full Omnevum review rounds report no BLOCKING finding.

## 14. Decisions

- D1. New app, not an extension of TickleTodo or StreamScholar: TickleTodo promises no network and is a task app; StreamScholar is an offline link list. A later, separate idea: TickleTodo's focus timer could offer generated ambient noise, which needs no network.
- D2. Runtime class SELF_CONTAINED with stated offline journeys.
- D3. No HLS library in v1: keeps `connect-src` to Radio Browser only and the page small. Revisit if many stations in the purpose lists are HLS-only.
- D4. No station logos: each would contact the station's server and widen the CSP.
- D5. Clean-room code; ideas from MIT projects only.
- D6. No bundled audio (since 0.2.0); SomaFM and YouTube excluded.
- D7. Built after the Omnevum ASSURED deadline (2026-11-30 04:30 UTC) so the reviewed commit stays unchanged.

## 15. Open items

- O1. Fuller name check for "MellowMuffle" (stores, trademarks). Owner.
- O2. Closed in 0.2.0: no bundled audio.
- O3. Closed in 0.2.0: the curated list is replaced by live tag searches.
- O4. Read Radio Browser's guidance again at build (section 4.1 facts age).
- O5. Confirm background play behaviour on current iOS and Android browsers; state the result on the page.
- O6. Closed 2026-12-13: SomaFM refuses third-party apps, so its streams are excluded by host.
- O7. Cast to a real Chromecast from Chrome on desktop and Android, including a sleep timer ending while casting. Owner, by hand.
