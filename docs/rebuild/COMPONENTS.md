# Shell component layer

Maps concept mockups to CSS classes in `site/scripts/rebuild/components.css`. All build on tokens in `tokens.css` and `ui.css`. Icons: Tabler outline only (via hub `tsvg()`).

## Layout

| Component | Class | Use |
| --- | --- | --- |
| Shell wrap | `.omn-shell` | Max width and safe padding |
| Desktop grid | `.omn-desk` | Sidebar, main, vault panel (from 1000px) |
| Mobile tabs | `.omn-tabs` | Fixed bottom bar: Today, Apps, Vault, Settings |
| Tab panel | `.omn-panel` | One visible region per tab |
| Desktop nav | `.omn-nav` | Sidebar tab buttons (hidden below 1000px) |
| Panel API | `window.omnevumShowPanel` | `today` \| `apps` \| `vault` \| `settings` |

Panel ids: `panel-today`, `panel-apps`, `panel-vault`, `panel-settings`. Tab buttons use `data-omn-panel-target` and `aria-controls` on the matching panel id.

## Today

| Component | Class | Use |
| --- | --- | --- |
| Today stack | `.omn-today` | Section below hub header |
| Suggest card | `.omn-suggest` | One local next step from recents or course progress |
| Progress | `.omn-bar` | Thin teal fill, no gradient |
| Status pill | `#off.omn-pill` | Canonical offline control (state via `data-s` on `.off` rules in `ui.css`) |

## Vault

| Component | Class | Use |
| --- | --- | --- |
| Vault card | `.omn-vault` | Storage summary list |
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