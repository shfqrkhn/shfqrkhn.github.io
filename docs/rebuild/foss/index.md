# Rebuild FOSS survey index

Recorded: 2026-12-02. Approved rebuild titles: `docs/rebuild/names.md` (PR #50). RepoRadar baseline: catalogue **v4.5.1** on PR #10 branch `cursor/reporadar-refresh-dec-2026-1dae` (591 identities observed 2026-12-01 per PR body). Main still ships v4.4.8 until #10 merges. Qualification rules match `converge/RADAR.md` and P-14 to P-16.

## Survey coverage

| Bucket | Count | Detail file |
| --- | ---: | --- |
| Shipped registry pages | 37 | batch files below |
| Hub installable shell | 1 | `platform-and-planned.md` |
| Method surfaces (RepoRadar, Knowledge Distiller, Prompt Clipboard) | 3 | `platform-and-planned.md` |
| Planned new (IntelInsight, SlySolve #53) | 2 | `platform-and-planned.md` |
| Rename-hold identities (SpoonSpool, LevelLore) | 2 | folded into recipe and guide batch rows; P-06 bars only |
| Fold-in upgrades (PlaylistProf on StreamScholar) | 1 | `batch-learning.md` |

**Total surveyed surfaces: 43** shipped plus **expansion pack** in `expansion-survey.md` (SlySolve, 17 ledger ids L-055..L-071 including TrimTuck B to E and AuctionAcademy lobby). SpoonSpool and LevelLore do not add pages; rename-only bars per `docs/rebuild/names.md` (PR #50). SourceSifter is the RepoRadar method-page rename, not a new app.

## How to read each app row

Every app section in the batch files includes:

1. **Goal** — everyday job in one line.
2. **Best-in-class bar** — strongest FOSS and commercial references in category (product names only; no personal data).
3. **Gaps today** — measurable distance from the bar on features, UX polish, WCAG 2.2 AA, performance, offline robustness, export portability.
4. **Candidates** — licence, last activity (GitHub `pushed_at` or release when checked), maintenance, size note, telemetry, CSP/offline fit, **adopt / reference-only / reject**.
5. **Synergy** — vault outputs another app may consume locally (opt-in, same device).
6. **UX emulate** — one line UX reference; full list in [`ux-emulate-index.md`](ux-emulate-index.md) (per-app look stays distinct).

Sizes: **min+gzip** when measured in-repo or from npm `dist` on 2026-12-02; otherwise **unverified** with reason. Stars cited only when read from GitHub API same day.

## Cross-app library reuse (DRY)

| Vendor (pin at implement) | Licence | Shared consumers | RepoRadar after #10 | Decision |
| --- | --- | --- | --- | --- |
| Chart.js 4.6.2 | MIT | NoodleNudge (MusingMug), SproutScheduler | likely present under `chartjs` slug; qualify on adopt PR | adopt one builder embed |
| DOMPurify 3.5.x | Apache-2.0 | NoodleNudge, FlexxFiles, PromptPlayground, journal HTML sites | qualify on adopt | adopt |
| Dexie 4.4.7 | Apache-2.0 | TrendTracker, PennyPlanner, vault-backed apps | qualify on adopt | adopt |
| PapaParse 5.7.1 | MIT | TrendTracker, PennyPlanner, IntelInsight MVP | qualify on adopt | adopt |
| uPlot 1.6.32 | MIT | TrendTracker (ChartChomp) | qualify on adopt | adopt |
| idb 8.0.3 | ISC | shell vault only | **not in v4.5.1** | adopt; follow-up catalogue PR |
| In-tree FSRS-5 | MIT (hub) | ProjectPopQuiz, KD readers, PlaylistProf 1.0 | n/a (engine) | adopt to `sources/engine` |
| hls.js light 1.7.x | Apache-2.0 | HumHaven (decline full), PlaylistProf MVP | qualify on adopt | adopt lazy in PlaylistProf only |
| MiniSearch | MIT | IntelInsight | **not in v4.5.1** | adopt; follow-up catalogue PR |
| exifr, fflate, tldts, ipaddr.js, jsdiff | MIT/BSD | IntelInsight MVP | **not in v4.5.1** | adopt bundle; follow-up catalogue PR |
| Plain WebRTC + qrcodejs | MIT / web | Classroom lobby, SlySolve LAN play | qrcode **not in v4.5.1** | adopt; **decline peerjs** (P-07 cloud signal) |
| pdf-lib / PDF.js | MIT / Apache-2.0 | TrimTuck batch B | qualify on pin | adopt when batch B ships |

## Hub synergy matrix (local-only)

| Producer | Consumer | Data shape | Flow | Privacy control |
| --- | --- | --- | --- | --- |
| Hub vault export | every app | `omnevum-vault` JSON | user import on new device | user passphrase optional later |
| PennyPlanner | TrendTracker | CSV categories series | user exports CSV, opens in charts | no automatic read without import |
| NoodleNudge mood series | SproutScheduler | none today | **do not** auto-link; different jobs | reject silent coupling |
| ProjectPopQuiz FSRS deck | KD readers | shared engine cards | engine namespace `study-engine` | migration tested per app |
| PlaylistProf notes | ProjectPopQuiz | none | optional future: export notes CSV only | reject auto-sync v1 |
| TrimTuck image output | IntelInsight evidence | file blob + hash | user "send to case" via export file | explicit file pick, no shared mutable store |
| RepoRadar bookmarks | IntelInsight sources | URL list export | reference-only import | no background fetch |

Onboarding synergy: Phase 6 hub shows **one** vault backup prompt, **one** Update-ready pattern, **one** factory-reset doc linked from Settings; per-app first-run stays one screen (P-17).

## RepoRadar follow-up candidates (after PR #10 merges)

Open **only** if still absent after v4.5.1 lands on `main`:

| Repository | Why qualify | Pre-check 2026-12-02 |
| --- | --- | --- |
| github.com/jakearchibald/idb | shell vault wrapper | 0 hits in v4.5.1 branch file |
| github.com/lucaong/minisearch | IntelInsight search | 0 hits |
| github.com/MikeKovarik/exifr | IntelInsight EXIF | 0 hits |
| github.com/101arrowz/fflate | IntelInsight ZIP | 0 hits |
| github.com/remusao/tldts | IntelInsight domain parse | 0 hits |
| github.com/whitequark/ipaddr.js | IntelInsight IP | 0 hits |
| github.com/davidshimjs/qrcodejs | QR SDP offers | 0 hits |
| github.com/mozilla/pdf.js | TrimTuck PDF batch | qualify at pin |
| github.com/erkamyaman/unslop-anything | already 2 hits in v4.5.1 | verify ledger row complete |

Libraries already vendored in pages (Chart.js, Dexie, uPlot, etc.) get ledger **adopt** rows when pinned, not duplicate bookmarks.

## Batch files

| File | Apps |
| --- | --- |
| [batch-health-habits.md](batch-health-habits.md) | NoodleNudge, HumHaven, TickleTodo, FlexxFiles, StepSleuth, RecipeRolodex / SpoonSpool hold |
| [batch-home-gear.md](batch-home-gear.md) | PennyPlanner, GearGuardian, SproutScheduler, MeepleMentor, guides/games archived, TrimTuck |
| [batch-ai-tools.md](batch-ai-tools.md) | TrendTracker, PromptPlayground, RepoRadar, IntelInsight |
| [batch-learning.md](batch-learning.md) | 15 KD courses, ProjectPopQuiz, StreamScholar / PlaylistProf, RiffReady, WalkthroughWizard / LevelLore hold |
| [platform-and-planned.md](platform-and-planned.md) | Hub shell, SW, vault, factory reset, method pages |
| [expansion-survey.md](expansion-survey.md) | SlySolve, fold-ins L-055..L-071, AuctionAcademy lobby, TrimTuck B to E |
| [peer-benchmarks.md](peer-benchmarks.md) | FOSS and commercial peer lists for spec citations |
| [ux-emulate-index.md](ux-emulate-index.md) | one UX north star line per hub surface |

## Architecture alignment

Serverless sync (QR or pasted SDP), passphrase vault export, web components on new work, in-app search allowed, hub search forbidden (P-03).

## Data licences and FRAMEWORK handoff

Open Food Facts, offline dictionaries, offline maps, Plain Notes policy, and L-093 exercise art: **`data-licences-and-quality.md`**. Peak-quality **FRAMEWORK draft** is in the marked block at the bottom of that file (do not land in FRAMEWORK from this PR).

## Open PR coordination (do not duplicate)

| PR | Touch | This survey |
| --- | --- | --- |
| #10 | RepoRadar v4.5.1 | baseline only; no edits |
| #50 | Approved name map | FOSS bars for rename targets; merge `main` after land |
| #21 | Audit gates | docs untouched |
| #30 | Phase 1 hub vault preview | Phase 1 AC align |
| #32 | Tabler icons | design synergy noted; no icon work here |
| #33 | Governance | no overlap |
| #49 | Reset module and PWA update | platform synergy and AC |