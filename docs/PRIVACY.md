# Privacy and sanitization

Nothing published from this repository may identify a person, carry credentials, or preserve private working material.

## Never commit

Private source files, personal data, employment details, private filenames, logs, receipts, personal backups, or any private handover (not even a summary). Do not state where non-public content came from in public notes.

## Allowed in public material

Historical quotes with attribution, copyright lines a licence requires, and public organisations, products, places, plus repository addresses (`owner/repo` and their links) in RepoRadar. Sample data uses neutral labels ("Person A"). Pages are for any visitor; no personal branding in chrome or docs.

## Pattern gate (no private list)

Enforcement is **pattern rules only**, in CI and locally, with no repository secret and no committed name list.

| Tool | Checks |
| --- | --- |
| `site/scripts/check_privacy.py` | Emails, phones, government ids, street and postal addresses, keys, local paths (`/home/*`, `/Users/*`, `C:\Users\*`), credit lines naming a person, handles and social profile URLs (except allowed repo noreply addresses), workplace keywords, handover phrases, forbidden backup paths in prose |
| `site/scripts/check_secrets.py` | Forbidden tracked paths (receipts, `.env`, keys, certs, maps, handover files), sensitive URL query fields, connection URIs with credentials, and env-style secret assignments |
| Gitleaks (CI and optional pre-commit) | Token and key shapes (`.gitleaks.toml`): working tree, full history on `main`, PR commit range |
| TruffleHog (CI) | Verified live secrets in git history (`--only-verified --fail`) |

The privacy gate scans authored sources, nested data blocks, registry and root docs, and built `site/`. Policy docs may mention "private handover" only to forbid it; live handover content must not appear.

## If you suspect a leak

Stop. Do not open or merge a pull request that would publish it. Report through the repository **Security** tab. Do not rewrite history, force-push, or delete the repository or a branch on your own; the owner chooses remediation.

## When you add or change material

Use neutral fixtures; cite by title and organisation. Run `python builder/build.py`. If a licence must name a person, add the exact line to `site/scripts/privacy-allow.json`.