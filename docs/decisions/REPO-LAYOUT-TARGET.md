# Target repository layout (design only)

**Status:** hold branch `cursor/repo-layout-target-hold-5a39`. **No file moves in this step.** No pre-created target folders on hold branches. One atomic migration PR later, only when fewer than five non-bot pull requests are open; until then drain the queue, freeze new PRs, and update with `git merge origin/main` only (M-07).

**Goals:** one folder per app (source, demo data, tests, app assets together), keyed by registry **`id`**; stable public **addresses**; approved display titles from `docs/rebuild/names.md` applied at move time; one shared frame; one builder area; docs in how-to, reference and decisions; converge and survey data colocated; generated site output never committed (B-01).

**Prerequisite rename:** SourceSifter (RepoRadar catalogue / radar) lands on `main` before the layout move.

**Until the move:** shared styles stay in `site/scripts/ui.css` (and `site/scripts/rebuild/`); do not split frame assets early.

## Current tree on `main` (2025-12-02, Toronto)

| Area | Path | Role |
| --- | --- | --- |
| Apps (flat files) | `sources/apps/*.html` | 37 versioned single-file apps |
| Shared engine | `sources/engine/*.js` | Study reader program, demo contract |
| Method pages | `sources/method/*.html` | RepoRadar catalogue, Prompt Clipboard, KD sources |
| App sidecars | `sources/{reporadar,nesteggninja,humhaven,riffready,rebuild}/` | Vendored assets, specs, partial apps |
| Builder | `builder/` | `build.py`, registry, tools, icons, selftest |
| Published inputs | `site/scripts/`, `site/content/`, `site/templates/`, `site/robots.txt` | Authored; rest of `site/` git-ignored generated |
| Docs (mixed) | `docs/` | FRAMEWORK, HOWTO, PRIVACY, rebuild, plans, runbooks, STATUS, BACKLOG |
| Converge | `converge/` | Scripts, ledger, goals, per-app tests under `converge/tests/` |
| Framework profile | `framework/` | Omni tree and harness (when on `main`) |
| CI | `.github/workflows/` | Full-repo checkout; no path filters today |

Authority for addresses and storage remains `builder/registry.json` and `site/scripts/rebuild/storage-map.json` (generated into `site/` on build).

## Target tree (logical)

```text
/
  apps/                          # one directory per registry id (live or archived); address unchanged
    <id>/
      app.html                   # built page source (from sources/apps/APPS-*.html)
      demo/                      # demo fixtures, seeded JSON, tour copy
      tests/                     # from converge/tests/<Name>/
      assets/                    # vendored or static assets used only by this app
      spec.md                    # optional S-01 spec (today often under docs/plans/)
  frame/                         # shared runtime and design system (no app chrome)
    engine/                      # from sources/engine/
    scripts/                     # ui.css, kit, demo-mode, contrast helpers
    rebuild/                     # shell.js, components, storage-map template
  builder/                       # orchestration only (registry, build.py, gate runner, icons)
  publish/                       # authored site inputs (not generated pages)
    content/                     # from site/content/
    templates/                   # from site/templates/
    robots.txt
  site/                          # build OUT only; entirely git-ignored except a README pointer
  docs/
    how-to/                      # operator and contributor recipes
    reference/                   # rulebooks and catalogues agents must read
    decisions/                   # ADRs, migration notes, rebuild strategy (this file)
  data/                          # machine-readable operations and survey artefacts
    converge/                    # from converge/ (scripts, ledger, goals, resource map)
    survey/                      # governance survey holds, foss shopping ledgers (git-tracked excerpts)
  framework/                     # Omni profile (unchanged role)
  .github/                       # workflows updated for new roots
  AGENTS.md, README.md, CONTRIBUTING.md, SECURITY.md
```

**Gate scripts** stay callable as today: either remain under `frame/scripts/` with stable names (`check_pages.py`, …) or under `builder/gates/` with thin wrappers; migration must not rename gates without the G-05 row and selftest plant in the same PR.

## Mapping table (old path → new path)

