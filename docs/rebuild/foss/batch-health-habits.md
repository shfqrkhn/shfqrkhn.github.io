# Health and Habits FOSS survey

Recorded: 2026-12-02. Group: Health and Habits (`health`, `food`).

---

## NoodleNudge Journal (`noodle-nudge`)

**Goal:** Private daily reflection, mood tracking, encrypted journal offline.

**UX emulate:** Day One journal plus Moodnotes calm chart.

**Best-in-class bar:** FOSS — Day One–class privacy (local encryption), moodChart in Apple Health style; FOSS refs: Standard Notes (MIT, E2E optional), Logseq (AGPL, reference-only for graph). Commercial — Day One, Reflect.

**Gaps today:** Bootstrap chrome; mood charts below Day One polish; innerHTML without DOMPurify on all paths; no Trusted Types report-only; export strong but no cross-app mood feed (intentional).

| Candidate | Licence | Activity | Size | Telemetry | Offline | Decision |
| --- | --- | --- | --- | --- | --- | --- |
| Chart.js 4.6.2 | MIT | release 2026-11-23 | unverified min in page | none | yes | adopt shared |
| DOMPurify 3.5.x | Apache-2.0 | pushed 2026-12-02 | small build | none | yes | adopt |
| Bootstrap 5.3.x | MIT | — | large | none | yes | reject on rebuild |
| Web Speech API | standard | Baseline limited | 0 | none | yes | reference-only chip |

**Synergy:** Exports encrypted backup; vault ns `noodle-nudge`. No inbound auto-import.

**Plain Notes:** keep text-first notes; no rich editor SDK (see `data-licences-and-quality.md`).

**Bar checklist:** WCAG on journal controls; offline full; JSON export AC in specs.

---

## MellowMuffle Radio (`humhaven-radio`; rename per #50)

**Goal:** Ambient and radio listening offline-capable.

**UX emulate:** Endel ambient player calm mode.

**Best-in-class bar:** FOSS — Softvelum Radio Browser clients, Moodist (MIT sounds, mixed audio licences); Commercial — Spotify offline (not comparable; no account path).

**Gaps today:** v0.1.0 minimal; Media Session optional; no bundled CC0 pack yet; HLS stations unsupported without huge hls.js.

| Candidate | Licence | Activity | Decision |
| --- | --- | --- | --- |
| Media Session API | web | Baseline limited | keep feature-detect |
| hls.js 1.7.x | Apache-2.0 | pushed 2026-12-02 | reject (npm unpack ~33 MB unverified for light build) |
| CC0 Freesound subset | per file | manual pick | adopt data pass |
| Google Cast sender | Google terms | network opt-in | adopt PE |

**Synergy:** Independent audio; no vault coupling.

---

## TickleTodo Tasks (`done-depot`)

**Goal:** Checklists and habits offline.

**UX emulate:** Things checklist density.

**Best-in-class bar:** FOSS — Etar-less task: Org mode mobile (complexity ref), Quire offline (commercial); FOSS — Any.do clone patterns in `tasks.md` ecosystems.

**Gaps today:** Strong CSV guard; export naming minor; no FSRS (not needed).

| Candidate | Decision | Why |
| --- | --- | --- |
| Hand-rolled CSV | keep | OWASP formula guard |
| Dexie | reject | localStorage sufficient |

**Synergy:** Could accept habit streak export CSV; no automatic link to NoodleNudge (reject silent nudge).

---

## FlexxFiles Workout Log (`strength-tracker`)

**Goal:** Strength training log with conflict review.

**UX emulate:** Hevy set logger.

**Best-in-class bar:** FOSS — wger (AGPL, server; reference-only), Hevy (commercial), FitNotes simplicity.

**Gaps today:** Solid IDB; needs DOMPurify pass on imports; export filename backlog item.

| Candidate | Decision |
| --- | --- |
| Native IndexedDB | keep |
| DOMPurify | adopt on rebuild shared |

**L-093 exercise art:** bryllim/workout-guide CC BY-SA 4.0 assets; adopt bounded subset with notice, not full 906 SVG inline.

**Hand-off:** Export CSV for TrendTracker optional user path.

---

## StepSleuth Step Counter (`stepsleuth-steps`, archived)

**Goal:** Archived step tool.

**UX emulate:** Apple Health steps widget.

**Best-in-class bar:** FOSS pedometer libs mostly native sensors (not static). **Gaps:** frozen. **Decision:** keep archived; no new FOSS.

---

## RecipeRolodex (`apex-egg-salad`) / SpoonSpool hold (P-06)

**Goal:** Recipe scaling and food planning offline.

**UX emulate:** Paprika recipe sheet and scale slider.

**Best-in-class bar:** FOSS — Tandoor, Mealie (AGPL, reference-only); Paprika (commercial) for UX polish.

**Gaps today:** Content hold; US-centric; no Canadian nutrition cite; rename-only until SpoonSpool lands (#50 name map).

| Candidate | Decision |
| --- | --- |
| None new | structural migration |
| Open Food Facts | reference-only | ODbL plus CC BY-SA photos; see `data-licences-and-quality.md` |

**Synergy:** Shopping list export could feed PennyPlanner manual import later (documented optional CSV; not auto).