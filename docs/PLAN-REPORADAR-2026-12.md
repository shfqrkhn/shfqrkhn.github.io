# RepoRadar owner leads, December 2026

Plan only. No NoodleNudge or multiplayer feature work in this pass. RepoRadar ships as v4.4.8 with three new catalogue records and ledger rows. `docs/ANTI-SLOP-DESIGN.md` is owned elsewhere; this file points to it and does not repeat its rubric text.

## Scope and constraints

| Constraint | How it binds these items |
|:--|:--|
| Static GitHub Pages, no paid backend | AST-RIX patterns must use browser-only sync; no Socket.IO server on Pages |
| CSP, no external requests in apps | Any borrowed UI rule is prose or build-time lint, not a live npm call from a page |
| Offline-first, no accounts | DailyVox ideas must use local storage and optional file export, not cloud speech |
| Hub 300 KB, app 3 MB, file 25 MB (guidelines; gates warn from 50 MB, fail at 100 MB per file) | Voice models and multiplayer stacks stay out of single-file apps |
| Four launcher groups, no hub search or filters | New features attach inside existing apps, not new hub chrome |
| No personal or owner branding | Adopt patterns and words, not README voice or sponsor blocks |

## 1. erkamyaman/unslop-anything (MIT)

**Top recommendation:** Port the deterministic detector rule IDs (nested cards, gradient chrome, fake stats, hover-only controls, focus gaps) into `builder/` gates and agent checklists; treat the npm CLI as dev-only, not shipped code.

**Relation to existing anti-slop:** `site/scripts/check_docs.py` already flags hype and stock AI words in documents. `docs/ANTI-SLOP-DESIGN.md` (in progress) should own visual tells and layout floors. unslop-anything complements that split: detector rules for markup/CSS, STE80 and check_docs for prose. Record overlap in change requests, not duplicate long rule lists in two docs.

| Technique to adopt | Target apps | Change | Effort | Risk | Acceptance |
|:--|:--|:--|:--|:--|:--|
| Rule catalogue as a build-time allow list | All live apps | Add `converge/unslop-rules.json` mapping rule IDs to grep-able patterns; fail page-quality on critical IDs | M | False positives on intentional gradients | Build lists failing files; zero new external requests |
| "Delete first" component pass in app edit workflow | Hub, tools, life apps with heavy chrome | Omni/CR template: one screen per pass, cite file and line | S | Agents over-edit | Before/after screenshots in PR; owner approves chart waivers |
| Accessibility critical set (focus, zoom, named controls) | All apps | Extend `test_browser.py` spot checks for focus-visible and 200% zoom without clip | M | Test flake | Playwright green; manual zoom check on one app per group |
| Per-app brand chart file | Apps with strong accent colours | `.unslop/chart.md` equivalent as local doc section in FRAMEWORK app notes, not committed PII | S | None | Chart referenced in convergence CR, not copied from upstream README |

**Sibling sweep:** Any app with stat tiles, card stacks, or gradient heroes (TrendTracker, PromptPlayground, PennyPlanner, games with scoreboards) gets the same lint line in its next touch PR.

## 2. intrepidkarthi/dailyvox and NoodleNudge (MIT)

**Top recommendation:** Add optional typed-or-pasted "voice note" stubs with on-device Web Speech API where the browser allows it, plus mood suggestion as a labeled chip the user can dismiss (pattern only, not Twin AI).

NoodleNudge today: private offline journal, questionnaires, daily content, IndexedDB, no network ([`sources/apps/APPS-LIFE-NoodleNudge-v1.7.10.html`](../sources/apps/APPS-LIFE-NoodleNudge-v1.7.10.html)).

| Idea (value / effort) | Target | Change | Effort | Risk | Acceptance |
|:--|:--|:--|:--|:--|:--|
| 1. Mood suggestion chip after journal save (H/M) | NoodleNudge | Suggested mood from keyword heuristics, never overwrites user mood | M | Wrong labels | User can clear; no network; selftest journal flow |
| 2. "Cannot talk" typed entry shortcut on dashboard (H/M) | NoodleNudge | One tap to text area, counts toward streak locally | S | Scope creep | Saves in IndexedDB; works offline |
| 3. Bring-back line from prior entry same weekday (M/L) | NoodleNudge | Quote one past line from local history | M | PII in quotes | Quote only user's own data; no export change |
| 4. Web Speech dictation on supported browsers (M/H) | NoodleNudge | `speechRecognition` when present; hidden when unsupported | L | Browser variance, CSP for inline | Feature off on GitHub Pages if CSP blocks; document gate |
| 5. Constellation or visual streak map (L/H) | NoodleNudge | Defer; size and a11y cost | H | Budget | Not in this plan cycle |

**Sibling sweep:** TickleTodo and PennyPlanner could reuse mood chip and "quiet suggestion" pattern for local-only nudges without cloud NLP.

## 3. ATG1285/AST-RIX (MIT)

**How upstream works:** Creator desktop or `npm run dev` runs Express plus Socket.IO on a LAN IP; players open `/join.html?code=`. Optional reach uses Cloudflare quick tunnel, named tunnel, or Tailscale Funnel on the host PC. That is a **hosted Node process**, not a static page peer mesh.

**Omnevum-compatible pattern (plan):** Same-room quiz without a billable server means one device acts as authority OR a broadcast channel/WebRTC mesh with a pasted room code. Candidate stack: `BroadcastChannel` for same-origin tabs, WebRTC data channel with QR or manual SDP paste for cross-device LAN, host exports quiz JSON from a static "teacher" page.

| Use | Target apps | Change | Effort | Risk | Acceptance |
|:--|:--|:--|:--|:--|
| Classroom auction debrief quiz | BlueprintBuddy (AuctionAcademy game) | Host reads code aloud; players join via link fragment, no account | L | Sync without server is hard | 4 devices on LAN answer; scores agree |
| Trivia warm-up in party games | MeepleMentor, ProjectPopQuiz, WorldCupWizard | Shared question index via pasted JSON and timer | M | Cheating, clock skew | Offline file import; no external host |
| Live scoreboard only | Games with score tables | One "display" tab broadcasts scores via BroadcastChannel | S | Low | Two tabs same browser show same score |

**Explicit non-goals:** No Tailscale/Cloudflare dependency in shipped Omnevum pages; no Socket.IO client pulled into single-file apps without size and CSP review.

**Sibling sweep:** Any multiplayer-adjacent game should document "LAN only, no relay" in app help text before implementation.

## Verification for this PR

- `python builder/build.py`
- `python builder/selftest.py` (including Playwright when available)
- RepoRadar Verify control in built page (digest pass)
- Ledger 618 entries; catalogue 592 repositories, 611 distinct bookmark URLs

## Change log

- 2026-12-01: Initial plan from RepoRadar v4.4.8 owner leads.