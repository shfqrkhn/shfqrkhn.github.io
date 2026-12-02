# FOSS shopping log

Per-app and shell library decisions for the rebuild. Qualification matches SourceSifter (method catalogue): MIT-compatible licence, maintenance, size, no telemetry, strict Content-Security-Policy, offline use. Libraries vendored in-tree; no runtime CDN.

Recorded: 2026-12-01. Status `adopt` means ship in rebuild; `keep` means retain current inline code; `decline` means do not add.

## Shell and platform

| Item | Decision | Notes |
| --- | --- | --- |
| Workbox | decline | Current hand-rolled worker already matches per-app caches; Workbox adds weight without rollback clarity |
| idb / Dexie (shell) | adopt idb 8.x | Thin IndexedDB wrapper for vault only; vendored single file |
| peerjs | adopt for phase 5 (BlueprintBuddy only) | WebRTC classroom join; not vendored for RepoRadar |
| qrcode.js | adopt for RepoRadar phase 5 | QR offer strings; pin in `sources/reporadar/vendor-lock.json` |
| PDF.js | adopt for RepoRadar phase 5 | Apache-2.0; legacy worker build for offline readme extract |
| dictionary-en (wooorm/dictionaries) | adopt for RepoRadar phase 5 | MIT Hunspell en; npm pin 4.0.0 |
| Comlink | decline | Shell iframes use postMessage first |

## NoodleNudge Journal

**Target:** Chart moods; encrypt journal export.

| Project | Licence | Decision | Why |
| --- | --- | --- | --- |
| Chart.js 4.6.x | MIT | adopt | Pin one copy in builder; shared with SproutScheduler |
| DOMPurify 3.5.x | Apache-2.0 OR MPL-2.0 | adopt | Trusted Types report-only path |
| Bootstrap 5.3.9 | MIT | decline | Remove on rebuild; use kit components |

## HumHaven Radio

**Target:** Background audio, lock screen hints, optional cast.

| Project | Licence | Decision | Why |
| --- | --- | --- | --- |
| Media Session API | Web standard | keep | Baseline limited; feature detect |
| Google Cast Web Sender | Google terms | adopt | Progressive enhancement; needs connect-src for cast infra when used |
| Remote Playback API | Web standard | adopt | TV remote UI where supported |
| webkitPlaybackTargetAvailability | Apple API | adopt | AirPlay button where WebKit exposes it; graceful omit elsewhere |
| hls.js 1.7.x | Apache-2.0 | decline | npm unpack over budget; native HLS on Safari only |
| Moodist / Freesound CC0 clips | mixed | adopt subset | CC0 only; per-file licence in bundle manifest |

## FlexxFiles Workout Log

| Project | Decision | Why |
| --- | --- | --- |
| Native IndexedDB | keep | Conflict UI already matches product needs |
| Dexie | decline | No ORM needed for sets schema |

## TickleTodo Tasks

| Project | Decision | Why |
| --- | --- | --- |
| Hand-rolled CSV | keep | RFC 4180 plus formula guard matches OWASP CSV guidance |

## PennyPlanner Budget

| Project | Decision | Why |
| --- | --- | --- |
| Dexie 4.4.7 | adopt | Pin; migration from 4.0.x |
| Recharts / lodash | audit | Reachability check on bundled lodash before pin |
| @faker-js/faker | decline | Remove from production bundle |
| @google/generative-ai | decline | User keys only via fetch; no bundled SDK |

## TrendTracker Charts

| Project | Decision | Why |
| --- | --- | --- |
| uPlot 1.6.32 | adopt | Fixes GHSA prototype pollution |
| PapaParse 5.7.1 | adopt | Hygiene |
| Dexie 4.4.7 | adopt | Hygiene |
| React 19.3.1 | adopt | Stay on current major |

## PromptPlayground AI Chat

| Project | Decision | Why |
| --- | --- | --- |
| Native Web Crypto | keep | Vault matches OWASP PBKDF2 work factor |
| marked | decline | Escape-first markdown stays |
| langchain | decline | Size and egress |

## ProjectPopQuiz Exams

| Project | Decision | Why |
| --- | --- | --- |
| In-tree FSRS-5 | adopt as engine default | Promote to `sources/engine` for all readers |
| ts-fsrs 6.x | decline | ESM and CSP friction; own port is smaller |

## Knowledge Distiller readers (15 courses)

**Target:** One reader engine, course data packages, optional lazy game embeds.

| Project | Decision | Why |
| --- | --- | --- |
| ENGN-KD-App 1.6.x | keep evolving | h() builder, no framework |
| three.js 0.186.x | keep in BlueprintBuddy embed only | Lazy load; 14.8 MB exception documented |
| FSRS from pmquiz | adopt | Shared spaced repetition |

## BlueprintBuddy Systems Design Lab

| Project | Decision | Why |
| --- | --- | --- |
| AuctionAcademy embed | keep lazy | Never precache; same route as course tile |
| AST-RIX style WebRTC | adopt pattern | peerjs plus QR; no signaling server |

## SproutScheduler Planting Calendar

| Project | Decision | Why |
| --- | --- | --- |
| Chart.js 4.6.x | adopt | Shared vendor copy |
| AAFC frost normals | keep data | Attribution in page |
| Canadian crop primary source | adopt when found | Replace US-only extension table |

## GearGuardian Care

| Project | Decision | Why |
| --- | --- | --- |
| No new libs | keep | Add dated manual citations in data pass |

## MeepleMentor Board Game Guides

| Project | Decision | Why |
| --- | --- | --- |
| React 18 UMD | keep until rebuild | Single bundle; migrate to web components later |

## SpoonSpool and LevelLore

Structural migration only (pages still ship under legacy slugs until a registry rename). No new FOSS until content work resumes.

## StreamScholar YouTube Channels

| Project | Decision | Why |
| --- | --- | --- |
| None | keep | Static lists; add `asOf` dates in data pass |

## WorldCupWizard, HandheldHunter, BuildBoss, StepSleuth, DecisionDesk, MeetingMediator

Archived. Keep code frozen; WorldCupWizard may adopt openfootball/worldcup.json (CC0) for static snapshots.

## Service worker and tests

| Project | Decision | Why |
| --- | --- | --- |
| Hand-rolled sw.template.js | keep | Per-app caches plus shell hash |
| axe-core 4.14.x | adopt dev-only | Playwright accessibility report |
| Lighthouse CI | decline | Local Playwright plus size gates suffice |

## SourceSifter coordination

When an `adopt` row ships, add the repository through SourceSifter qualification (licence, maintenance, size, CSP, offline). Do not duplicate bookmark entries. Rebase on main before editing `sources/method/TECH-AINT-GH-Omni-Resource-Catalogue-v*.html`.

## HumHaven casting (Phase 2)

| Project | Decision | Why |
| --- | --- | --- |
| Google Cast Web Receiver | adopt when wired | User-initiated stream URL; no Google account in app |
| AirPlay (Safari) | adopt when supported | `webkitShowPlaybackTargetPicker` or audio element AirPlay; feature-detect only |
| No always-on discovery | keep | Avoid background network when radio is idle |

## Declined global patterns

- Runtime npm or CDN loaders
- Analytics or error reporting SDKs
- Fonts from third-party hosts
- Frameworks for pages already under 3 MB without clear win