# CodeQL Alert Remediation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:executing-plans` to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Resolve all 35 open CodeQL findings on `main` without weakening analysis, then verify the default-branch scan reports zero open findings.

**Architecture:** Fix source templates and Python tooling at the identified sinks and source paths. Keep the changes on one hotfix branch, add regression coverage for the vulnerable behaviors, and use the repository’s required PR checks and post-merge CodeQL analysis as the final acceptance gate.

**Tech Stack:** Python 3, HTMLParser, browser DOM APIs, Web Crypto, GitHub Actions CodeQL, existing Python/Node/browser checks.

**Spec:** User request in this chat; repository constraints in `AGENTS.md`, `docs/FRAMEWORK.md`, and `docs/PRIVACY.md`.

## Global Constraints

- Edit app sources; do not hand-edit generated `site/` output.
- Every bug fix includes a regression test.
- Run `python builder/build.py` and `python builder/selftest.py`; PR checks `secrets` and `build` must pass.
- All changes reach `main` by a squash PR; never push directly to `main`.
- Do not dismiss genuine findings or weaken security gates.
- Recompute CSP hashes with `python builder/rename.py --repair-csp <file>` when inline script changes require it.

## Review Focus

- User-controlled labels, imported data, and stored records render as text and cannot become markup or executable URLs.
- Random identifiers and shuffles use Web Crypto without modulo bias.
- API keys never enter browser storage; the active tab retains only the in-memory key.
- HTML scanning/build helpers correctly handle case-insensitive tags and whitespace in end tags without removing intended script content.
- Prototype-shaped keys cannot alter object prototypes during recursive copies.

---

### Task 1: Remove stored API credentials and insecure randomness

**Files:**
- Modify: `sources/apps/APPS-WORK-MeetingMediator-v0.5.3.html`
- Modify: `sources/apps/APPS-LIFE-HumHaven-v0.1.0.html`
- Modify: `sources/humhaven/src/humhaven.html`
- Test: existing MeetingMediator and HumHaven test suites, plus focused regression cases where needed

- [x] Add failing tests proving stored BYOAI config excludes API keys and secure random helpers produce valid IDs and Fisher-Yates indices.
- [x] Keep keys in runtime state only and remove legacy stored keys; use rejection sampling for bounded secure random values.
- [x] Run the targeted tests and CSP repair for edited HTML files.

### Task 2: Make alerting HTML sinks safe

**Files:**
- Modify: `sources/apps/APPS-WORK-MeetingMediator-v0.5.3.html`
- Modify: `sources/apps/APPS-LIFE-StepSleuth-v1.2.4.html`
- Modify: `sources/apps/APPS-LIFE-FlexxFiles-v2.5.16.html`
- Modify: `sources/apps/APPS-GUID-WalkthroughWizard-v1.2.2.html`
- Modify: `sources/apps/APPS-GUID-RecipeRolodex-v1.4.2.html`
- Modify: `sources/apps/APPS-GAME-WorldCupWizard-v1.5.4.html`
- Test: the affected app browser/behavior tests

- [x] Add regressions for hostile stored/imported strings at each affected render path.
- [x] Replace unsafe data-to-markup flows with DOM text/element construction or validated allowlisted values; keep intentional presentation structure.
- [x] Run affected app checks and repair CSP hashes where required.

### Task 3: Harden Python checks and HTML extraction

**Files:**
- Modify: `converge/omni_check.py`
- Modify: `site/scripts/check_privacy.py`
- Modify: `builder/new_app.py`
- Modify: `builder/build.py`
- Modify: `site/scripts/check_pages.py`
- Modify: `site/scripts/check_js.py`
- Modify: `sources/humhaven/tools/build.py`
- Test: existing builder/privacy checks plus focused parser and control-character regressions

- [x] Add failing tests for control characters, handle-domain boundaries, mixed-case script tags, and whitespace-tolerant closing tags.
- [x] Use explicit code-point checks and parser-backed extraction where a regex currently interprets HTML structure.
- [x] Run the focused Python checks.

### Task 4: Fix unsafe utility and dynamic code paths

**Files:**
- Modify: `sources/apps/APPS-TOOL-TrendTracker-v1.5.17.html`
- Modify: `sources/apps/APPS-FINA-PennyPlanner-v1.4.28.html`
- Modify: `sources/apps/APPS-GAME-WorldCupWizard-v1.5.4.html`
- Test: targeted import, code-generation, and WorldCup formatting regressions

- [x] Add failing tests covering prototype-shaped properties, untrusted code-construction inputs, and the affected score formatting paths.
- [x] Guard recursive copies against dangerous keys, remove unsafe dynamic code construction, and remove identity replacements without changing intended results.
- [x] Run targeted app checks and repair CSP hashes where required.

### Task 5: Verify and land the remediation

**Files:**
- Verify: all changed source and test files

- [x] Run the targeted regression suites, `python builder/build.py`, and `python builder/selftest.py`.
- [x] Run the repository security and policy checks; ensure no CodeQL alert is hidden by a dismissal or weakened rule.
- [ ] Open one `Hotfix:` PR, wait for required checks and CodeQL, then squash-merge when green.
- [ ] Verify `main` has 0 open PRs, only the protected `main` branch, and 0 open CodeQL, Dependabot, and secret-scanning alerts.

## Verification notes (2026-12-10)

- `python -u builder/build.py`: passed all build gates. Existing warnings remain for the oversized `docs/rebuild/PLAN.md` and the page-quality warnings listed by `check_pages.py`.
- Focused Python tests: 7 passed. `check_pages.py` passed for 46 pages; `check_js.py` parsed 99 inline scripts, 4 modules, 28 JSON blocks, and 11 JavaScript files.
- A full `python -u builder/selftest.py` run reported 55 passed and 3 failed. The temp-copy gate failures were caused by the self-test not staging `builder/html_tools.py`; the fixture now stages it, and both injected defects were rechecked (clean copy exits 0, planted copy exits 1). The KD browser test had a missing `os` import, a mobile visibility wait, and a stale `.rv` assertion; its six remaining behavior checks now pass.
- The remaining full-self-test failure was local shell resolution: `bash` selected the WSL launcher, which cannot mount its missing disk. The same pipefail test passed under the installed Git Bash binary. CI runs the shell check on Ubuntu.
