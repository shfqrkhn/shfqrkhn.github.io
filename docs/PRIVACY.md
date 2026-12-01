# Privacy and sanitization

Nothing published from this repository may identify a person, carry credentials, or preserve private working material. The rules here are the public wording; they apply to agents and to people.

## Never commit

Private source files, personal data, employment details, private filenames, logs, receipts, the private name list, personal backups, or any private handover (not even a summary). Do not state where non-public content came from in public notes.

## Allowed in public material

Historical quotes with attribution, copyright lines a licence requires, and public organisations, products, places, plus repository addresses (`owner/repo` and their links) in RepoRadar. Sample data uses neutral labels ("Person A"). Pages are for any visitor; no personal or owner branding in chrome or docs.

## Public content rules

Sources must be public facts you checked independently, cited by organisation and title, in original wording, with locally created assets. Do not fabricate citations or quotes.

URLs must not carry private prompts, scores, keys or budgets. Previews must not expose secrets or private working notes. Do not store private data in shared caches.

## What the privacy gate checks

`site/scripts/check_privacy.py` scans file bodies (including nested JSON, HTML data blocks and generated pages) for emails, phones, government ids, keys, local paths, credit lines and private-list names.

`site/scripts/check_secrets.py` blocks forbidden tracked paths (name list, receipts, handover filenames) and URLs with sensitive query fields.

| Run | Where | Private name list |
| --- | --- | --- |
| Build | sources, docs, method, humhaven, nesteggninja, staged root files, `site/content`, built `site/` | yes when `builder/privacy_names.txt` exists |
| CI on `main` and PRs | same | yes when secret `PRIVACY_NAMES` is set in deploy |
| Preview deploy | same build gates | **no** (patterns only; not equivalent to production) |
| Local without the list | same | patterns only |

A pattern-only pass is **not** proof that the private list ran. CI logs hide match text when `CI` is set.

The list stays in `builder/privacy_names.txt` locally or in the `PRIVACY_NAMES` secret only; never commit it. Preview workflow must not receive `PRIVACY_NAMES` (see `docs/STAGE0-OWNER.md`).

## If you suspect a leak

Stop. Do not open or merge a pull request that would publish it. Report through the repository **Security** tab. Do not rewrite history, force-push, or delete the repository or a branch on your own; the owner chooses remediation.

## When you add or change material

Use neutral fixtures; cite by title and organisation. Run `python builder/build.py` (all gates). If a licence must name a person, add the exact line to `site/scripts/privacy-allow.json`.