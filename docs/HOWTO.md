# How to

Recipes and reference for working on Omnevum. The rules live in `docs/FRAMEWORK.md` (cited by rule ID, such as M-01); this page only says how. If a recipe here disagrees with a rule, the rule wins: fix the recipe in the same PR.

## Where things live

```text
Repository (github.com/shfqrkhn/shfqrkhn.github.io): everything needed to rebuild, run and extend the project
  sources/apps/                        hand-built single-file apps, named <PREFIX>-<Name>-v<X.Y.Z>.html (a few keep older prefixes or no version)
  sources/method/                      the Prompt Clipboard, the Knowledge Distiller, the Resource Catalogue; one file each, `TECH-AINT-<Name>-v<X.Y.Z>.<ext>`, the latest version only (replace the old file when a new one arrives)
  docs/                                FRAMEWORK.md (rules), PRIVACY.md, STATUS.md (resumption), BACKLOG.md (open work), runbooks/, this note
  builder/                             the framework tools
    build.py                           THE command: validate, gate, build, check
    paths.py                           where everything lives (the one place a folder name is set)
    registry.json                      every hand-built page (one entry each), icons.json topics.json today_data.json
    icons/tabler/                      Tabler icons in use (MIT) and their name map; fetch_tabler.py restores them
    icons/phosphor/                    legacy app icons, kept only as a rollback map until no page uses them (P-14)
    app-starter.html  new_app.py       start a new single-file app, already registered
    archive.py                         move pages into or out of the hub Archive by name; or delete a page
    rename.py                          rename a page, give it a new accent colour, keep every old link working
    kit.css                            the shared design system as the apps copy it (generated from site/scripts/ui.css, git-ignored)
    sw.template.js                     the offline worker (the build fills in the page table)
    make_icons.py  pwa-icons/          render the install icons once from one drawing; the build copies them to /icons/
    selftest.py                        proves the framework works and its guards bite
    publish.py                         dry run only: build, test, list changes; shipping goes through a PR (M-01)
    backup.py                          zip the tracked files plus the local-only files; --verify checks a zip
    fetch_icons.py                     restore the full icon pack from the pinned npm package
  site/                                the published tree: authored scripts/, content/, robots.txt; build.py generates the rest (git-ignored)
  converge/                            review scripts, RADAR.md (file list); receipts/ and private-skip.txt stay local
  .github/workflows/                   deploy (build, test, Pages on main), health (weekly live check, run summary only), radar (on demand, O-02, O-08)
  history/                             local safety copies made by archive.py (git-ignored; git history is the real history)

Published site (the site/ folder, served at the site root)
  /                                    index.html (hub), today.json (daily content, loaded after first paint), 404.html, sw.js, manifest.webmanifest, icon.svg, robots.txt, sitemap.xml
  <kind>/index.html                    group page (generated)
  <kind>/<slug>/index.html             a page (single and generated) or a folder of files (bundle)
  content/<kind>/<slug>.json           data for generated pages (folders starting with _ are examples)
  scripts/                             ui.css, build_pages.py, new_page.py, check_*.py, test_*.py, personalize.js
  docs/                                FRAMEWORK.md (copy of this note), PRIVACY.md, ICONS-LICENSE.txt (generated from the icon pack's licence)
```

## Delivery forms

| Form | What it is | Registry fields | Hosting |
| --- | --- | --- | --- |
| `single` (default) | One self-contained HTML file in `sources/apps`. Highest version wins when the source has `-v*.html`. The version text must appear in the file. | `source` | Copied to `/<kind>/<slug>/index.html` |
| `bundle` | A folder of static files: assets, images, **WebAssembly**, a build output, or an app with its **own PWA**. `index.html` is the entry, must contain a home link `href="../../"` and carries a Content-Security-Policy. | `source` (folder), `version`, optional `wasm: true`, `pwa: true` | Whole folder copied; tree hash recorded. With `pwa: true` the page brings its own manifest and worker (scope = its folder) and the hub worker leaves it alone. For WebAssembly add `'wasm-unsafe-eval'` to the page's `script-src`. |
| `remote` | An app hosted elsewhere: a **full stack app with a backend**, or any live service. Listed on the hub as an external link, never copied. | `url` (https), `host`, `license`, optional `stack` | Anywhere: see below. The hub labels it as another site and opens it in a new tab with `noopener noreferrer`. |
| generated | A recipe, guide, game page, lesson or reference built from `content/<kind>/<slug>.json` by one template. | the JSON file | Rendered to `/<kind>/<slug>/index.html` |

**Add a new form** (a technology not invented yet): add one row to `FORMS` in `build.py`, handle it in the places that use `FORMS` in `build.py` (find and identify its content, write its files, list it), add a self-test case in `selftest.py`, and document it here. Nothing else changes.

