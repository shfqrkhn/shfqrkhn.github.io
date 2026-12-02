# PlaylistProf upgrade plan

Status: upgrade plan for the existing Learning app, not a new hub tile. Date: 2026-12-01. Implement against the post-#20 name and path. Do not add a registry page. Do not invent a second YouTube app.

## Purpose

PlaylistProf is the Omnevum learning app for educational YouTube. Today it is an offline catalogue of teaching channels. This upgrade keeps that catalogue and adds in-app watching, courses, timestamped notes, transcripts and spaced review, all stored on the device.

The job stays learning, not a general YouTube client. Trending, comments, dislike counts and social features stay out.

## Group, topic and identity

After pull request #20 lands, the app is:

| Field | Value |
| --- | --- |
| id | `playlistprof-youtube-channels` |
| title | PlaylistProf YouTube Channels |
| kind | `references` (unchanged) |
| slug | `playlistprof-youtube-channels` |
| source | `apps/APPS-GUID-PlaylistProf-v*.html` (today: v1.1.7) |
| topic | `learning` |
| group | Learning |
| address | `/references/playlistprof-youtube-channels/` |
| hue | 315 |
| lazy | `true` |
| tagline today | Learning video channels |

Until #20 merges, main still uses id `youtube-subscriptions`, title StreamScholar YouTube Channels, source `apps/APPS-GUID-StreamScholar-v1.1.7.html`, and slug `streamscholar-youtube-channels`. Aliases already cover the old addresses. Implement on the post-#20 tree, or rebase onto it. Keep reading the legacy look key listed below.

P-04: this is a fold-in, not a new app. StreamScholar / PlaylistProf already owns teaching channels. A separate player would duplicate the tile and split user data.

## Registry edit (same entry, no new page)

Keep id, kind, slug, source glob, topic, hue and title. Update blurb, keywords and tagline so the subject stays true after playback lands:

- blurb: "Watch and study teaching channels, with notes, transcripts and review, on this device."
- tagline: "Study teaching videos" (40 characters or fewer)
- keywords: add `player playlist transcript notes review course captions`

Do not rename the pun. Title can stay PlaylistProf YouTube Channels; the blurb carries the new job.

## Current features (v1.1.7)

- A shipped JSON catalogue, `dataVersion` 1.2 (2026-11-11): 64 channels in nine teaching groups (Science and Ideas, Engineering and Practical Skills, Technology and AI, Finance and Economics, Urbanism and Global Systems, Current Affairs and Critical Thinking, Health and Anatomy, Storytelling and Media Analysis, Unique Perspectives and Entertainment).
- Each row has name, YouTube URL, saved subscriber count and a one-line description. Counts are undated snapshots.
- Search, sort (default, fewest subs, most subs) and group filter. Result count. Works offline.
- Channel links open YouTube in a new tab. There is no in-app player.
- "Edit channels" today means edit the HTML file in a text editor. No in-app library export.
- Look control uses `hub.prefs.v1` and the legacy key `ytsubs.look`.
- Tests in `converge/tests/StreamScholar/test_streamscholar.py` cover look, merge, corrupt prefs and quota. Keep them green; extend them.
- Size today: about 85 KB. The Newsreader font is already embedded (OFL-1.1).

Gap: `ytsubs.look` is not in `sources/rebuild/storage-map.json`. Add it as part of this work.

## Merged feature set

### MVP (still under the 3 MB soft budget)

