# Shell component layer

Maps concept mockups to CSS classes in `site/scripts/rebuild/components.css`. All build on tokens in `tokens.css` and `ui.css`. Icons: Tabler outline only (via hub `tsvg()`).

## Layout

| Component | Class | Use |
| --- | --- | --- |
| Shell wrap | `.omn-shell` | Max width and safe padding |
| Desktop grid | `.omn-desk` | Sidebar + main (from 1000px) |
| Mobile tabs | `.omn-tabs` | Fixed bottom bar: Today, Apps, Settings |
| Tab panel | `.omn-panel` | One visible region per tab |
| Desktop nav | `.omn-nav` | Sidebar tab buttons (hidden below 1000px) |
| Panel API | `window.omnevumShowPanel` | `today` \| `apps` \| `settings` |

Panel ids: `panel-today`, `panel-apps`, `panel-settings`. Settings blocks (`.omn-settings-block`): Appearance (`#omnAppearance`: Look → Theme → accent → size → reset), Vault (`#omnVault`), Hub & App Data (`#omnHubDataBlock`). Theme catalog is singular in `personalize.js` (`OmnevumThemeCatalog`); skins in `themes.css` via `data-omn-theme` (default `precision-slab`: flat slab + instrument + quiet type + compact chrome). Tab buttons use `data-omn-panel-target` and `aria-controls` on the matching panel id.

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

## Rules

- One accent per card. No purple, glass blur, or emoji.
- Headings use `--font-display`. Body uses system sans.
- Touch targets 44px minimum. Focus ring from `ui.css`.