# ADR 001: Versioned visual system

Status: accepted, 2026-12-01.

## Context

The rebuild hub moves to a Today-first shell with Vault backup and tabbed navigation. Eight concept mockups define the first visual generation. The owner expects the look to improve over time without rewriting every app.

## Decision

1. **Tokens first.** Shell chrome reads from `site/scripts/rebuild/tokens.css` and shared `ui.css` variables. Colour, type, radius, and spacing are named semantic tokens (`--omn-paper`, `--omn-ink`, `--omn-surface`, `--omn-muted`, `--omn-border`, `--omn-teal`), not hard-coded hex in components. `personalize.js` supports `auto`, `paper`, `charcoal`, `black`, and `ink` looks, migrating legacy look names (`light`, `dark`, `oled`). `themes.css` binds app surfaces and icons to those tokens under `data-omn-theme="precision-slab"`.
2. **Components second.** Reusable shell patterns live in `site/scripts/rebuild/components.css` with class names documented in `docs/rebuild/COMPONENTS.md`. Apps adopt tokens through a parallel track (anti-slop PR); the shell team owns hub, vault, and tab chrome only.
3. **Versioned design.** `tokens.css` carries `data-omn-design="1"` in the shell root. Increment the major token version when breaking visual changes ship. Document each bump here in one line.
4. **Replaceable layout.** Desktop sidebar and mobile bottom tabs are separate grid regions in CSS, not separate apps. A future layout can swap grid rules without changing vault or migration code.
5. **Tab shell (v1).** Mobile `.omn-tabs` show one `.omn-panel` at a time; desktop `.omn-desk` (from 1000px) is nav + main. Tabs are Today, Apps, and Settings. Learning consolidates the 16 courses behind `CourseLibrary` (`./courses/`, 5 bookshelves) while preserving all 40 entries in `#catalogData`, `sw.js`, and `/courses/<slug>/` routes. Vault backup/restore and Hub & App Data live inside Settings (no separate Vault tab, no footer Data alias, no Suggested-next card beside Yours). `window.omnevumShowPanel` owns visibility; panel choice is not persisted in `hub.prefs.v1`.
6. **Automated visual checks.** Playwright browser and axe accessibility gates verify live output across desktop and mobile viewports and each hub panel without shipping static mockup assets.

## Consequences

- Token changes require contrast checks (`check_contrast.py`) and visual test review.
- Per-app re-skinning stays optional until each app batch migrates.
- Design version 2 may drop serif on small headlines or change teal hue; apps that inlined old values must move to tokens.

## Rollback

Revert hub HTML or CSS that reads new tokens. Shell scripts stay backward compatible with `hub.prefs.v1` and vault format `omnevum-vault`.