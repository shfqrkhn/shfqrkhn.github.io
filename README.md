# Omnevum

Pronounced om-nee-VEE-um, like continuum.

[![deploy](https://github.com/shfqrkhn/shfqrkhn.github.io/actions/workflows/deploy.yml/badge.svg)](https://github.com/shfqrkhn/shfqrkhn.github.io/actions/workflows/deploy.yml) [![health](https://github.com/shfqrkhn/shfqrkhn.github.io/actions/workflows/health.yml/badge.svg)](https://github.com/shfqrkhn/shfqrkhn.github.io/actions/workflows/health.yml) [![licence: MIT](https://img.shields.io/badge/licence-MIT-blue.svg)](LICENSE)

Local-first apps, tools, games, guides, recipes and courses, published at https://shfqrkhn.github.io.
Many work offline and install as apps; weather, radio, AI chat and other live features need a network. Your data stays in your browser unless you export it. No account, no tracking.

## What is on the site

42 pages in 7 groups (16 courses, 9 apps, 5 tools, 4 guides, 4 references, 3 games, 1 recipe book), all published; 10 of them sit in the hub Archive. Newest: DrizzleDiva (weather and what to wear), 2026-12-23. One look everywhere: Precision Slab.

This repository holds the apps, the builder and the checks. Generated files are never committed: GitHub builds and deploys on every push to `main`.

## Quick start

```bash
python -m pip install -r requirements.txt
python builder/build.py
```

The site is then in `site/`. Open `site/index.html` through any local web server.

## How it fits together

```text
sources/apps/*.html   one self-contained HTML file per app (authored)
builder/registry.json  every page: name, address, colour, archive state (the one source of truth)
        |
        v   python builder/build.py        validate, build, run every gate
site/                  the published site (generated pages, worker, manifest) plus authored scripts/ and content/
        |
        v   .github/workflows/deploy.yml   build, test, deploy to GitHub Pages
https://shfqrkhn.github.io
```

## Repository map

| Path | What it holds |
|---|---|
| `sources/apps/` | The apps, one file each, versioned in the file name |
| `sources/engine/` | Shared programs inlined at build: the study engine (15 readers), FSRS-5, puzzle, lobby and tool cores |
| `sources/vendor/`, `sources/riffready/` | Vendored libraries (Chart.js); RiffReady parts and page builder |
| `sources/intelinsight/`, `sources/trimtuck/`, `sources/rebuild/` | Third-party notices; `storage-map.json` (saved-data prefix per app) |
| `sources/nesteggninja/` | NestEggNinja planner source, recovered; the build embeds it in StashSensei |
| `sources/castcrumbs/` | CastCrumbs Atlas source: template, logic, packed offline corpus, page builder and tests (`scripts/build_page.py` writes the single page in `sources/apps/`) |
| `sources/drizzlediva/` | DrizzleDiva source, tests and page builder (`scripts/build_page.py`) |
| `sources/mellowmuffle/` | MellowMuffle spec, decisions and browser tests |
| `sources/method/` | SourceSifter GitHub Catalogue page |
| `builder/` | The builder and every tool: build, rename, archive, new app, publish, backup, self-test, icon restore; the registry, icon list, install icons |
| `site/` | The published site. Authored: `scripts/` (design system, page generator, checks, tests; `ui-icons.json` there is generated), `content/` (generated pages' data), `robots.txt`. Generated and git-ignored: everything else |
| `docs/` | `PRIVACY.md`, `STATUS.md`, `CHANGELOG.md`, `BACKLOG.md`, `STAGE0-*.md` (baseline, rollback, owner steps), `UPDATE-HARNESS.md`, `ONTOLOGY-SIDECAR.md`; `rebuild/` (visual system ADR, app frame) |
| `converge/` | RepoRadar scripts, `reporadar-ledger.json`, app goals, and Playwright tests; `RADAR.md` (keeping RepoRadar current) |
| `.github/workflows/` | `deploy.yml` (build, test, deploy on `main`; PR CI is the preview), `health.yml` (weekly live check), `nightly-full.yml` (daily full suite), `codeql.yml`, `dependabot-automerge.yml`, `radar.yml` and `update.yml` (on-demand RepoRadar and full Omnevum update; no schedule, no issues) |
| `CONTRIBUTING.md` | How to propose a change: edit sources, run the build and self-test, no personal data |
| `SECURITY.md` | How to report a vulnerability or a privacy leak, and how the repository is kept safe |

## Work on it

Python 3.12 or newer; CI builds on Ubuntu. A fresh clone builds with nothing else. RepoRadar and scouting run on demand (`update.yml`, or `python converge/omnevum_update.py`). Browser tests need Playwright: `python -m pip install -r requirements.txt` then `python -m playwright install chromium`.

```bash
python builder/build.py                              # build site/ and run every gate
python builder/selftest.py                           # prove the build works and its guards bite
python builder/new_app.py <kind> <slug> "<Title>" --topic <topic> --blurb "<up to 20 words>"
python builder/rename.py "<page>" "<New Name>"       # rename or recolour a page, old links keep working
python builder/archive.py list                       # also: archive, restore, remove (remove needs --yes)
python builder/publish.py "message"                  # dry run; refuses --yes, use builder/ship.py to ship as a pull request
python builder/fetch_tabler.py                       # restore the icon set (only icons in use are stored)
python builder/backup.py                             # zip the repository plus local-only files
```

Privacy rules live in [docs/PRIVACY.md](docs/PRIVACY.md).

## What is not in this repository, on purpose

- Generated pages, the worker and the manifest: the build recreates them.
- Full icon packs: `python builder/fetch_tabler.py` downloads the pinned version.
- Any private list or secret for the privacy gates: the gates are pattern rules only (V-03).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Report a vulnerability or a privacy leak as [SECURITY.md](SECURITY.md) describes.

## Licence

Code and documents are MIT licensed (see `LICENSE`). Each app is MIT unless its `license` field in `builder/registry.json` says otherwise. Tabler Icons are MIT (`site/docs` carries the notice in the published site).
