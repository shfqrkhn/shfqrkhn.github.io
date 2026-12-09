# Native-target RepoRadar intake

Date: 2026-12-09. Status: ledger and scouting changes staged for review; catalogue release pending. Scope: public repository evidence only. This change request is not a second ledger. Canonical dispositions remain in converge/reporadar-ledger.json.

## Acceptance

- CR-ND-01: shared metadata policy rejects private/unknown visibility, archives, duplicate IDs, stale or malformed metadata; per-query minimum stars and reference-only role. Reference-only is never approval to copy code.
- CR-ND-02: apply policy to GitHub search, community and sample search entry points, including any feed entry point introduced by the current intake stream. Preserve call budgets and offline fixtures. Run entry-point regression tests and wire discovery into builder selftest.
- CR-ND-03: reconcile canonical ledger IDs case-insensitively with current main and PR #88 before adding or revising rows. Derive header counts from final rows; preserve every existing adopt/adapt decision absent fresh evidence and authority.
- CR-ND-04: add low-star embedded searches for ESP32 e-paper, ESP32-C3, e-reader firmware and embedded filesystem recovery. Firmware comparison queries are reference-only; permissive runtime leads still require O-11.
- CR-ND-05: reconcile all 37 priorities from docs/plans/embedded-device-PLAN.md into app-goals. Ensure HumHaven has a goal. Preserve titles and holds; archive PennyPlanner and SproutScheduler as specified in the native-device plan.
- CR-ND-06: after catalogue-owning changes land, update the SourceSifter catalogue through its native release and Verify integrity path, not an ad hoc HTML edit. Update the repository resumption pointers in STATUS and the runbook in the owning stream. Full build, privacy and browser verification before release.

## Intake review (public metadata and README excerpts, 2026-12-09)

These were reviewed and recorded in the canonical ledger on the integration branch. No code cloned, executed or adopted. Licence metadata is not a licence audit.

| Public repository | Proposed | Scope / limits |
| --- | --- | --- |
| RustingStudio/RustingStrata | reference | Host GGUF inference; licence unclear; not MCU. |
| Vinay-Umrethe/heretic | reject | Model modification outside scope; AGPL. |
| Foadsf/android-microscope | reject | Camera/GPU app; GPL. |
| gruvw/frettle | reference | Chord and scale diagrams; AGPL, no code reuse. |
| KristjanKruusPriv/TabPlayer | study | Static score pagination; MIT metadata, desktop stack. |
| microsoft/FreeHand | study | Context and cost measurement; MIT metadata; no sandbox or approvals. |
| mocasus/unprompted | study | Evidence-driven design checks; MIT metadata, no new runtime. |
| erkamyaman/rust-anything | study | Record/replay behavior parity; MIT metadata; no language migration. |
| unagisan69/Zerogotchi | reject | Wireless auditing outside scope. |
| eduardo-de-bastiani/slideshow-skill | reference | Offline packaging patterns only. |
| isaac-btw/AmericasLauncher | reject | Desktop game launcher; GPL. |
| krilantis/gamecraft-studio | reference | QA checkpoints; pre-alpha and server-dependent. |
| tshadofr/Leila | reject | Desktop game port launcher; GPL. |
| WhiteTowerAI/ohmygame | reject | Multimedia studio outside scope. |
| nwverse/persona | reference | Cross-device presentation patterns; no service integration. |
| doonoo/polyglot-game-master | study | Offline quiz patterns; verify content rights. |
| hazemdawahi/fewer | study | Fixed-oracle context efficiency; claims unverified. |
| relithlab/appkin | reference | Feature selection workflow; no hosted account flow. |
| kody-w/localFirstTools-main | reference | Registry organization; licence unclear, no UI stack adoption. |
| gary23w/f-ck_data_brokers | reject for runtime | Personal data and outbound messages; reconsider separate host reference only with scope evidence. |
| bengaochuan/hegel-laozi-skill | reference | Adversarial review; overlaps existing method. |
| dmtrKovalenko/fframes | reject | Video rendering outside scope. |
| crosspoint-reader/crosspoint-reader | study | Native architecture, licence/recovery unqualified. |
| open-x4-epaper/community-sdk | study | Modular X4 support; licence and hardware checks pending. |
| juicecultus/Launcher-X4 | study | Install/recovery comparison; OTA incomplete. |
| mikroverk/esp32sim | study | Revisit prior reference; ESP32-C3 draft/console-only. |

The oversized prior intake PR #88 was parked without deleting its branch. Reconcile any remaining evidence in its original branch before reopening; do not append duplicate rows or transfer unqualified adoption decisions. The catalogue integrity work remains separate; reconcile the RiffReady goal text when its existing rebuild PR lands. No changes to main until all checks pass.
