# Coordination state (public)

How multiple agents share one repository without private handovers. Rules and lessons live in [FRAMEWORK.md](FRAMEWORK.md) and [AGENTS.md](../AGENTS.md). Defects: [BACKLOG.md](BACKLOG.md). Phase gates and durable gaps: [STATUS.md](STATUS.md).

**Updated:** 2025-12-02 (Toronto). **Refresh:** the governance stream updates this file when coordination rules change (O-09). Do not duplicate live status rows from [STATUS.md](STATUS.md).

## Streams by role

Each stream owns its open pull requests and its held branches. Only that stream merges `origin/main` into its branch (M-10, [lesson 1](FRAMEWORK.md#agent-lesson-1)).

| Stream | Typical scope |
| --- | --- |
| Governance | Agent rules, gates, templates, documentation sweeps |
| Rebuild | Hub plan, visual system, batch rebuilds |
| Framework | Unified framework tree and thin AGENTS wiring |
| Apps | One app, rename, or archive per pull request |
| Dependabot | Bot pull requests only |

The coordinator sets merge order from the live open pull request list (O-09), not from this table.

## Merge order (standing)

1. Read open pull requests on GitHub (`gh pr list`), not chat summaries.
2. Merge one pull request at a time when every required check on the **current head** is green and dependencies are on `main` (M-03).
3. Governance and policy gates usually land before the framework tree; app work follows registry and naming rules (N-01).
4. When the routine requires it, wait for the `main` deploy and live smoke (D-02) before the next merge.

## Held branches

Work in progress uses `cursor/<topic>-5a39` until a pull request opens. **Hold** means commits on a branch with no pull request.

- Framework PR **#77** (draft): `cursor/omni-framework-phase-a` until **#52** and **#57** are on `main`; then merge `origin/main` only (no rebase). Lessons 15 to 17 stay in **#57**, not Phase A.
- Layout target (no PR): `cursor/repo-layout-target-hold-5a39`, design in [decisions/REPO-LAYOUT-TARGET.md](decisions/REPO-LAYOUT-TARGET.md). One move PR when fewer than five non-bot PRs are open; until then drain the queue and freeze new PRs.
- Survey tier (parked): branches for #78 to #85 stay pushed; one combined survey PR after **#77** lands on `main`.
- Framework hold: `framework/` plus wiring (thin AGENTS, harness in CI), not governance survey files.
- Survey outputs: adoption, tangential, and new-app ideas stay as study notes on the **owning stream's** held branch. They do not drive a new app pull request by themselves.
- Do not force-push a held backlog branch (M-07).

## Pull request conventions

At the top of the body (above the template):

- **Stream:** role name (who may merge `main` into this branch).
- **Depends on:** `none`, or a pull request or change that must be on `main` first.

Ship with squash merge, a neutral title, and an **empty or neutral body** (M-11, V-08). No private trailers such as `Co-authored-by` on `main`. Update by merging `origin/main`, not rebase (M-07, [lesson 3](FRAMEWORK.md#agent-lesson-3)).

## Verify from GitHub

Chat claims about CI are stale until the **current head** matches GitHub:

- Checks tab on the pull request (required: `secrets`, `build`, plus any jobs that branch triggers).
- Conflict state on the pull request page, not only local git.
- After merging `main`, run `python builder/build.py` and `python builder/selftest.py` locally (G-01, G-03).

## Maintenance

Governance stream keeps merge-order and pull request rows current. Rebuild and Framework streams update held-branch rows in their own pull requests. App streams edit this file only when coordination rules change.