GitHub Pages serves static files only and has published size and bandwidth limits: check the current limits before a large release (the limits were not rechecked on 2026-11-02). Pages cannot run server code, so any backend lives elsewhere (see the open source map above) and the page is `remote`, or a static front end that calls a backend the user starts.

## Free and open source map

Order of preference for every choice: (1) free and open source, self-hostable; (2) free and open source with a free hosted tier; (3) free but proprietary, only when nothing open exists, recorded as an exception in the registry (`license` and a short reason).

Starting points (verify current licences and terms at the time of use; this list is a map, not a promise):
- **Hosting static pages:** GitHub Pages today (free, not open source; as of 2026-11-02, recheck before relying on it). The site is plain static files with relative paths, so it moves to any static host (for example a Forgejo-based host such as Codeberg Pages, or self-hosted Caddy or nginx) by changing nothing but the address.
- **Backend for a `remote` app:** PocketBase (single binary with SQLite, MIT), Supabase (Apache-2.0, self-hostable), Appwrite (BSD-3-Clause), plain Deno or Node (MIT) services. Prefer a backend whose data the user can export.
- **WebAssembly:** Rust with wasm-bindgen (MIT or Apache-2.0), Emscripten (MIT), TinyGo, AssemblyScript (Apache-2.0), Pyodide for Python in the browser (MPL-2.0), SQLite compiled to WebAssembly (public domain) for a real database in a page.
- **Local-first data and sync:** IndexedDB and the Origin Private File System; CRDT libraries such as Yjs or Automerge (MIT) when several devices must agree.
- **Tooling:** Python standard library for every gate (no dependencies to rot); Playwright (Apache-2.0) for optional browser tests.
- **Fonts and icons:** system fonts and the inline icon set; if a font is needed, an SIL Open Font License one, embedded.

## Recipes

Every path ends the same way: run the build; it validates, gates and checks everything; then ship it as a PR (M-01).

**Make a new single-file app** (also tools, games, guides, recipes, courses, references):
1. `python builder/new_app.py <kind> <slug> "<Title>" --topic <topic> --blurb "<up to 20 words>"`
2. Open the new file in `sources/apps`. Build the app inside it. Keep the starter's pieces: strict CSP (recompute the script hash whenever you edit the inline script), the home link, the look control, validated storage, export, `textContent` for user data, the version meta.
3. Give it its own icon: a Tabler icon name in `icons.json` (P-14). Set `archived` or `license` in `registry.json` if needed (`lazy` and `wasm` are stored but not used).
4. Run the build. Fix what it reports.

**Make a simple content page** (a recipe, guide, board game page, lesson):
1. `python site/scripts/new_page.py <kind> <slug> "<Title>" --topic <topic>`
2. Edit `content/<kind>/<slug>.json`. Blocks: `list` (add `"check": true` for a tick list that remembers), `steps`, `text`, `table`. Check with `python site/scripts/build_pages.py --check`.
3. Run the build. The page, its tile, its group page and its offline cache appear.

**Make a bundle or WebAssembly page:** put the folder under `sources/apps/<slug>/` (or any absolute path), add a registry entry with `form: "bundle"`, a `version`, and `pwa: true` as needed (`wasm` unused). Make `index.html` link home with `href="../../"`. Run the build.

**List a full stack app:** add a registry entry with `form: "remote"`, `url`, `host`, `license`, `stack`. Nothing is copied.

**Give a page its icon:** set `map.json` `apps.<page-id>` to one Tabler outline slug (`python builder/fetch_tabler.py` restores files). Keep the same slug in `icons.json` via the registry `icon` key. The build emits favicon, PNG, and manifest per app (`docs/rebuild/APP-ICONS.md`, `builder/app_icons.py`). Inside a hand-built app use the same outline as `<svg class="tb" viewBox="0 0 24 24" aria-hidden="true">`. Never hand-draw an icon.

**Rename or recolour a page:** `python builder/rename.py "<page>" "<New Name>"` (add `--hue 0-359` for its accent colour, `--slug` to choose the address, `--tagline "<up to 40 characters>"` for the plain descriptor, `--file-stem <Stem>` to also rename the source file (and every `.md` and `.html` file under `sources/` that names it), `--old "<earlier spelling>"` to also rewrite the name inside the page, `--dry-run` to preview). It updates the registry, remembers the old name in `former_names` and the old address in `aliases` (the 404 page forwards old links, including addresses from before pages were grouped), rewrites the name in the page's visible text and safe attributes only (never scripts, styles, storage keys or file formats; occurrences left in scripts are listed for review), and rebuilds. Names follow rules N-01 to N-04. Page file names in `sources/apps` keep their old names until a deliberate move (the registry points at them).