| Old | New | Notes |
| --- | --- | --- |
| `sources/apps/APPS-*-<slug>-vX.html` | `apps/<id>/app.html` | Folder name is registry `id`; visible title from `names.md` at move; version in registry |
| `converge/tests/<PascalCase>/` | `apps/<id>/tests/` | Map via registry `id`, not display title |
| `sources/reporadar/vendor/` | `apps/reporadar-github/assets/vendor/` | Example slug from registry address |
| `sources/nesteggninja/` | `apps/stashsensei/` (or hold slug) | Align with registry when rename lands |
| `sources/humhaven/` | `apps/humhaven-radio/` | Spec and tests beside source |
| `sources/riffready/` | `apps/riffready-music-practice/assets/` | Build artefacts stay git-ignored |
| `sources/method/TECH-*.html` | `apps/<method-slug>/app.html` | Three method sources become three app folders |
| `sources/engine/*.js` | `frame/engine/*.js` | Build inlines as today |
| `site/scripts/ui.css`, `demo-mode.js`, `rebuild/` | `frame/scripts/…` | **In the move PR only**; until then stay under `site/scripts/` (B-03) |
| `site/scripts/check_*.py`, `test_*.py` | `frame/scripts/` or `builder/gates/` | Pick one home; update `paths.py` once |
| `site/content/` | `publish/content/` | Generated pages unchanged in output |
| `site/templates/` | `publish/templates/` | |
| `site/robots.txt` | `publish/robots.txt` | |
| `docs/HOWTO.md`, `docs/runbooks/` | `docs/how-to/` | Split files if byte budget needs it |
| `docs/FRAMEWORK.md`, `PRIVACY.md`, `STATUS.md`, `BACKLOG.md` | `docs/reference/` | Symlinks or build copy for one release if links break |
| `docs/rebuild/`, `docs/plans/`, `STAGE0-*.md` | `docs/decisions/` | Rebuild plans and ADRs |
| `converge/*` (except receipts) | `data/converge/*` | `receipts/` stays git-ignored |
| `docs/governance/SURVEY-*.md`, `docs/rebuild/foss/` | `data/survey/` | Single survey plus converge data home |
| `builder/build.py` output `site/` | `site/` (ignored) | **No change** to deployed URLs |

**Unchanged on purpose:** `builder/registry.json` location (or only path string updates inside), GitHub Pages root (`/` on `main`), per-page addresses `/<kind>/<slug>/`, Tabler icons under `builder/icons/`, `.github/workflows/` filenames.

## URLs and storage (must not break)

| Concern | Rule |
| --- | --- |
| **Public URLs** | Registry `address` and `kind`/`slug` unchanged. Build still writes `site/<kind>/<slug>/index.html`. `404.html` forwards use `former_names` and `aliases` in registry only. |
| **Storage keys** | `storage-map.json` keys are app ids and defined prefixes (P-09). Folder moves do not rename keys. Migration PR must not edit live storage prefixes; verify with `test_vault.py` and rehearsal tests. |
| **Service worker** | Cache names derive from app `version` and content `sha256` in `build.py`, not repo paths. After migration, one full build must produce identical `sw.js` `PAGES` keys and cache strings for the same registry snapshot (idempotency selftest). |
| **Hub version** | `omnevum-hub-version` meta and `VERSION` in builder stay the semver bump vehicle; layout PR may bump patch once with no user-visible URL change. |
| **Deep links in docs** | One-time redirect table in migration PR: `docs/FRAMEWORK.md` → `docs/reference/FRAMEWORK.md`; agents read `AGENTS.md` router updated same commit (B-02 grep). |

## CI and path governance updates (migration PR)

