# FOSS audit of Omnevum projects

Date: 2026-11-29. Mode: read only. Nothing in any project was edited, built, run or served. Written by an AI audit agent. Open items are tracked in `docs/BACKLOG.md`.

## Resolution status (2026-12-11)

All 15 audit items have been resolved or closed, with zero pending items remaining in `docs/BACKLOG.md`:

- **Items #1-#13 and #15 (Resolved):** Implemented and merged (dependency pins and upgrades, FSRS-5 study engine, third-party notices, axe-core 4.14.1, DOMPurify 3.5.0 and Trusted Types, shared Chart.js 4.6.2, offline openfootball CC0 snapshot, guide provenance dates, Canadian crop offsets, and lodash reachability/notices).
- **Item #14 (Closed, won't-do):** PennyPlanner is a pre-built minified bundle with no separate upstream TypeScript source tree in this repo (see `docs/rebuild/carryover.md`).

## Scope and method

- **Projects.** Two projects are in scope: the site repo shfqrkhn.github.io-main, and HumHaven (its spec only).
  - Skipped by rule: learn-wt and minors-wt (*-wt), .docs, ADIS and .obsidian.
  - OmniWork-minors.md is a note, not a project.
- **Site inventory.** Greps and small reads of:
  - sources/apps/*.html (35 pages)
  - sources/engine/ENGN-KD-App-1.6.0.js
  - sources/nesteggninja (notices and bundle file names)
  - builder/sw.template.js
  - converge/RADAR.md, app-goals.json and resource-map.json
- **Verified today from primary sources:**
  - GitHub REST API: licence, archived flag, last push and latest release for each repo.
  - npm registry: version, licence and unpacked size.
  - GitHub Advisory Database.
  - webstatus.dev: Baseline status.
  - Radio Browser /json/stats.
  - OWASP Password Storage cheat sheet and the OWASP CSV Injection page.

  Context7 tools were not available in this session, so primary sources were queried directly.

## Top 15 changes, ranked by user value per unit of effort

Effort: S is under 1 hour, M is half a day, L is a day or more. Every change keeps routes, storage keys and the strict CSP, and vendors the file inline with no runtime CDN.

1. **TrendTracker: pin uPlot and bump two libraries.** Effort S.
   - Change: replace the unversioned uPlot with uPlot 1.6.32 (MIT, 2025-03-14).
   - Why: GHSA-34q8-jcq6-mc37 (prototype pollution, high) affects versions below 1.6.31, and the page says "Version not recorded".
   - Also: PapaParse 5.5.3 to 5.7.1, and Dexie 4.4.2 to 4.4.7 (same major).
   - Risk: low. Test the import/export round trip.
2. **HumHaven spec: Media Session as progressive enhancement.** Effort S.
   - Why: webstatus.dev rates Media Session as Baseline "limited". HV-040/041 must pass with no lock-screen controls.
   - Screen Wake Lock is Baseline "newly" (2025-03-31), if it is ever needed.
3. **Site builder: axe-core 4.14.1 (MPL-2.0, 2026-11-16) in the existing Playwright browser tests, dev-only.** Effort M.
   - selftest.py has no axe, Lighthouse or pa11y today.
   - Never shipped in pages, so MPL file-level copyleft does not reach page code.
   - Risk: low. Start report-only.
4. **Study engine and 15 readers: replace the fixed 1/3/7/21/60-day ladder with FSRS.** Effort M.
   - Cheapest path: move ProjectPopQuiz's own PMQ_FSRS (FSRS-5, no dependency) into sources/engine, so every reader inherits it.
   - Alternative: vendor ts-fsrs 6.0.1 (MIT, 2026-11-22, FSRS-6).
   - Risk: medium. Ladder state must be migrated to FSRS cards without loss, and the old keys must stay readable.
5. **Third-party notices: fill in missing versions.** Effort S.
   - Missing: uPlot (TrendTracker), lodash and the "not recorded" rows (planner), and PennyPlanner's "original build" list.
6. **Trusted Types in report-only CSP on pages with many innerHTML sites.** Effort M per page.
   - Trusted Types has been Baseline "newly" since 2026-02-24.
   - NoodleNudge first (about 60 sites, a private journal), then FlexxFiles (25), PromptPlayground (23), WorldCupWizard (24).
   - Where a site must accept HTML, route it through DOMPurify 3.5.0 (MPL-2.0 OR Apache-2.0, 2026-11-22).
   - Risk: medium. Enforce only after report-only shows no violations.
7. **Chart.js 4.4.2 to 4.6.2 (MIT, 2026-11-23) in SproutScheduler and NoodleNudge.** Effort S.
   - Vendor one copy in the builder and inline it by marker, as the engine already is.
   - No advisory affects 4.4.2.
8. **NoodleNudge: Bootstrap 5.3.3 to 5.3.9 (MIT, 2026-11-11).** Effort S. Hygiene; no advisory affects 5.3.x.
9. **WorldCupWizard (archived): replace dead live fetches with a bundled, dated snapshot.** Effort S.
   - The page's own connect-src allows only en.wikipedia.org and api.open-meteo.com, so the ESPN fetch is dead.
   - Source: openfootball/worldcup.json (CC0-1.0, last push 2026-08-11).
10. **HumHaven bundled audio (spec item O2).** Effort S.
    - Use Freesound's CC0 filter, plus the CC0 subset of Moodist's sounds.
    - Moodist's code is MIT, but some sounds are under the Pixabay Content License, which the spec already excludes (D6).
    - Record the licence for each item, with the date it was read.
11. **HumHaven decision D3 (no HLS library): keep.**
    - hls.js 1.7.4 (Apache-2.0, 2026-10-28) is the mature option if HLS-only stations matter; npm unpacked size 33 MB would strain the 6 MB budget.
12. **Date and cite the data in weak-provenance guides.** Effort M each.
    - StreamScholar: about 65 YouTube links, counts undated.
    - GearGuardian: the page itself says it is unverified against manuals.
    - RecipeRolodex: no primary food-safety source.
    - MeepleMentor: no publisher rule citations.
    - WalkthroughWizard: no game patch stamp.
    - BuildBoss: undated prices.
13. **SproutScheduler: find a Canadian primary crop calendar.** Effort M. The crop table is from Penn State Extension (US); the frost data is Canadian (AAFC, OGL-Canada).
14. **PennyPlanner: drop dead weight.** Effort L. It ships @faker-js/faker and @google/generative-ai 0.24.1 in a 2 MB minified page. Rebuild only if sources exist; run data-loss tests.
15. **Planner and PennyPlanner: check the lodash bundled with Recharts.** Effort M. Version not recorded; GHSA-r5fr-rjxr-66jc, GHSA-xxjr-mmjv-4gpg and GHSA-f23m-r3pf-42rh may apply. Check reachability first.

## Per-project table

| Project or page | Uses now | Verdict | Reason |
|---|---|---|---|
| Study engine 1.6.0 and 15 EDUC readers | No libraries; h() builder with textContent, native dialog, localStorage, fixed ladder | Adopt FSRS (item 4) | DOM approach is safe; ladder ignores difficulty. Old engine files 1.5.5, 1.5.8, 1.5.10 still on disk |
| ProjectPopQuiz | Own FSRS-5, Workers | Keep | Best SRS on the site; source for item 4 |
| TrendTracker | React 19.2.5, Dexie 4.4.2, PapaParse 5.5.3, uPlot (unknown), Intl | Item 1 | Latest: React 19.3.1, Dexie 4.4.7, PapaParse 5.7.1, uPlot 1.6.32. Temporal is Baseline "limited" |
| PennyPlanner | React 18.3.1, Router 6.30.0, Dexie 4.0.11, Recharts, Radix, Mantine, lucide-react, zod, date-fns, PapaParse 5.x, Faker, @google/generative-ai, decimal.js, FileSaver.js, Motion | Items 5, 14, 15 | Minified port; rebuild carries data-loss risk |
| NestEggNinja planner | React 18.3.1, Mantine, Floating UI, zustand, Dexie 3.2.7, decimal.js, FileSaver.js, Motion, lucide-react, Recharts (lodash, d3) | Items 5, 15 | Dexie 3.2.7 is above the only Dexie advisory (below 3.2.2) |
| NoodleNudge | Chart.js 4.4.2, Bootstrap 5.3.3, IndexedDB, PBKDF2-SHA256 600000, AES-256-GCM, HKDF | Keep crypto; items 6, 7, 8 | Matches OWASP minimum; risk is hand-escaped innerHTML |
| PromptPlayground | No libraries; escape-first markdown; PBKDF2 600000 vault | Keep | connect-src allows about 20 AI hosts plus *.openai.azure.com and localhost:*; review breadth |
| SproutScheduler | Chart.js 4.4.2; AAFC frost normals; Penn State crop guide | Items 7, 13 | Best provenance on the site |
| BuildBoss (archived) | Chart.js 3.7.0 | Keep | Not affected; low reach |
| AuctionAcademy | three.js 0.186.1, connect-src 'none', 14.8 MB | Keep | Page size is the issue, not the library |
| FlexxFiles | IndexedDB with conflict review, CSV formula guard | Keep; item 6 | Guard matches OWASP |
| TickleTodo | Hand-rolled RFC 4180 CSV with formula guard | Keep | Matches OWASP |
| DecisionDesk, MeetingMediator, StepSleuth (archived) | No libraries | Keep | Archived |
| HandheldHunter (archived) | Hand-rolled fuzzy search | Keep | No measured defect |
| WorldCupWizard (archived) | Poisson model; Wikipedia, FIFA, ESPN, Open-Meteo | Item 9 | ESPN path dead under own CSP |
| MeepleMentor | React 18.3.1 UMD | Keep | No need for React 19 |
| RecipeRolodex, StreamScholar, WalkthroughWizard, GearGuardian | No libraries | Item 12 | Gaps are data and citations |
| Service worker | Hand-rolled per-page caches, network first 3.5 s | Keep | Workbox adds nothing. Gap: no content-hash check when filling the cache |
| converge/resource-map.json and RADAR.md | 4 rows | Extend | Add rows for items 1, 3, 4, 9 when adopted |
| HumHaven (spec) | audio element, Web Audio, Media Session, IndexedDB, Radio Browser, CC0 audio | Keep; items 2, 10, 11 | Radio Browser: 53,518 stations, 614 broken; server repo archived since 2023-10-08 while the service runs |

## Licence notes

- Recommended code is all permissive (MIT, ISC, Apache-2.0). Apache-2.0 bundles need licence text or a link plus NOTICE content.
- DOMPurify: choose Apache-2.0 when bundling. axe-core (MPL-2.0): dev tool only.
- GitHub API reports NOASSERTION for marked, hls.js, Faker, lucide, FileSaver.js; npm lists marked MIT, hls.js Apache-2.0, lucide ISC. FileSaver.js not re-read.
- Data: openfootball CC0-1.0; AAFC OGL-Canada (attributed); Freesound varies per sound; Moodist mixed; ProtonDB data has no SPDX licence.
- Fonts are OFL-1.1. The planner's notices still say licences were not re-checked per exact version.

## What could not be verified

- Context7 documentation (tools unavailable).
- Minified and gzip sizes of browser builds (npm unpacked sizes only).
- uPlot version in TrendTracker and lodash version in the planner and PennyPlanner.
- Whether ts-fsrs 6.0.1 ESM runs in a browser under the site CSP.
- Whether PennyPlanner and the planner have rebuildable sources.
- Radio Browser's data licence; Freesound and Moodist per-item licences.
- A Canadian primary crop calendar.
- DOMPurify minified size and Trusted Types behaviour per page.
- Correctness of calculators, MeepleMentor rules text and RecipeRolodex food-safety text.
- No build, self-test or browser test was run.
