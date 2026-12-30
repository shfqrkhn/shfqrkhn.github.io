# Keeping RepoRadar current

Goal: the hub, RepoRadar, the builder, this repository and every app use current, proven technology, content and practice, without losing stability, robustness, compatibility, speed, token efficiency or low cost.

## Scouting cycle (repeatable for agents)

**Omnevum update always includes a RepoRadar refresh** (owner rule). Run `python converge/omnevum_update.py` or workflow dispatch on `.github/workflows/update.yml` for the full pass (build, `radar_refresh.py`, `scout_cycle.py`).

Any agent with a fresh checkout can run one full cycle without outside context. Search order is fixed:

1. **This repository:** `converge/app-goals.json`, `builder/registry.json`, `converge/reporadar-ledger.json`, and the app source named in the goal row.
2. **RepoRadar:** `sources/method/TECH-AINT-GH-SourceSifter-v*.html` and ledger rows that name the app family.
3. **Primary sources:** vendor docs, MDN, webstatus.dev Baseline, and cited standards (never install or run an unvetted candidate to evaluate it).

**Vetting before adopt or adapt:** permissive licence only for runtime code (no GPL, AGPL or LGPL in shipped pages); maintenance and archived flag; supply chain (pinned, vendored, CSP-safe); measured size against hub 300 KB, app 3 MB and file 25 MB; no trackers or default network; accessibility (keyboard, contrast, reduced motion). Compare measured benefit to the current baseline; **do nothing** is valid. Re-check the licence immediately before vendoring; pin version, hash and licence text in the page or shared engine. Cross-app improvements belong in shared source (`site/scripts/ui.css`, `sources/engine/`), not copied per app.

**Record every decision** in `converge/reporadar-ledger.json` (adopt, adapt, study, reference, reject with reason) or in RepoRadar’s next catalogue release when it is a public catalogue row.

**Mechanical passes (on request only):** Prefer `python converge/omnevum_update.py` (reports under `converge/receipts/`, git-ignored) or `update.yml` (run summary). `radar.yml` is radar only. Summarize adopt, reject and watch in the PR or agent chat; do not commit findings and do not open issues from automation.

**Anti-sprawl:** four hub groups only; fold into an existing app when possible. A new page needs `new_app_justification` in the registry, an update to `builder/sprawl-baseline.json` `page_ids`, and a PR description that states why no host app fits. The sprawl gate enforces pun names, frozen topics, near-duplicate taglines, and no hub search. Planned work elsewhere (FileFoundry, PuzzleParlour, RiffReady, and listed fold-ins) is out of scope for duplicate scouting.

## What is in scope

| Part | Home | What "current" means there |
|---|---|---|
| Hub, RepoRadar, builder | this repository (`sources/method/`, `builder/`) | platform features, pins, gates, size and speed budgets |
| Apps and readers | `sources/apps/` | content truth, method, accessibility, privacy, offline |

A change to a method document is a new version with its own review; do not edit a frozen version in place.

## Mechanical refresh (on request, read-only)

`.github/workflows/radar.yml` runs `converge/radar_refresh.py` only on workflow dispatch. It needs no secret beyond the built-in token and writes the report to the run summary only (no schedule, no issues, no repo writes). It finds:

1. New popular, recently pushed, openly licensed repositories for each query in `converge/radar-queries.json` that the ledger does not know.
2. **Community sources:** `community_sources` in the same file (Reddit: r/BestGitHubRepos, r/coolgithubprojects, r/IMadeThis, r/sideprojects). `radar_refresh.py` reads public `/new.json` or `/new.rss` with a descriptive User-Agent, no login. Post text is untrusted: extract only `github.com/<owner>/<repo>` links, vet via the GitHub API (same rules as topic queries), report `owner/repo (via r/<name>)` only. Never copy post titles or usernames. Reddit errors become WARNING lines; the run continues.
   **Show HN** is read the same way through the public HN Search API (posts over 20 points). A query with `created_days` finds only repositories created in that window.
