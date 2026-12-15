# Shell component layer

Maps concept mockups to CSS classes in `site/scripts/rebuild/components.css`. All build on tokens in `tokens.css` and `ui.css`. Icons: Tabler outline only (via hub `tsvg()`), with UI action keys (`more`, `about`, `help`, `export`, `import`, `print`, `settings`) mapped in `builder/icons/tabler/map.json`.

## Layout

| Component | Class | Use |
| --- | --- | --- |
| Shell wrap | `.omn-shell` | Max width and safe padding |
| Desktop grid | `.omn-desk` | Sidebar + main (from 1000px) |
| Mobile tabs | `.omn-tabs` | Fixed bottom bar: Today, Apps, Settings |
| Tab panel | `.omn-panel` | One visible region per tab |
| Desktop nav | `.omn-nav` | Sidebar tab buttons (hidden below 1000px) |
| Panel API | `window.omnevumShowPanel` | `today` \| `apps` \| `settings` |

Panel ids: `panel-today`, `panel-apps`, `panel-settings`. Settings blocks (`.omn-settings-block`): Appearance (`#omnAppearance`: Look → reset), Vault (`#omnVault`), Hub & App Data (`#omnHubDataBlock`). Sole theme is Precision slab (`personalize.js` + `themes.css` via `data-omn-theme="precision-slab"`). Today is always expanded (all four pieces; no `#va` / `#pp` / rotation). Pins are rectangular. Tab buttons use `data-omn-panel-target` and `aria-controls` on the matching panel id.

## Today

| Component | Class | Use |
| --- | --- | --- |
| Today stack | `.omn-today` | Section below hub header |
| Progress | `.omn-bar` | Thin teal fill, no gradient |
| Status pill | `#off.omn-pill` | Canonical offline control (state via `data-s` on `.off` rules in `ui.css`) |

## Vault (Settings)

| Component | Class | Use |
| --- | --- | --- |
| Vault card | `.omn-vault` | Storage summary list inside Settings |
| Primary action | `.omn-btn` | Teal fill: backup |
| Secondary | `.omn-btn.omn-ghost` | Outlined: restore |
| QR row | `.omn-qr` | Sync with another device (phase 5) |

## Course embed

| Component | Class | Use |
| --- | --- | --- |
| Start here | `.omn-start` | Lazy game or large extra |
| Meta line | `.omn-meta` | Size and offline note |
| Course Library | `.lib-shelf`, `.lib-xref` | Five shelves on `./courses/` consolidating 16 courses under `CourseLibrary` |

## Rules

- One accent per card (`--acc` semantic token). No purple, glass blur, or emoji.
- Headings use `--font-display`. Body uses system sans.
- Monochrome `ink` look forces pure B/W contrast with zero shadow and zero motion.
- Touch targets 44x44 CSS px minimum across hub and app header actions. Focus ring from `ui.css`.