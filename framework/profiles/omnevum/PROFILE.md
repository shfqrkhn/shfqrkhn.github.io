---
type: profile
status: active
version: 10.0.0
framework: "Omni 10.0.0"
description: "Omnevum profile for Omni: hub groups, budgets, naming, look, demo mode, factory reset, update toast, routines, and the parameters Omnevum sets for core CHANGE-FLOW"
---

# Omnevum profile

Omnevum is a local-first, offline-capable hub of small single-file static apps (MIT), published on GitHub Pages from https://github.com/shfqrkhn/shfqrkhn.github.io. This profile is everything that is true of Omnevum and not of every project. The framework core is `core/`; read it first. This profile only adds or tightens.

## Load order

1. `core/README.md`, then the core files it names.
2. This file.
3. `RULES.md` (the Omnevum rule table: P, N, S, T, B, D, O, X, W rules and the cycle lessons in section 6.2), `PRIVACY.md` (V rules), `ANTI-SLOP-DESIGN.md`, `HOWTO.md`, `runbooks/`, `LESSONS.md`.
4. A companion when its row in `core/README.md` matches the task.

## Parameters for core CHANGE-FLOW

| Parameter | Value |
|---|---|
| Base branch | `main` |
| Merge method | Squash. Subject `<title> (#N)`, empty body, no trailers. Auto-merge is never used (CF-02) |
| Single merger (CF-05) | The routine `omnevum-auto-merge-green-prs`. Nobody else merges |
| Work-in-progress cap N (CF-09) | 20 open non-bot pull requests (drafts count, parked do not), checked when a pull request is opened or reopened |
| Hotfix (CF-09) | A `Hotfix:` line in the description; at most 2 open |
| Extension limits (CF-08) | Same concern, under 40 files and 3,000 lines |
| Trusted authors (CF-04) | The owner account and `dependabot[bot]`; head branch in this repository (M-04) |
| Protected paths (CF-04, CF-23) | `.github/CODEOWNERS` (M-05) |
| Required checks | `secrets`, `build`; pull requests add `protected-path` and the Playwright shards |
| Issues | Off. No workflow or agent uses GitHub Issues (O-08) |
| Commit identity (CF-02) | The GitHub no-reply address (M-11) |
| Stream ownership (CF-06) | Each agent edits only its own stream's pull requests; the coordinator relays |
| Receipt (CF-13) | The pull-request template; a missing receipt warns, it does not yet block |
| State file (CF-26) | `docs/STATUS.md`, `docs/BACKLOG.md` |
| Parking (CF-11) | Close with one comment naming what unblocks it; reopen below the cap once dependencies merged |
| Branch deletion (CF-12) | Merged branches only, never a base of an open pull request |

## Product rules (standing owner decisions)

- No owner branding anywhere (P-01). Exactly 4 hub groups: Health and Habits, Home and Gear, AI and Tools, Learning (P-02). No search or filters in the hub (P-03). No sprawl: fold features into an existing app (P-04).
- Names: catchy, alliterative, CamelCase; agents choose, clash-checked (N-01 to N-05). The chosen name is recorded in the pull request that introduces it (N-03).
- Icons: Tabler only, outline (P-18). Anti-slop covers words and visuals (P-21, `ANTI-SLOP-DESIGN.md`).
- Every stylesheet carries `[hidden]{display:none!important}`.
- Every app has an isolated demo mode with a guided tour. Leaving the demo wipes its data.
- Each app has its own topic theme inside a minimal shared frame.
- Factory reset exists per app and for the whole hub (P-23).
- Update toast: an update is signalled and applied on the next cold launch (D-05).
- No login, account or API key is ever required. An optional key is allowed only if the app works fully without it. A page uses the network only when the user starts it (P-10); PlaylistProf does so behind a terms warning.
- Pins use the latest stable release unless an incompatibility is cited.
- axe-core runs in CI.
- One clean-room rebuild pull request per app (lesson 9).

## Budgets

| Budget | Soft (justify an overage, never trim to fit) | Hard (build fails) |
|---|---|---|
| Hub page | 300 KB | |
| App page | 3 MB | |
| Any single file | 25 MB | warn at 50 MB, fail at 100 MB |
| Whole site | | warn at 900 MB, fail at 1 GB |
| `AGENTS.md` router | | 4,600 bytes |

A pull request over a soft budget states the measured size and the reason (P-11).

## Where the Omnevum rules went

`RULES.md` keeps every Omnevum rule ID where it was, so existing links and gates keep working. Rules that restate a core rule are marked in the table at its top (`Core home`). The core wording is the canonical text; the Omnevum row adds only its concrete names, paths and gates.

## Wiring

`AGENTS.md` at the repository root is a router of a few lines: load `framework/core/README.md`, then `framework/profiles/omnevum/PROFILE.md`, then the lesson table in `LESSONS.md`. It stays under the byte limit above.