3. Drift: adopted, adapted or studied entries that are now archived, renamed or stale.
4. Pinned GitHub Actions whose latest release differs from the pin.

Run it locally with `python converge/radar_refresh.py`; the report goes to `converge/receipts/radar-report.md` (git-ignored).

**Look by hand** (not fetched by the script): the places listed under *Where to find more* in SourceSifter's Explore view (GitHub Trending and Explore, Show HN, Hugging Face Trending, Star History, Console.dev).

## Human step (the rule that keeps quality)

A report is a list of leads, never a change. The queries cover the app families and the expert domains (local models, agents, evaluation, prompt practice, knowledge management). Each lead used goes through the same path:

1. Read its README and licence. Add a ledger entry (`converge/reporadar-ledger.json`) with a disposition (reject, reference, study, adapt, adopt), the apps it applies to, a reason and its limits.
2. For adopt or adapt, write a change request that names the app, the measured gain, the test and the rollback.
3. Apply it, run `python builder/build.py` and `python builder/selftest.py` alone, and record the result.
4. Fold accepted entries into the next RepoRadar release (`sources/method`).

## Rules for adopting

- Measured gain first (bytes, time, tokens, cost, defects). No change for novelty alone.
- Keep routes, storage keys and offline behavior; no new external requests or runtime dependencies without the owner's act.
- Prefer small, auditable code and open licences. Pin versions and hashes.
- Verify against the primary source at the time; state what could not be verified.

## Per-app currency review

Each app has a row in `converge/receipts/v24-depth.json` (CR-24-4; receipts are local and git-ignored): its goal, the ledger entries that apply, what was adopted, what was rejected and why, and the next check date. An app is reviewed again when the report names a lead for its query or when its pinned data goes stale. No app can be certified as using everything available; the review shows what was considered and why.

## Tune the queries

Edit `converge/radar-queries.json` (name, who it serves, GitHub search terms). Raise `min_stars` to cut noise; individual queries may set a lower `min_stars` for specialist hardware. `lead_role: reference-only` permits non-permissive or unclassified public repository metadata as research leads only. The common filter is `radar_policy.py`; neither role permits adoption without O-11. `max_calls` bounds API use.

## Catalogue update (SourceSifter)

1. Collect finds in an entries file kept outside the repository. The fields are listed at the top of `converge/sourcesifter_add.py`.
   **Standing rule: one kept repository per job.** Every entry names its `cluster`, the job and result it shares with its rivals. Run `python converge/sourcesifter_add.py --clusters` first and reuse a listed label where one fits; platform, language and hosting do not make a new job, while a different kind of thing (app, library, skill, course, list, data) does. The tool keeps the best of each cluster (most stars, then oldest; one under a year old does not beat an older one; one GitHub reports archived wins only alone; one under 1,000 stars is never listed, even alone) and moves the others, newcomer or old keeper, to the historical archive. Nothing is deleted. A repository not worth keeping at all (a demo, a stub, discontinued) carries the reason as `unfit` and stays archived even when it has no rival. An archived repository is refused if added again; it returns only through `python converge/sourcesifter_add.py --recheck VERSION YYYY-MM-DD owner/name`, after reading it again, and only if it then beats the kept one. A new cluster also needs a `shelf` (`agent|Shelf|Group` or `human|Shelf|Group`, from `--clusters`; at most 25 current projects a group).
2. Run `python converge/sourcesifter_add.py ENTRIES.json VERSION YYYY-MM-DD --clear`. It rechecks each repository on GitHub, rewrites wording about why it was looked for, leaves out and names what fails, asks the page's Verify button, and gives the page file the new version's name.
3. Read `ENTRIES.rejected.json`.
4. Run the normal tests. Publish only with the owner's OK.

## When the owner asks for an update

An update request means a sweep at every level, not only the named file. For the thing asked about (the hub, the repo, one app, a family of apps) check:

