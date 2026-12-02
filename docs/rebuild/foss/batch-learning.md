# Learning FOSS survey

Recorded: 2026-12-02. Group: Learning (`learning`).

---

## Knowledge Distiller engine + 15 course readers

**Topic order reference:** `shfqrkhn/syllabus-outline` (RepoRadar ledger, reference only; see `docs/rebuild/course-engine-pedagogy-audit.md`). Outline scans are not course content.

**Goal:** Offline course reading with spaced repetition.

**UX emulate:** Brilliant chapter flow; per-course lines in `ux-emulate-index.md` (15 readers).

**Best-in-class bar:** FOSS — Anki (AGPL ref), Mnemosyne; Commercial — Brilliant.

**Gaps:** Fixed ladder until FSRS promoted; 15 tiles correct per P-05; three.js only in BlueprintBuddy lazy embed.

| Candidate | Decision |
| --- | --- |
| ENGN-KD-App 1.6.x | keep evolve |
| FSRS-5 in-tree (pmquiz) | adopt to `sources/engine` |
| ts-fsrs 6.x | reject CSP/ESM |
| three.js 0.186.x | keep lazy BlueprintBuddy only |

**Synergy:** Shared FSRS cards across readers via `study-engine` namespace pattern in storage-map.

**Bar:** WCAG reader mode; offline full; export course progress JSON.

---

## ProjectPopQuiz (`pmquiz`)

**Goal:** Exam prep with FSRS.

**UX emulate:** Anki mobile review session.

**Best-in-class bar:** Anki; PM exam prep apps.

**Gaps:** Engine source for FSRS — best on site; promote to engine in Phase 5.

**Decision:** adopt FSRS as hub engine default.

---

## PlaylistProf YouTube Channels (`youtube-subscriptions` / StreamScholar; one rebuild PR per #50, not a new tile)

**Goal:** Learning channels offline; upgrade adds in-app study playback.

**UX emulate:** FreeTube grid plus Notability timestamp notes.

**Best-in-class bar:** FOSS — FreeTube (AGPL, no vendor), NewPipe (GPL ref); Commercial — Notion Web Clipper style notes.

**Gaps today:** Catalogue only; undated subscriber counts; no player.

| Candidate | Licence | Activity | Size | Decision |
| --- | --- | --- | --- | --- |
| hls.js light 1.7.x | Apache-2.0 | pushed 2026-12-02 | light ~103 KB gzip cited in plan from Video.js comparison **unverified here** | adopt lazy |
| Invidious/Piped APIs | AGPL/docs | network opt-in | 0 shipped | reference-only |
| In-tree FSRS | MIT hub | — | small | adopt 1.0 |

**Synergy:** Notes export; optional FSRS with ProjectPopQuiz engine, not shared deck without import.

See `docs/plans/PlaylistProf-PLAN.md` for CSP allowlist and SponsorBlock CC BY-NC-SA handling (**reference-only data**).

---

## RiffReady Music Practice (`riffready-music-practice`)

**Goal:** Tab practice with offline playback.

**UX emulate:** Songsterr play-along focus.

**Best-in-class bar:** FOSS — alphaTab (MPL exception P-14), TuxGuitar; Commercial — Songsterr.

**Gaps:** 3.49 MB measured (SIZE.md); below Songsterr play-along polish; trademark note documented.

| Candidate | Decision |
| --- | --- |
| alphaTab 1.9.0 MPL | keep approved exception |
| SONiVOX sf3 | keep with notice |

**Synergy:** None required; lazy tile.

---

## WalkthroughWizard (`hades-eris-protocol`) / LevelLore hold (P-06)

**Goal:** Game walkthrough guides.

**UX emulate:** IGN skill tree navigation.

**Best-in-class bar:** IGN wikis (commercial content depth).

**Gaps:** Content hold; no patch stamp.

**Decision:** structural migration only; rename LevelLore per #50 without new FOSS.