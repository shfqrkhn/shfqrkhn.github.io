<!-- Every section is required (rule R-03 in docs/FRAMEWORK.md). Write "none" only with a reason. -->

**Stream:** `governance`, `frame`, `apps`, `radar`, or `Hotfix:` plus one line stating why (defect on `main`, red CI on `main`, or security)

**Depends on:** open pull request numbers this change needs merged first, or `none`

## What changed and why

## Repo-wide sweep (required)

- [ ] Sibling instances of the same issue were fixed in this change, or each leftover is listed below with why it does not apply
- [ ] Hub, kit, or design-system changes were applied to every app (and engine, starter, bundles) where they apply, not only the hub

**Leftovers (if any):**

## Spec and acceptance criteria

<!-- specs/<slug>.md and the AC ids this PR adds or changes (S-01). Docs-only or refactor: say so. -->

## Siblings checked

<!-- Where you searched for the same pattern, what you fixed, and why any leftover does not apply (B-02, B-03). -->

## Red-team findings and patches

<!-- For each attacker in R-01: what you tried, what you found, the patch and its test. Open holes: reason and owner question (R-02). -->

## Tests

<!-- The failing-first test per AC or bug, and what ran: build, self-test, Playwright (T-01, T-02, G-03). -->

## Receipt

<!-- Short shift receipt (lesson 16; patterns from nightshift, study only). List "none" with reason when empty. -->

- **Delivered:**
- **Tried and rejected:**
- **Checks run (with results):**
- **Evidence attached:**
- **Parked decisions (default chosen and why):**

## Budget and rollback

<!-- Size change in KB; past a size target, the measured size and why (P-11). Rollback path (M-09, D-04). -->

## New or renamed page (when it applies)

<!-- Sprawl case (P-04). For a new or renamed app: pun title (`check_naming.py`), clash check across products, repos, packages, stores and trademarks; shortlist with results and the owner's pick (N-01 to N-03). -->

## Checks

- [ ] `python builder/build.py` and `python builder/selftest.py` pass
- [ ] Sources edited, not generated files in `site/` (B-01)
- [ ] Nothing private or identifying (V-01, V-02); stop and report if unsure (V-07)
- [ ] Protected paths touched (M-05): listed here, owner notice sent at merge
- [ ] App, `builder/`, or workflow changes: updated `docs/STATUS.md` and/or `docs/BACKLOG.md` (O-09)

**Squash commit message (required):** Set an explicit neutral squash **title** and an **empty or neutral body** (do not inherit branch commit text). GitHub may set squash author to your profile display name; that is allowed. CI **fails** if the PR title or body would put private names on `main`, or if the new `main` commit message carries trailers such as `Co-authored-by` with private names. Branch trailers **warn** only. Roll forward only; never force-push (V-08, M-11).

**Git identity for agents:** `git config user.name` = GitHub login; `user.email` = `<id>+<login>@users.noreply.github.com`. Cloud hosts may inject `Co-authored-by` on `git commit`; warnings are OK on the branch, but keep the squash message clean.

**Protected paths CI:** An independent `protected-path` job in deploy compares this branch to base; OWNER_NOTICE lines land in the job summary when the guardrails baseline shifts.
