---
type: profile
status: template
version: 0.1.0
framework: "Omni 10.0.0"
description: "Blank Omni profile. Copy this folder, rename it, fill the blanks"
---

# <Project name> profile

Copy `profiles/_template/` to `profiles/<project>/`. Replace every `<...>`. Delete rows you do not need; never delete a core rule. A profile adds or tightens; it never loosens `core/`.

## What this project is

<Two sentences: what it is, who it serves, where it lives (repository address).>

## Parameters for core CHANGE-FLOW

Defaults apply to any row left blank. Write the stricter value if you have one.

| Parameter | Your value | Default |
|---|---|---|
| Base branch | `<main>` | `main` |
| Single merger (CF-05) | `<person, routine or "owner">` | the owner |
| Work-in-progress cap N (CF-09) | `<number>` | 10 |
| Hotfix limit H (CF-09) | `<number>` | 1 |
| Extension limits (CF-08) | `<files, lines>` | 40 files, 3,000 lines |
| Trusted authors (CF-04) | `<accounts>` | the owner only |
| Protected paths (CF-04, CF-23) | `<globs: workflows, gate scripts, agent rules>` | workflows and this profile |
| Required checks (CF-04) | `<check names>` | the project's test run |
| Commit identity (CF-02) | `<no-reply address>` | the host's no-reply address |
| Receipt (CF-13) | `<warn or block>` | warn |
| State file (CF-26) | `<path, e.g. STATUS.md and BACKLOG.md>` | `STATUS.md` |
| Parking lot (CF-17) | `<path>` | `PARKING.md` |
| Streams (CF-06) | `<names, or "single agent">` | single agent |

## Project rules

Use a short unique ID prefix of your own (for example `X-`). One rule per row; each names its gate or "manual". Never restate a core rule; point to its ID.

| ID | Rule | Enforced by |
|---|---|---|
| `<X-01>` | `<A rule only this project has>` | `<script or "manual">` |

## Budgets (optional)

| Budget | Soft (justify an overage) | Hard (fail) |
|---|---|---|
| `<what is measured>` | `<number>` | `<number>` |

## Privacy parameters

| Item | Value |
|---|---|
| Names that must never appear publicly | Kept outside the repository, loaded by the privacy gate at run time. Never list them here |
| Allowed public names | `<organisations, products, places>` |

## Lessons

One line each, newest last. When the same lesson appears twice, promote it to a rule.

| # | Lesson | Gate |
|---|---|---|
| 1 | `<what went wrong once and the rule that now prevents it>` | `<script or "manual">` |

## Companions this project uses

`<Shop, Lifecycle, Web-Apps, Knowledge, Local-AI, Prompt-Kits, Catalogue: keep the ones that apply>`
