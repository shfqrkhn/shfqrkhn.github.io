# Privacy and sanitization

Nothing published from this repository may identify a person, carry credentials, or preserve private working material.

## Never commit

Private source files, personal data, employment details, private filenames, logs, receipts, personal backups, or any private handover (not even a summary). Do not state where non-public content came from in public notes.

## Allowed in public material

Historical quotes with attribution, copyright lines a licence requires, and public organisations, products, places, plus repository addresses (`owner/repo` and their links) in RepoRadar. Sample data uses neutral labels ("Person A"). Pages are for any visitor; no personal branding in chrome or docs.

## Pattern gate and private name list

Pattern rules always run. A separate private name list (real people who must never appear) is loaded in memory from the repository secret `PRIVACY_NAMES` in CI, or from the git-ignored local file `builder/privacy_names.txt` when you build offline. The list is never committed and matches are reported without echoing the name. Fork pull requests without secrets skip the name pass with a warning; pushes to `main` and in-repo pull requests use the secret.

| Tool | Checks |
| --- | --- |
| `site/scripts/check_privacy.py` | Pattern rules (emails, phones, government ids, street and postal addresses, keys, local paths (`/home/*`, `/Users/*`, `C:\Users\*`), credit lines naming a person, handles and social profile URLs, copyright name marks, coordinates in notes, workplace keywords, handover phrases, forbidden backup paths in prose) plus the private name list when available |
| `site/scripts/check_secrets.py` | Forbidden tracked paths (receipts, `private-skip.txt`, `.env`, keys, certs, maps, handover files), sensitive URL query fields, connection URIs with credentials, and env-style secret assignments |
| Gitleaks (CI and optional pre-commit) | Token and key shapes (`.gitleaks.toml`): working tree, full history on `main`, PR commit range |
| TruffleHog (CI) | Verified live secrets in git history (`--only-verified --fail`) |

The privacy gate scans authored sources, nested data blocks, registry and root docs, and built `site/`. Policy docs may mention "private handover" only to forbid it; live handover content must not appear.

## If you suspect a leak

Stop. Do not open or merge a pull request that would publish it. Report through the repository **Security** tab. Do not rewrite history, force-push, or delete the repository or a branch on your own; the owner chooses remediation.

## When you add or change material

Use neutral fixtures; cite by title and organisation. Run `python builder/build.py`. If a licence must name a person, add the exact line to `site/scripts/privacy-allow.json`.