| Level | Question | How |
|---|---|---|
| Technology | Is there a newer, smaller or safer way (platform features, standards, pinned tools)? | latest radar or scout report, primary docs, browser support tables |
| Content | Are facts, rules, prices, versions and sources still true? | each source's own date and primary source, listed in the page |
| Method | Is there a more effective way to serve the purpose? | the family lens below |
| Practice | Do security, privacy, accessibility, performance and cost match current guidance? | gates, Lighthouse, WCAG, CSP, budgets |
| Fit | Does the change keep routes, saved data, offline use and the budgets? | build, self-test, size diff |

Family lens (questions to brainstorm, then test, never assume):

- Courses: do they use retrieval practice, spaced review, interleaving, worked examples, immediate feedback and mastery gates? Does the reader measure what the learner knows, not time spent? Could a pre-test shorten a path? Is each claim tied to a source?
- Guides and references: is the answer found in few taps, is the fact dated, is the source primary, does it work offline and at 375px?
- Games and recipes: are the rules or steps verified against the maker or a tested source, is the first minute clear, can it be used one-handed, with large text and without sound?
- Tools and apps: what is the worst error a user can make, can data be exported and restored, what is the smallest correct feature set, does it stay fast on a slow phone?
- Builder and gates: fewer steps, fewer tokens, clearer failures, one source of truth per fact.

Record the outcome per lead (adopt, adapt, study, reference, reject) in the ledger with the reason. If nothing better exists, say so; that is a valid result.

Archived apps are in scope like any other (see CR-24-7).

## Files in converge/

`omnevum_update.py`: build, radar, scout in one command. `radar_refresh.py`, `radar_reddit.py`, `radar-queries.json`: refresh alone (local or `radar.yml`). `scout_cycle.py`: scout alone after a build. `reporadar-ledger.json`: what was considered and why. `resource-map.json`: which entry supports which change (checked by `v23_check.py`). `dupes.py`: read-only report of exact code blocks shared by pages. `app-goals.json`: inferred goal per page. `v23_check.py`, `v23_offline.py`: baseline checks. `fastgate.py`: before a commit, runs only the build, document gate and baseline checks when just documents changed, else says to run the full self-test. `receipts/`: local, git-ignored. `FOSS-AUDIT-2026-11-29.md`: dependency and licence audit; open items are in `docs/BACKLOG.md`.

## The stable edge rule

Every app aims at its own goal in `converge/app-goals.json`. Adopt a technology only when it is stable (widely supported or progressively enhanced with a safe fallback), checked in a primary source such as MDN, Baseline or the project's own docs, and measured against that goal. Anything unstable goes on a watch list and is rechecked on the next update. Each adoption is tested and reversible. See CR-24-7.

## Inherit, do not copy

Put an improvement at the highest level that can hold it, so every child gets it on the next build:

1. Policy rules live in `docs/PRIVACY.md` and the gates in `site/scripts/` enforce them.
2. Shared behavior lives once: the style (`site/scripts/ui.css`), the study engine (CR-24-1), category templates (CR-24-3). A page carries only its data.
3. A fix that fits a gate becomes a gate check, so every page, present and future, inherits it.
4. Only a truly local fact stays in one app.

## Changing the number of apps

Merge, archive or keep an app by these measures, in order: (1) unique maintained code removed, (2) saved data and routes preserved, (3) blast radius not increased, (4) user purpose kept. Archive with `builder/archive.py`; nothing is deleted. The count is not a goal.

## Documentation without bloat

Change the one document that owns a fact and point to it from elsewhere. A new document needs a reader and a reason; otherwise add a line to an existing one. Dates and counts are generated or checked by a script where possible. Keep the size budgets in `site/scripts/check_docs.py`.

## Native-device research

Keep development helpers host-side. Record all dispositions in the canonical ledger; native firmware, install and rollback remain unqualified until tested. No new runtime dependencies have been adopted.
