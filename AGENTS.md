# Agent guide

Instructions for AI coding agents (and people) working in this repository. Read `docs/FRAMEWORK.md` for the full rules; this page is the short version.

## What this is

A static, offline-first site of small apps, built from sources by `builder/build.py` and deployed by GitHub Actions. Sources live in `sources/`, the builder in `builder/`, the published tree in `site/`. Generated files in `site/` are git-ignored: never edit them, never commit them.

## Commands (Python 3.12+, any OS; CI builds on Ubuntu)

```bash
python builder/build.py        # validate, build site/, run every gate; must pass
python builder/selftest.py     # must pass (31 checks; 28 without Playwright)
python builder/ship.py "message" --yes   # PR only; --auto for trusted authors
python builder/publish.py "message" --yes   # legacy push; prefer ship.py on main
```

## Sanitization (always)

Full wording: `docs/PRIVACY.md`. Summary:

1. **Never commit** private sources, personal data, employment details, private filenames, logs, receipts, the private name list, backups, or any private handover (no summary). No private provenance in public notes.
2. **Public tree only:** no identifying names, contacts, handles (beyond allowed repo URLs), credentials, private paths, or work records, except allowed quotes, licence credits, and public org or product references.
3. **Privacy gates:** patterns always; private names from `PRIVACY_NAMES` in CI or git-ignored `builder/privacy_names.txt` locally (`check_privacy.py`, `check_secrets.py`, gitleaks).
4. **Gate scope:** authored sources, nested data blocks, registry and root docs, and built `site/` (see `builder/build.py`).
5. **Content:** public sources only, cited by organisation and title, original wording; no fabricated quotes.
6. **URLs and previews:** no private prompts, scores, keys or budgets in links; no secrets in preview deploys; no private data in shared caches.
7. **Branding:** pages are generic; no personal or owner branding.
8. **Suspected leak:** stop; do not merge a PR that would publish it; report via `SECURITY.md`. Never rewrite history, force-push, or delete the repo or a branch on your own.

PR CI is the preview. Trim docs to budget; never raise thresholds. Protected paths: `review_protected_paths.py` and owner notice.

## Rules that always apply

1. **Edit sources, not output.** Apps are `sources/apps/*.html`; page names, addresses, colours and archive state are `builder/registry.json`. Use `builder/rename.py` and `builder/archive.py` instead of editing the registry by hand.
2. **Content Security Policy.** Each app pins its inline scripts by sha256, computed after converting CRLF to LF (new apps from the starter pin their styles too). After editing inline code, repair the hashes with `python builder/rename.py --repair-csp <file>`; the page-quality gate fails otherwise. Study readers hold one marker line instead of the shared program in `sources/engine/`; the build inlines it and computes their pin.
3. **House style.** One shared design system (`site/scripts/ui.css` and, when wired, `site/scripts/rebuild/tokens.css`), mobile first, accessible, no external requests, no emoji, no em or en dashes in chrome text and documents (quotes, data and flag glyphs are exempt), plain words, icons first, high signal (each fact once, fewest words; `site/scripts/check_docs.py` enforces it for documents). Visual anti-slop: `docs/ANTI-SLOP-DESIGN.md` and `site/scripts/check_design_slop.py`. Page names are `<Pun> <Subject>` with a plain tagline.
4. **App names (owner rule).** Alliterative CamelCase pun (`NoodleNudge`). Owner shortlist after clash checks. Gate: `check_naming.py`.
5. **Free and open source first.** Prefer open licences and open tools; name anything else.
6. **Check before you claim.** Run the build and the self-test; report what ran and what did not. Verify claims from other models by exact quote against the file.
7. **Commit with the GitHub noreply address, never a personal email.** In this clone: `git config user.name <github-user>` and `git config user.email <id>+<github-user>@users.noreply.github.com`; commit messages and history are public.
8. **History is git.** No rewrite or force-push on `main`; merge `origin/main` and push.

## GitHub repository

1. **Pull requests.** Squash only; merge and rebase merges are rejected.
2. **Actions token.** Default `GITHUB_TOKEN` is read-only; declare `permissions` in every workflow (`deploy.yml` is the model).
3. **Branches.** Merged head branches are deleted; do not rely on them on the remote.
4. **Tabs.** Wiki and Projects off; docs live in the tree.

## Doing the work cheaply

Run scripts first (they are free). Use the cheapest model that is sufficient for reading and first-pass review, a stronger one for adversarial review and for applying edits. Plan with the strong model, execute with the cheap one, and have the strong one check the result. `docs/FRAMEWORK.md` has the review workflow; `converge/` has the scripts.

## Where to look

- `docs/FRAMEWORK.md`: rules, how-tos, lessons learned, change log.
- `docs/PRIVACY.md`: sanitization and privacy gates.
- `sources/method/`: Prompt Clipboard, Knowledge Distiller, Resource Catalogue (hub page RepoRadar). Rebrand: `builder/brand.json`. Suspected PII anywhere: stop and report; remediation is the owner's act.
- `README.md`, `CONTRIBUTING.md`, `SECURITY.md`.
- `converge/RADAR.md`: keeping RepoRadar current.
- `docs/BACKLOG.md`, `sources/humhaven/`.
- `.github/workflows/`: deploy, health, radar, preview, secret scan.