| Component | Change |
| --- | --- |
| `builder/paths.py` | Single module: `APPS_ROOT`, `FRAME`, `PUBLISH`, `OUT`, `DATA_CONVERGE`, `DOCS_*` |
| `builder/build.py` | Read apps from `apps/<slug>/app.html`; emit to same `site/` layout |
| `builder/selftest.py` | Planted paths, registry resolution, `OMNEVUM_BUILDER` copy layout |
| `site/scripts/*` callers | Import roots from `paths.py` or env `OMNEVUM_ROOT` |
| `.github/workflows/deploy.yml` | No path filter today; add optional `paths:` only if jobs can skip doc-only survey edits under `data/survey/` |
| `review_protected_paths.py` | Extend baseline for `builder/guardrails_baseline.json` if gate paths move |
| `check_secrets.py` / gitleaks | Walk rules for new roots; forbid committing `site/` and `data/converge/receipts/` |
| `check_docs.py` | New doc homes and byte budgets per folder |
| `check_rules.py` | Citations in FRAMEWORK for doc paths |
| Playwright / converge | Discover tests via `apps/<slug>/tests/` manifest or registry field `test_dir` |

## Migration plan (one atomic PR)

**Preconditions**

1. Open non-bot pull requests &lt; 5 (drafts count toward cap unless parked); no new PRs opened while draining unless hotfix (lesson 17 on `main`).
2. `#52` and `#57` on `main` (policy gates and rules sweep) before layout if they touch the same path files.
3. `#77` Framework Phase A landed or explicitly out of scope for path renames in `framework/`.
4. Owner sign-off on this decision doc on the hold branch (merge to `main` as docs-only first if needed).

**During migration (single PR, one squash)**

1. `git mv` bulk with registry and `paths.py` updated in the same commit series inside one PR (no multi-PR stacks).
2. Mechanical updates: README map, AGENTS.md, FRAMEWORK cross-links, `converge/RADAR.md`, how-to links, workflow `working-directory` if any.
3. Compatibility: optional one-release shim scripts at old paths that print a deprecation warning (remove in follow-up only if owner agrees).
4. Run `python builder/build.py` and `python builder/selftest.py` plus Playwright matrix; compare `sw.js` and sitemap to pre-migration snapshot on same registry.
5. No storage-key or URL schema changes in the same PR unless a separate owner-approved rename PR (N-05).

**After merge**

- Every open branch: `git merge origin/main` only; resolve path conflicts by taking `main` layout.
- Parked survey tier-A branch: replay onto new paths before reopening one combined governance PR.

## Red-team (layout and migration)

| Risk | Mitigation |
| --- | --- |
| **Broken internal links** | `check_docs.py` link pass; grep `docs/`, `AGENTS.md`, FRAMEWORK for `sources/`, `site/scripts`; fix in atomic PR. |
| **GitHub Pages 404** | Pages publishes `site/` artifact only; folder moves in repo do not change deploy root if build output unchanged. Verify live smoke: hub, one app per kind, offline open. |
| **Service worker stale shell** | Bump hub cache generation in build if any shared script path hash changes; D-05 toast path unchanged. Factory reset tests must pass. |
| **Agent docs wrong** | `AGENTS.md` must list new roots in one table; `docs/reference/FRAMEWORK.md` F-04 self-sufficient clone test; remove dead `builder/agent_rules_paths.json` pointer if still present. |
| **Converge scripts** | `python converge/omnevum_update.py` entrypoints move to `data/converge/`; update `update.yml` and RADAR in same PR. |
| **Protected path noise** | Large `git mv` will trip `protected-path` job; pre-list OWNER_NOTICE in PR body; no threshold changes in layout PR. |
| **Dual layout drift** | No partial moves: CI fails if any `sources/apps/*.html` remains after migration (gate in build). |
| **PII in survey data** | `data/survey/` only track public governance text; never copy `converge/receipts/` or privacy names files. |

## Open questions (owner)

1. ~~Slug directory name~~ **Resolved:** folder name is registry `id`; URL `address` and `slug` unchanged in registry.
2. Whether `specs/` is created at repo root or only `apps/<slug>/spec.md`.
3. Keep `history/` local-only beside `builder/archive.py` or under `data/` git-ignored.

---

**Next step when unblocked:** merge this decision to `main` (docs-only) from the hold branch, then schedule the atomic move PR when the open count is below five.