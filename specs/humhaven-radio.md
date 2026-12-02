# HumHaven Radio (`humhaven-radio`)

## Job

Play ambient mixes, generated focus music and internet radio with timers, all offline where the product allows, with backups on this device only.

## Non-goals

Accounts, sync, ads, HLS transcode bundles, or bundled third-party station logos. Casting and AirPlay stay Phase 2 (see `docs/rebuild/FOSS-SHOPPING.md`).

## Group and budget

Health and Habits. Single HTML page; soft mobile budget per rebuild PLAN.

## Design rationale

**Peers:** `docs/rebuild/foss/peer-benchmarks.md` (`humhaven-radio`). Survey: PR #39 `batch-health-habits`. **Frame:** PR #49. **Demo:** PR #46 `demo-mode.js`.

## Acceptance criteria

- **AC-1:** `humhaven:` keys, IndexedDB `humhaven`, schema-2 backup unchanged.
- **AC-2:** Themed `id="factory-reset"`, `data-omnevum-about`, frame chrome.
- **AC-3:** `registerBeginHooks("humhaven-radio", …)` stub present.
- **AC-4:** WCAG AA player, tabs, Library backup, looks.

## Storage and offline

Prefix `humhaven:`; IDB `humhaven`; export/import JSON schema 2.

## Accessibility

Skip link, labelled controls, 44 px targets, reduced motion.

## Demo dataset and feature tour

Deferred; hooks registered for `demo-mode.js`.

## Export and import

Library backup JSON; frame reset export via `reset.js`.
