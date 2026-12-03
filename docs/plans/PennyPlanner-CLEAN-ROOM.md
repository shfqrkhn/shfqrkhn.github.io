# PennyPlanner Budget clean-room rebuild

Status: **KPI baseline on main**; implementation branch only until WIP cap allows a PR. Stream: apps.

## Job (north star)

Help someone see cash flow and budgets on their own device without an account or upload. Core tasks: add a transaction, assign a category, see month balance, export backup.

## KPIs and objectives

| Dimension | Objective | How we measure |
| --- | --- | --- |
| Core task speed | Add one expense in under 15 seconds on 390 px | Timed Playwright or manual script: open app, tap add, amount, category, save |
| Clarity | Grandma test: first screen says what to tap next | Checklist: one primary action, no essay above tool, plain words |
| Offline robustness | Full use with `connect-src 'none'`; export JSON restores data | Self-test plus import/export round-trip |
| Accessibility | WCAG 2.2 AA on core flow | axe serious+ = 0 on accounts and add-transaction views |
| Size | Stay within big-page budget; shrink if rebundle allows | Shipped `APPS-FINA-PennyPlanner-v*.html` bytes |
| Distinctiveness | Money app feel (tabular numbers, hairline ledger), not generic dashboard | Design review vs slop tells |

## Frame floor checklist

- [ ] Home link obvious
- [ ] Factory reset (vault wipe scoped to app keys)
- [ ] Isolated demo plus short tour
- [ ] `[hidden]{display:none!important}` in app-authored CSS
- [ ] `--r:0` square chrome (no pills except chart dots if any)
- [ ] axe clean on published page
- [ ] No PII, no external requests on core path

## Baseline (main, measured 2026-12-03)

| KPI | Before (main) |
| --- | --- |
| Shipped HTML | 2061 KB (`APPS-FINA-PennyPlanner-v1.4.28.html`) |
| App `border-radius` declarations | 49 |
| Page `<h1>` count (published) | 0 (gate warn) |
| Demo / frame | NestEgg bundle; verify demo tour and reset in rebuild pass |
| React stack | 18.x in nested bundle (FOSS audit) |

**After column:** fill on branch before opening PR.

## Design direction (draft)

Tool-first ledger: month picker and balance readout first, single primary **Add transaction**, categories as square segments not pills, mono for amounts, no hero card wrapping the whole app.

## Out of scope

StashSensei paper-trading fold (frame L-056). SpoonSpool content. Registry rename in the same PR as UI (P-06).