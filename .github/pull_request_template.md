<!-- Every section is required (rule R-03 in docs/FRAMEWORK.md). Write "none" only with a reason. -->

## What changed and why

If this adds a registry page: state why no existing app could host it, the distinct everyday job, budget fit, and duplication check. Add `new_app_justification` and update `builder/sprawl-baseline.json` `page_ids`.

## Spec and acceptance criteria

<!-- specs/<slug>.md and the AC ids this PR adds or changes (S-01). Docs-only or refactor: say so. -->

## Siblings checked

<!-- Where you searched for the same pattern, what you fixed, and why any leftover does not apply (B-02, B-03). -->

## Red-team findings and patches

<!-- For each attacker in R-01: what you tried, what you found, the patch and its test. Open holes: reason and owner question (R-02). -->

## Tests

<!-- The failing-first test per AC or bug, and what ran: build, self-test, Playwright (T-01, T-02, G-03). -->

## Budget and rollback

<!-- Size change in KB; past a size target, the measured size and why (P-11). Rollback path (M-09, D-04). -->

## New or renamed page (when it applies)

<!-- Sprawl case (P-04). For a new or renamed app: pun title (`check_naming.py`), clash check across products, repos, packages, stores and trademarks; shortlist with results and the owner's pick (N-01 to N-03). -->

## Checks

- [ ] `python builder/build.py` and `python builder/selftest.py` pass
- [ ] Sources edited, not generated files in `site/` (B-01)
- [ ] Nothing private or identifying (V-01, V-02); stop and report if unsure (V-07)
- [ ] Protected paths touched (M-05): listed here, owner notice sent at merge

**Squash commit message:** On merge, edit the squash title and body yourself before confirming. Use only that neutral text; do not keep or add `Co-authored-by` trailers (some cloud hosts inject them on `git commit`). CI fails when any PR commit author, email, message, or trailer, or the PR title or body, matches the privacy name list (matches are never printed). If a commit already has a bad trailer, add a new commit that fixes content only; never force-push or rewrite history (V-08, M-11).

**Git identity for agents:** `git config user.name` = GitHub login; `user.email` = `<id>+<login>@users.noreply.github.com`. Prefer `git commit -m "one line"` with no extra trailers before push.

**Protected paths CI:** An independent `protected-path` job in deploy compares this branch to base; OWNER_NOTICE lines land in the job summary when the guardrails baseline shifts.