**Back up:** GitHub is the primary copy of everything tracked, and its history is the project's history. `python builder/backup.py` also zips the tracked files plus the few local-only files (`converge/private-skip.txt`, `converge/receipts/`); keep that zip private and off this computer, and `--verify <zip>` rechecks it. Generated files are not stored: `python builder/build.py` rebuilds them and the deploy workflow does it on every push. The full icon pack is restored with `python builder/fetch_icons.py`. Make a backup after each release and test a restore once.

**Re-skin the whole site:** edit tokens in `site/scripts/ui.css` (colours per look, radius, spacing, type), run the build. The contrast gate re-checks every colour pair for every accent hue; the kit file for the apps (`builder/kit.css`) regenerates; the hub, group pages, generated pages and the 404 follow at once. Hand-built apps follow the kit through their kit block (see Design system reference); to push a token change into them, re-run the same copy step the owner or an assistant used (the kit block is delimited by `OMNEVUM KIT:BEGIN` and `OMNEVUM KIT:END`).

**Update an app:** edit the file, bump the version in the file name and in the version meta, run the build. The hash changes, so installed copies fetch the new version.

**Archive or restore a page** (move its icon to or from the Archive section at the bottom of the hub). Say "archive X" or "restore X" and run:
- `python builder/archive.py list` shows what is on the main hub and what is archived.
- `python builder/archive.py archive "MeepleMentor" goalguru` archives one or more pages.
- `python builder/archive.py restore "MeepleMentor"` brings it back.
One rule places every page, archived or not: its topic picks the section, then its kind, then its title. The Archive is grouped by topic in the same order as the main hub (and on each group page, archived pages sit in a collapsed Archive section). Nothing is remembered about where a page "used to be": restoring simply stops excluding it, so it returns to its correct place by itself. A page is named by its id, slug or title. It rebuilds and checks automatically (add `--no-build` to only change the registry). Addresses never change, installed copies keep working, and repeating a command is harmless. Under the hood it flips `"archived"` in `registry.json` (or in the page's `content/` file); you may also edit that flag by hand and run the build.

**Delete a page for good:** `python builder/archive.py remove "<page>" --yes`. It leaves the registry (or deletes its content file) and moves its source file from `sources/apps` into the git-ignored `history/` (git history keeps it too) so a mistake is recoverable. The next build and publish remove it from the site; its old address then shows the 404 page.

**Move a page to another kind:** change `kind` and add the old `kind/slug` to `aliases`; the 404 page forwards old links.

**Add a topic or kind** (owner decision only, P-02): topics: add to `topics.json`, a colour (`HUE`) and an icon (`TOPIC_IC`) in `build.py`, and `TOPICS` in `build_pages.py`. Kind: add to `KINDS` in `build.py` (name and icon), to `KINDS` in `new_app.py`, its `site/<kind>/` folder to `.gitignore`, and to the allowed lists in `build_pages.py`, `check_pages.py` and `check_registry` in `build.py`.

**Ship:** work on a branch, run the build and the self-test, push the branch and open a PR (M-01). `python builder/publish.py "Message"` stays as a dry run that builds, tests and lists the changes; never use its `--yes` push, because `main` accepts PRs only. Merging deploys (D-01). Generated files are never committed (git ignores them). Check the live site any time with `python site/scripts/check_live.py`.

**Self-test everything:** `python builder/selftest.py`.

**Commit identity (M-11):** in each clone run `git config user.name <github-user>` and `git config user.email <id>+<github-user>@users.noreply.github.com`.

**Update, rebrand, expand, scale (one minute each):**

| Goal | The one place |
|---|---|
| Update an app | Replace its file in `sources/apps` (new version in the name); build |
| Update a method document (Resource Catalogue, Prompt Clipboard, Knowledge Distiller) | Replace the file in `sources/method`, latest version only; build |
| Rename the whole project | `builder/brand.json` (name, pronunciation, blurbs); then replace the display name in `site/scripts/ui.css` header and docs by search; build |
| Rename or recolour one page | `python builder/rename.py` |
| Re-skin | Tokens in `site/scripts/ui.css` |
| Add an app, page, kind, topic | Section 8 recipes above; `registry.json`, `icons.json`, `topics.json` |
| Scale | Pages are grouped by kind; a page over 5 MB takes `"big": true` and downloads on a tap; the size targets (P-11) still apply |

**Fold a method document into the hub** (the Resource Catalogue is the example; it appears as SourceSifter): put the file in `sources/method`, add a registry entry whose `source` is `method/<glob>` with `"big": true` when it is large, copy the kit block from any app (`OMNEVUM KIT:BEGIN` to `END`) to the start of its `<style>`, set `data-app` on `<html>` and `:root[data-app]{--hue:N}`, add the icon-only home link (`id="back-to-hub"`, `href="../"` once, `aria-label` and `title` only; no words, so it works in every language), read and write `hub.prefs.v1` for the look, add the CSP meta, then recompute its hashes with `python builder/rename.py --repair-csp <file>` and check the script hash by hand when the page has a JSON data block. Its blurb stays one plain sentence.

**Hub layout rules:** a tile takes the colour of its topic (the page keeps its own accent inside); the Today card comes first, then the groups and the Archive; the build also writes `llms.txt`, `sitemap.xml`, and Open Graph and Twitter meta on the hub (`robots.txt` is in `site/`). Topic labels live in `topics.json`.

## Review tooling

- Run the executed checks first: `build.py` (all gates), `selftest.py`, `site/scripts/test_mobile.py`, `site/scripts/test_personalize.py`. They are free and decide most questions.
- For reading and coverage use the cheapest sufficient model: haiku agents, or Codex with the text passed in the prompt and low or medium effort (`codex exec -s read-only -c model_reasoning_effort="low"`). Keep a strong model for adversarial passes and for applying edits. Converge is the owner's convergence method (Omni section 8), run with the Prompt Clipboard blocks ConvergeOmni, ConvergeWork and ConvergeLibrary. Verify every reported defect by exact quote before acting; most reports from weaker models are false positives.
- The Converge tooling lives in `converge/` (`scan.py` (from the repo root, `--root .` covers the whole repository; it finds Omni under any folder), `omni_check.py`, `apply_edits.py`; receipts stay local and git-ignored because they list private file names). A receipt counts as a baseline only when its run ended ASSURED_CONVERGED (Omni 8.4).

## Design system reference

One file: `site/scripts/ui.css`. Tokens (`--bg --fg --mut --card --line --acc --on-acc`, spacing `--s1..--s6`, radius `--r`), four looks, shared components: `.ph` header, `.ib` round icon button, `.card`, `.tile` row (`.rows`), `.today` carousel with four `.nudge` pieces and `.tc` controls, `.fr` freshness label, `.chk` tick list, `.steps`, table, `.none` empty state, `.skip`. Hub and app icons use Tabler outline (`svg.tb`, `builder/icons/tabler/`, P-18). `icons.json` maps each page's icon key to an icon name; the build inlines only the icons used and ships the licence as `docs/ICONS-LICENSE.txt`. Motion is short and disabled for reduced-motion. Print hides controls. Forced-colours mode keeps borders.

**Core design language and individuality.** Every page shares the core: the same four looks stored under `hub.prefs.v1`, the same neutral palette tokens, system font at 16/1.5, a 16 px card radius with a 1 px border, round 44 px icon buttons, a 3 px accent focus ring, spacing in multiples of 4, Tabler line icons, and one page chrome (a round home button, the app's own icon and name, a spacer, then round icon buttons for Help, Look and the app's actions). Each page keeps its individuality through five things only: its name (funny, punny, alliterative), its accent hue (`hue` in the registry, applied by `<html data-app style="--hue:N">`; the hub tile uses the same hue), its icon, its signature components and layout, and one short playful line (six words at most) on its first screen. Everything else is shared, so a token change reaches every page. Apps carry the shared part as a kit block that is copied from `kit.css` by hand; `check_kit.py` verifies in the build that every block is current.

**Grandma test:** rule P-17.

### Personalization (visitor choices and owner rebrands)

- Visitor choices: the hub's Personalize button opens a dialog with an accent colour (each page keeps its own, or one colour for all) and a text size (small, default, large, larger). They are saved in `hub.prefs.v1` as `{schemaVersion, look, hue, size}`. Every single-file page loads `site/scripts/personalize.js` at the end of its head, so the choice applies before paint, offline, and across tabs.
- The build injects that script tag and adds `'self'` to the page's `script-src`; the sources stay untouched. Bundles are not touched.
- The script merges writes to `hub.prefs.v1`, so a page that saves only its own look never erases the hue or size. A page with no hue of its own simply falls back to its own accent when the choice is reset.
- Any hue is safe: the contrast gate proves every hue against all four looks.
- Owner rebrand: `rename.py` renames a page and its address (old ones forward), `--hue` sets its hue (hand-built pages also need it in the page), `--tagline` rewrites its descriptor, `--old` and `--scripts` carry old names, `--no-build` skips the build.
- Test: `site/scripts/test_personalize.py` (part of the self-test) sets the choices in the dialog, then checks every single-file page, the CSP, the merge and the reset.

### Applied practices

Survey (`converge/reporadar-ledger.json`): anti-slop rubric (`check_docs.py`), PR gates (M-01), plan strong, execute cheap (`AGENTS.md`). Tokens: `ui.css`.
