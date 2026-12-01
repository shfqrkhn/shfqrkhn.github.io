# Concept mockups

Approved visual targets for the rebuild shell and hub (2026-12-01). These files are reference only: they are not deployed and do not count toward hub size budgets.

## Files

| File | Subject |
| --- | --- |
| 01-home-mobile.jpg | Today-first home, light paper theme, app grid |
| 02-desktop.jpg | Three-column layout: nav, Today cards, Vault panel |
| 05-home-dark.jpg | Today-first home, charcoal theme |
| 06-vault.jpg | Vault screen: backup, restore, QR sync |
| 03-blueprintbuddy.jpg | Course reader: lazy AuctionAcademy card |
| 04-humhaven-cast.jpg | HumHaven now playing with cast affordance |
| 07-auction-lobby.jpg | Local multiplayer QR lobby |
| 08-noodlenudge.jpg | NoodleNudge voice note on device |

Labels and dates inside the images are placeholders. Production UI uses names and routes from `builder/registry.json`.

## Style contract

Warm paper (`#faf8f4`) or deep charcoal backgrounds, ink foreground, one muted teal accent, amber only for small secondary cues (room codes, cast). Serif display headings, sans body. Tabler outline icons only. Generous spacing. No gradients, glass effects, purple fills, emoji, or stock illustration.

## Regression tests

`site/scripts/test_visual_concepts.py` captures hub and vault UI at phone and desktop widths. CI stores screenshots under `site/scripts/visual-baselines/` for pixel diff against these targets when baselines exist; first run seeds baselines locally only.