# Repository status (agent resumption)

Public snapshot only. No private names, handover text, or chat context (O-09, V-01). Refresh when substantive app, builder, or workflow land, or when durable gaps change.

**Updated:** 2026-12-24 (Library). **Default branch:** `main`. **Ship path:** squash PR with neutral title and empty or neutral body (V-08, M-11).

**Open PRs:** use `gh pr list` (O-09). This file does not mirror the queue.

**Security alerts:** use GitHub Security for live CodeQL, Dependabot, and secret-scanning counts. This file does not mirror alert queues.

## Hub status

The hub uses the ADR-001 tab/desk shell with a header Look toggle (`paper` or `charcoal`, seeded from system `prefers-color-scheme`), sole visual theme Precision slab, and Vault plus Hub & App Data under Settings; Today is expanded-only, with Yours below the daily Today card. Opening the hub as a local `file://` page keeps the inlined Today snapshot and shows a status line instead of fetching sibling `today.json`; day prev/next need HTTPS or the installed PWA. Apps includes `#appFilter` for local name filtering. `check_site.py` enforces a 300000-byte hub shell budget excluding `today.json` and a 170000-byte `today.json` cap; PWA `theme_color` is Paper Day (`#f7f4ee`). Rollback runbook: `docs/STAGE0-ROLLBACK.md`.

Consolidation in progress: content moves into fewer apps first; an old page is removed only on the owner's word (`builder/test_portfolio_count.py`, `builder/moved.json`).

Apps: 42 pages in 7 groups (32 live hub tiles plus the courses, which share the Library tile; 10 in Archive: 7 since 2026-12-18, 3 since 2026-12-21). CastCrumbs Atlas 0.1.0 (references; hash-route deep links; photos from the TMDB image CDN when online, initials tiles offline) joined 2026-12-20. DrizzleDiva 0.1.0 (weather; live services only, ten named hosts; 360 x 640 live checks passed 2026-12-24) joined 2026-12-23. Every app page wears Precision Slab (builder sets `data-omn-theme`; archived pages load `themes.css`) with one captioned header-button shape. All 15 KD 1.6.0 courses share `sources/engine/ENGN-KD-App-1.6.0.css` via `/* @@KD-STYLE App-1.6.0@@ */` with build-time `style-src` hashing; kit markers cover Core/Workbench/KD/Guide/Quiz/Notes/Chat plus RiffReady/Flexx/Radio/Sifter via `/* @@KIT-CSS:<Name>@@ */` (`builder/vendor_inline.py`), and font-free sources pin `font-src 'none'`. MellowMuffle Radio is at 0.3.1, radio only (`sources/mellowmuffle/`). TickleTodo delete collapse and checkmark draw, plus StepSleuth step odometer and day-row collapse, respect `prefers-reduced-motion` and the `ink` look. Bundled TickleTodo templates include refreshed One Bag Travel and Road Trip lists (content v2). Nineteen apps load look via `@@LOOK-BOOTSTRAP@@` (`ENGN-Look-Bootstrap.js`, including `omnLook.last`, `#look-reset`, and chrome modes for Bootstrap/AuctionAcademy). Cue tones in TickleTodo, SpoonSpool, DiceDigest, and MellowMuffle respect `ink` and reduced motion. FlexxFiles imports Strong, Hevy, FitNotes and StrongLifts English CSVs. StashSensei `.ff-total` rolls digits outside the React bundle. Fragment routes cover all 42 pages (`converge/tests/check_bookmarks.py`), and `check_hidden_display.py` enforces `HIDDEN_STRICT` (`0 missing-global`).

The 2026-12-19 catalogue refresh updates YapYard provider list 10 and SourceSifter embedded catalogue 4.6.1. RepoRadar has 676 rows; four newly reviewed leads were recorded (three reference, one reject; none adopted). The app-goal matrix covers all 42 registry entries (37 inferred awaiting confirmation; 5 newer entries owner-approved).

## Standing pointers

| Doc | Role |
| --- | --- |
| [PRIVACY.md](PRIVACY.md) | V-01 to V-08 |
| [BACKLOG.md](BACKLOG.md) | Defects and app follow-ups |

Operating constraints: no GitHub Issues; required checks `secrets` and `build`; no force-push on `main`. Optional owner enhancements are not gaps.

## Known gaps (durable)

- Dependabot policy: pip patch classified after cooldown; merge routine squashes when green, no GitHub auto-merge; minors and Actions bumps need agent review.

The deploy cache key covers `converge/` so ledger and privacy input changes rerun the build gates. The hub accessibility check uses Playwright Chromium and integrity-pinned axe-core.
