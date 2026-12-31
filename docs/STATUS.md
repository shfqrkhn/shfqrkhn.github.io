# Repository status (agent resumption)

Public snapshot only. No private names, handover text, or chat context (O-09, V-01). Refresh when substantive app, builder, or workflow land, or when durable gaps change.

**Updated:** 2026-12-31. **Default branch:** `main`. **Ship path:** squash PR with neutral title and empty or neutral body (V-08, M-11).

The hub keeps its globe and cached weather line in sync with the saved place. City highlights the app selected in quick find, with details and mode links available from either view. RootRoutine can use a matching saved weather place as its initial frost-calendar selection. IntelInsight requires both coordinate fields before saving a map point.

**Open PRs:** use `gh pr list` (O-09). This file does not mirror the queue.

**Security alerts:** use GitHub Security for live CodeQL, Dependabot, and secret-scanning counts. This file does not mirror alert queues.

## Hub status

The hub uses the ADR-001 tab/desk shell with a header Look toggle (`paper` or `charcoal`, seeded from system `prefers-color-scheme`), sole visual theme Precision slab, and Vault plus Hub & App Data under Settings; Today is expanded-only, with Yours below the daily Today card. Opening the hub as a local `file://` page keeps the inlined Today snapshot and shows a status line instead of fetching sibling `today.json`; day prev/next need HTTPS or the installed PWA. Apps includes `#appFilter` for local name filtering. `check_site.py` enforces a 300000-byte hub shell budget excluding `today.json` and a 170000-byte `today.json` cap; PWA `theme_color` is Paper Day (`#f7f4ee`). Rollback runbook: `docs/STAGE0-ROLLBACK.md`.

The 2026-12-29 consolidation folds apps into fewer pages. Retired addresses forward through `builder/moved.json`.

Apps: the registry has 26 entries, 25 live and PlanePeeper in Archive; the sprawl gate reports 4 hub groups. The DrizzleDiva app, with new Nearby, Country, World and Skies views, replaces the DrizzleDiva weather page. Taster Tray is removed. Style kit blocks come from `sources/kit/` at build time, so a test that serves a source page must expand it with `expand_source` (`builder/vendor_inline.py`).

## Standing pointers

| Doc | Role |
| --- | --- |
| [PRIVACY.md](PRIVACY.md) | V-01 to V-08 |
| [BACKLOG.md](BACKLOG.md) | Defects and app follow-ups |

Operating constraints: no GitHub Issues; required checks `secrets` and `build`; no force-push on `main`. Optional owner enhancements are not gaps.

## Known gaps (durable)

- Dependabot policy: pip patch classified after cooldown; merge routine squashes when green, no GitHub auto-merge; minors and Actions bumps need agent review.

The deploy cache key covers `converge/` so ledger and privacy input changes rerun the build gates. The hub accessibility check uses Playwright Chromium and integrity-pinned axe-core.
