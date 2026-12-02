# Home and Gear FOSS survey

Recorded: 2026-12-02. Group: Home and Gear (`home`, `money`, `games`).

---

## PennyPlanner Budget (`frugal-ferret`)

**Goal:** Household budget and envelopes offline.

**UX emulate:** YNAB envelope flow.

**Best-in-class bar:** FOSS — Actual Budget (MIT, sync server; reference for UX), Firefly III (AGPL ref); Commercial — YNAB.

**Gaps today:** 2 MB minified monolith; Faker and Gemini SDK dead weight; lodash via Recharts unversioned; below YNAB reconciliation polish.

| Candidate | Licence | Activity | Decision |
| --- | --- | --- | --- |
| Dexie 4.4.7 | Apache-2.0 | pushed 2026-11-28 | adopt pin |
| @faker-js/faker | MIT | — | reject remove |
| @google/generative-ai | Apache-2.0 | — | reject |
| Recharts/lodash | MIT | audit | adopt after reachability test |

**Synergy:** CSV export to TrendTracker; vault ns `frugal-ferret` + legacy `nFireDB`.

**Bar:** Offline full; export QIF/CSV; WCAG — Radix helps but verify 320px.

---

## GearGuardian Care (`gear-guardian`)

**Goal:** Device care guides.

**UX emulate:** iFixit repair guide steps.

**Best-in-class bar:** iFixit (commercial content depth); manufacturer PDFs.

**Gaps:** Unverified against manuals (stated on page); needs `asOf` citations data pass.

**Decision:** keep; no runtime libs; cite manuals in content PR.

---

## SproutScheduler (`canadian-eco-garden`)

**Goal:** Frost and planting calendar.

**UX emulate:** Old Farmer planting calendar clarity.

**Best-in-class bar:** Agriculture Canada tools; Epic Gardening apps (commercial).

**Gaps:** US Penn State crop table; Canadian frost data good (AAFC).

| Candidate | Decision |
| --- | --- |
| Chart.js 4.6.2 shared | adopt |
| Canadian primary crop calendar | adopt when source found (unverified) |

**Synergy:** Share Chart.js vendor with NoodleNudge.

---

## MeepleMentor Board Game (`codex-ludus`)

**Goal:** Board game rules aids offline.

**UX emulate:** BG Stats rules quick reference.

**Best-in-class bar:** BG Stats, Board Game Arena (online ref).

**Gaps:** React 18 UMD bundle; rules text provenance.

| Candidate | Decision |
| --- | --- |
| React 18 UMD | keep until rebuild web components |
| BroadcastChannel scores | adopt pattern Phase 5 games |

---

## Archived: WorldCupWizard, HandheldHunter, BuildBoss, DecisionDesk, MeetingMediator

**UX emulate:** WorldCupWizard: FiveThirtyEight odds cards; HandheldHunter: ProtonDB list; BuildBoss: Logical Increments; DecisionDesk: Bear memo outline; MeetingMediator: Linear triage without cloud.

Frozen code. WorldCupWizard: adopt **openfootball/worldcup.json** (CC0, pushed 2026-12-01) for static snapshot per FOSS audit. Others: **keep**.

---

## TrimTuck Tools (`trimtuck-tools`, slug unchanged)

**Goal:** Local image trim and file utilities (FileFoundry batch).

**UX emulate:** Squoosh tool rail.

**Best-in-class bar:** FOSS — Squoosh (Apache, reference), Photopea (commercial), macOS Preview.

**Gaps:** v0.1.0 early; bar requires canvas ops offline, export provenance, batch limit guards.

| Candidate | Licence | Activity | Decision |
| --- | --- | --- | --- |
| fflate / UPNG | MIT | various | adopt if bundle needed |
| piexifjs | MIT | check push | reference-only EXIF strip |

**Synergy:** Export file + SHA-256 for IntelInsight evidence import (user file pick). Vault ns `trimtuck-tools` when registered.

**CSP:** no external hosts; offline first.