- Keep the shipped catalogue, search, sort, filter and offline open. Do not require a network to browse the list.
- In-app player for a video the user chose. Prefer progressive `formatStreams` on a native `<video>` element. If only HLS is offered, load the vendored hls.js light build. If neither works, offer "Open on the instance" and the existing "Open on YouTube" new-tab actions.
- Backends: public [Invidious](https://docs.invidious.io/api/) and [Piped](https://docs.piped.video/docs/api-documentation/) HTTP APIs. Do not vendor those codebases (Invidious is AGPL). Call only unauthenticated endpoints.
- Instance policy, required by Omnevum CSP (P-10, `check_pages.py`): ship a reviewed `connect-src` and `media-src` allowlist of official directory plus API hosts that actually allow this origin. Health-score and fail over only among that list, after the user clicks "Check backends" or presses Play. Do not fetch a directory on page load. A typed host that is not on the list cannot be fetched; offer a new-tab open instead. Adding a host is a later app release that updates the CSP.
- CORS reality (checked 2026-12-01): [api.invidious.io](https://api.invidious.io/?sort_by=cors) listed only one HTTPS instance with both `cors` and `api` set. Most public Invidious servers expose neither. Piped documents more API hosts ([TeamPiped instances](https://github.com/TeamPiped/documentation/blob/main/content/docs/public-instances/index.md)). Probe allowlisted hosts at click time; keep only those that succeed from this origin.
- Local courses: user-made ordered playlists of videos, optional title and notes. The shipped groups remain the default spine.
- User channel overlay: add or hide channels in local data. Never rewrite the shipped JSON. Hidden shipped rows can be restored.
- Timestamped notes, clickable to seek. Watch progress and a local queue. Resume the last position.
- Captions from Invidious `GET /api/v1/captions/:id` (WebVTT with `lang`) or Piped stream subtitles. Show a transcript panel. Search the transcript. Turn a cue into a note. If captions are missing, say so.
- Look, catalogue and notes work offline. Playback and captions need a user-started network.
- Export and restore user data as JSON. Import subscriptions and playlists from FreeTube JSON, NewPipe JSON, OPML and Google Takeout YouTube CSV/JSON, as an overlay (see migration).
- Factory reset of this app's keys only. Declare every key in the storage-map, including `ytsubs.look`.

### 1.0

- Spaced review of notes and marked transcript cues, using the in-tree FSRS-5 port already used by ProjectPopQuiz ([Open Spaced Repetition](https://github.com/open-spaced-repetition/awesome-fsrs)). Prefer promoting that port to `sources/engine` if that work has landed; do not vendor ts-fsrs (already declined in FOSS-SHOPPING).
- Optional [SponsorBlock](https://wiki.sponsor.ajay.app/w/API_Docs) skip, user-started, categories chosen in settings (sponsor, intro, outro, selfpromo, interaction, and chapters). Call `https://sponsor.ajay.app` (add it to `connect-src`). Prefer the hash-prefix endpoint so the API sees a prefix, not a raw video id. Attribution required. The API and database are CC BY-NC-SA 4.0: do not vendor or ship the database; the MIT app must work with the feature off; show the licence and a link. No automated submissions.
- Optional [DeArrow](https://wiki.sponsor.ajay.app/w/API_Docs/DeArrow) titles and thumbnails from the same API, also optional and attributed, never overwriting the canonical title without a toggle.
- Course view: play the next item, show note counts, due review counts and progress.
- Thumbnail images fetched through the allowlisted instance and shown as `blob:` URLs. Do not add `i.ytimg.com` to `img-src`.

### Later

- Instance-proxied "pin for offline" of a stream the backend already serves, only with a clear YouTube terms warning, and only into OPFS/vault, never into the service worker cache. Default is off. If legal review of terms is not clear, leave this out.
- Read-only comments, rendered as text only, if they prove useful for study. No posting.
- User-submitted SponsorBlock or DeArrow is out of scope unless a later plan deals with the API rules.

## Architecture

Stay a single static page (or a bundle only if a worker file is required for hls.js). Reuse the kit, Tabler icons, look tokens, vault, storage-map, factory-reset module and shared service worker. Do not register a second worker.

Modules inside the page: catalogue (existing renderer), instance manager (allowlist, probe, failover), player, courses, notes, transcript, review, import/export. `descriptionHtml` and other HTML from APIs are untrusted; display `description` and captions with `textContent` or a text VTT parser, never `innerHTML`.

CSP additions are explicit hosts, not `*` or `https:`. Include `https://api.invidious.io` only if the user-started directory refresh stays, plus each allowlisted API origin, plus `https://sponsor.ajay.app` when that feature ships. If a stream URL is on `*.googlevideo.com`, prefer the instance proxy so Google is not contacted from this origin. If a proxy is unavailable and a direct media URL is the only option, disclose that the browser will contact Google's CDN, and add the narrowest media-src that `check_pages.py` allows. Recompute script hashes with `python builder/rename.py --repair-csp`.

The shared worker may cache the app shell. It must not cache watch history, notes, instance API bodies or media.

## Vendored dependencies

| Library | Licence | Role | When | Size note |
| --- | --- | --- | --- | --- |
| hls.js light | Apache-2.0, [github.com/video-dev/hls.js](https://github.com/video-dev/hls.js), 1.7.x in 2026 | HLS when no progressive MP4 | MVP, lazy-init on need | Light build about 329 KB min / 103 KB gzip (2026 Video.js comparison). Do not ship the full build, dash.js or Shaka unless progressive and HLS both fail in tests. |
| In-tree FSRS-5 | already in ProjectPopQuiz, no extra licence | Review scheduling | 1.0 | A few KB |

No runtime CDN. Pin digest and notice at implementation. The existing Newsreader embed stays.

Rejected: dash.js and full Shaka in MVP (size, DRM surface). Video.js or Plyr chrome (native controls plus kit styling are enough). Return YouTube Dislike (little learning value, extra host and quota). FreeTube, NewPipe or LibreTube as vendored apps (wrong platform, AGPL/GPL risk). yt-dlp or any DRM circumvention. A custom instance field that fetches a host outside CSP. Auto-download of media. Fetching YouTube RSS (`youtube.com/feeds/videos.xml`) from the page (no CORS, would also put YouTube in `connect-src`).

## Data model and storage keys

Namespace after #20: `playlistprof-youtube-channels`. All new keys are additive. Nothing existing is removed or renamed until a tested migration has copied it.

| Key | storage-map | Migration |
| --- | --- | --- |
| `ytsubs.look` | add to `exactKeys` -> `playlistprof-youtube-channels` | Keep reading and writing it for the look control, same as today, so old browsers keep their look. |
| `hub.prefs.v1` | already a hub key | Keep merging `look` as today. Per-app factory reset must not delete this key. |
| `playlistprof.prefs.v1` | `exactKeys` | Schema version, chosen instance id (from allowlist), skip categories, dearrow toggle, playback prefs. |
| `playlistprof.library.v1` | `exactKeys` | User-added channels, hidden shipped ids, courses (id, title, ordered video ids, created time). |
| `playlistprof.notes.v1` | `exactKeys` | Notes: video id, time, text, created time, optional cue id. |
| `playlistprof.progress.v1` | `exactKeys` | Watch position, queue, local history (video id, last time, completed). |
| `playlistprof.review.v1` | `exactKeys` | FSRS cards pointing at notes or cues. |
| `playlistprof.instances.v1` | `exactKeys` | Last probe results for allowlisted hosts only, with a fetched-at time. |

If values grow large, store the same shapes in the vault under ns `playlistprof-youtube-channels` and keep the localStorage keys as a small pointer or a compatibility copy until migration tests pass. Prefix rule `^playlistprof\.` is also acceptable, but list exact keys so the reset gate can see them.

Import rule: merging a FreeTube, NewPipe or Takeout file adds channels and courses; it does not delete shipped catalogue rows or existing user rows. Duplicates match on channel id or canonical URL.

## Offline behaviour

Cold open, catalogue, search, notes, courses, progress and review work with the network off. Play, captions, SponsorBlock, DeArrow and feed refresh start only on a click and fail clearly when offline or when no allowlisted host is healthy. The Update-ready toast from the shared worker must not wipe user data.

## Privacy, terms and threat model

- No YouTube login, cookies or credential import. Takeout is a local file the user provides.
- No private data in URLs or link previews. Do not put notes or history in the query string. A shareable `?v=` video id is optional and public only.
- Do not cache private or personalised data in the service worker.
- Instance operators and SponsorBlock see IP addresses and may see video ids (use the hash-prefix API where possible). Disclose this before the first network action.
- Public Invidious and Piped instances are unstable. Official Invidious documentation already tells people to self-host when they can, and warns that unlisted instances are untrustworthy. The app must stay useful as a catalogue when every instance fails.
- YouTube terms may restrict unofficial clients and downloads. State that risk in Help. Streaming uses URLs the chosen backend already returns. No DRM circumvention.
- SponsorBlock and DeArrow data are CC BY-NC-SA 4.0 and are not part of the MIT tree.
- Treat API HTML as hostile. Bound response size. Time out hung probes.

## Accessibility

WCAG 2.2 AA. The player must be keyboard operable (play, pause, seek, captions, skip). Notes and transcript are real text, not only canvas. Icon buttons have accessible names. axe-core in CI on catalogue, player, course and review views. Existing look contrast stays. Reduced motion: no unexpected auto-skip animation; skip can be instant.

## Test plan

- Keep the current look tests. Add a rename-safe path so they still run after #20 (update the test URL and folder when the rename lands).
- Unit: catalogue parse, overlay hide/add, import of fixtures for FreeTube, NewPipe, OPML and Takeout, FSRS card replay, VTT to notes, failover order, CSP host check (refuse a non-allowlisted URL).
- Playwright: offline catalogue; play is blocked or explained when offline; a mocked allowlisted API plays a fixture video; notes seek; export and restore; factory reset clears `ytsubs.look` and `playlistprof.*` but not `hub.prefs.v1` or other apps; import is additive.
- Network: first load with a mocked empty network makes no Invidious, Piped or SponsorBlock request.
- axe-core on the four views. Manual captions and keyboard pass before 1.0.
- Size: fail the PR if the published page exceeds 3 MB without a written budget note, or exceeds the 25 MB file ceiling.

## Acceptance criteria

- AC-1: Offline, the 64 shipped channels still search, sort and filter as in v1.1.7.
- AC-2: User overlay, courses, notes, progress and review survive a reload and a full export/restore.
- AC-3: Imports are additive and do not drop shipped or existing user rows.
- AC-4: `ytsubs.look` and every new key are in the storage-map. App factory reset clears them and does not clear hub prefs.
- AC-5: No backend request runs until the user starts Play, Check backends, or an equivalent labelled action.
- AC-6: Playback uses only allowlisted hosts. A custom host not on the list is a new-tab open, not a fetch.
- AC-7: Captions render as text. API HTML cannot run script.
- AC-8: Published size stays under 3 MB in MVP and 1.0 with only the hls.js light build added.
- AC-9: SponsorBlock and DeArrow are off by default, attributed, and removable without breaking the app.
- AC-10: axe-core and the old look tests pass.

## Risks

- CORS and instance churn can make in-app play fail often. The catalogue and notes must remain the useful core.
- A static CSP allowlist will go stale. Refresh it when the app is released, and keep new-tab fallbacks.
- Direct googlevideo URLs leak playback to Google and may trip CSP. Prefer instance proxy.
- CC BY-NC-SA data must not be copied into the repo.
- YouTube terms and official API policy can change. Help text must stay honest.
- Test folder and source file names change in #20. Coordinate with that rename so CI paths move once, without data loss.