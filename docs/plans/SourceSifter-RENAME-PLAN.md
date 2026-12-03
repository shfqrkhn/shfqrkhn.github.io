# SourceSifter pure rename (RepoRadar scope only)

**Owner:** this module (#10 refresh agent). **Do not merge #56.** Use `origin/cursor/batch-b-sourcesifter-rename-2643` only to grep paths that mention the old names.

## When to open the PR

After **`main` contains #10** (v4.5.1 catalogue), **#54** (vendor pins under `sources/reporadar/`), and **#50** (`docs/rebuild/names.md` row 41). Base branch: current `main`. One PR, **rename only**, no catalogue content or ledger edits.

Approved row (#50): `repo-radar` → **`sourcesifter-github-catalogue`** | **SourceSifter GitHub Catalogue** | alias `references/reporadar-github`.

## In scope (pure rename)

| Area | Action |
| --- | --- |
| Registry | `builder/rename.py repo-radar "SourceSifter GitHub Catalogue"` with `--slug sourcesifter-github-catalogue`, `--tagline` unchanged, `--old "RepoRadar GitHub Catalogue"` `--old "RepoRadar"` (display only; use `--scripts` only where safe). Set `id` to `sourcesifter-github-catalogue`, `icon` per Tabler map, `aliases: ["references/reporadar-github"]`, `former_names` includes RepoRadar titles. |
| Source file | Rename **v4.5.1** stem via `rename.py --file-stem` (keep `TECH-AINT-GH-…-v4.5.1.html`, not #56’s 4.4.8 file). Update `source` glob in registry. |
| URL | Built path `/references/sourcesifter-github-catalogue/`. Old path via **registry `aliases`** → `404.html` forward (existing builder rule). |
| Hub chrome | Title, tagline, icon key (`sourcesifter` / QR icon from #56 reference if already on main). |
| Storage | `sources/rebuild/storage-map.json`: map `ghOmniTheme` → `sourcesifter-github-catalogue`. **Keep key name `ghOmniTheme`** in the page (rename.py must not rewrite storage keys without migration). Add one-time read in catalogue: if legacy vault namespace or orphaned prefs exist under old app id, copy forward (mirror vault migration pattern in `reset.js` / storage-map gate). |
| Vendor folder | After #54: rename `sources/reporadar/` → `sources/sourcesifter/` and fix docs/locks paths (no binary churn). |
| Docs inventory | `docs/FRAMEWORK.md` generated table row, `docs/stage0-inventory.json`, `docs/HOWTO.md`, `converge/app-goals.json` id/title, `builder/sprawl-baseline.json`, `builder/icons.json` + Tabler `map.json`, tests that hardcode `reporadar-github`. |
| Converge **names only** | File renames as in #56 **only where** they are string/path renames with no logic change (e.g. `reporadar-ledger.json` → `sourcesifter-ledger.json` **only if** FRAMEWORK O-05 already expects dual name; otherwise keep ledger filename and add alias doc). Prefer `rename.py` + mechanical `rg` over cherry-picking #56 merges. |

## Explicitly out of scope (later PRs)

- **#56 content:** `converge/sourcesifter_reddit.py`, `sourcesifter-queries.json`, ledger row changes, catalogue JSON data, Reddit-driven discoveries, workflow renames beyond path strings.
- **Frame wiring** (#49 / frame-prep branch): separate stack after frame CSP for big apps.
- **Hub-wide Batch B** renames (other apps in `names.md`).

## Config readers to sweep (grep after edit)

1. `builder/registry.json` + `build.py` (aliases, `data-omnevum-app`)
2. `sources/rebuild/storage-map.json` + `site/scripts/check_storage_map.py`
3. `converge/resource-map.json` + `v23_check.py` (ledger id strings)
4. `converge/app-goals.json`, `converge/RADAR.md` / future `SOURCESIFTER.md`
5. `.github/workflows/radar.yml`, `update.yml` (script paths only if renamed)
6. `site/scripts/test_browser.py` (precache `reporadar-github`)
7. `sources/reporadar/*` or vendor README cross-refs

## Acceptance criteria

- **AC-1:** `python3 builder/build.py` and `python3 builder/selftest.py` green (Playwright optional).
- **AC-2:** `GET /references/reporadar-github/` forwards to new slug (or serves equivalent forward from `404.html` map).
- **AC-3:** Existing `localStorage.ghOmniTheme` still loads theme after upgrade (storage-map + optional in-page migration).
- **AC-4:** Hub card shows **SourceSifter GitHub Catalogue**; in-app brand strings match (no “RepoRadar” in chrome).
- **AC-5:** Diff contains **no** changes to `omniData` repository records, trial counts, or ledger matrix bodies.

## Reddit / `sourcesifter_reddit.py` (#56 reference)

**Separate content PR** if adopted.

| Check | #56 reference behaviour |
| --- | --- |
| Runtime vs build | Only called from `converge/sourcesifter_refresh.py` (CLI). **Not** shipped in the static site. |
| Required secrets | **No** `GITHUB_TOKEN` or Reddit API key required. Optional `GITHUB_TOKEN` for GitHub search rate limit only. |
| Reddit | Public `/r/{sub}/new.json` or `.rss`, custom `User-Agent`, 1.5 MB cap, **repo URLs only** in output (no post titles/bodies/usernames). |
| Terms | Read-only discovery; manual/CI run; no automated posting; respect Reddit rate limits and [API terms](https://www.redditinc.com/policies/data-api-terms). |

Current `main` already has `converge/radar_reddit.py` with the same shape; a rename PR may **rename files** (`sourcesifter_reddit.py`) without changing fetch logic.

## Execution sketch (single commit series)

```bash
# On fresh main after #10 + #54 + #50
python3 builder/rename.py repo-radar "SourceSifter GitHub Catalogue" \
  --slug sourcesifter-github-catalogue \
  --tagline "GitHub projects for AI builders" \
  --old "RepoRadar GitHub Catalogue" \
  --file-stem AINT-GH-SourceSifter   # yields method/TECH-AINT-GH-SourceSifter-v*.html; keep v4.5.1 blob
# Then: storage-map, icon id, converge/doc grep, vendor directory rename, build + selftest
```

## Rollback

Revert the PR; aliases on a follow-up release can keep the forward if needed for bookmarks.