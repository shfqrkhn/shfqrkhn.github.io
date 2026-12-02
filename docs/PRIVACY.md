# Privacy and sanitization

Nothing published from this repository may identify a person, carry credentials, or preserve private working material. This page is the one home of rules V-01 to V-08; `docs/FRAMEWORK.md` holds every other rule, including sourcing (R-05) and commit identity (M-11).

## Rules

| ID | Rule | Enforced by |
| --- | --- | --- |
| V-01 | Never commit private source files, personal data, employment details, private filenames, logs, receipts, private name lists, personal backups, or any private handover, not even a summary or paraphrase. Public notes never say where non-public material came from. | `check_secrets.py`, `check_privacy.py` |
| V-02 | Source, history, fixtures, output and diagnostics hold no identifying names, addresses, contacts or handles beyond the approved repository addresses, and no credentials, private paths or work records. Allowed: attributed quotes, copyright credits a licence requires, and public organisation, product and place names. SourceSifter may show public `owner/repo` addresses. Sample data uses neutral labels ("Person A"). | `check_privacy.py` |
| V-03 | Pattern rules always run. **Optional:** a private name list loads in memory from the `PRIVACY_NAMES` Actions secret in CI, or git-ignored `builder/privacy_names.txt` locally; never committed and matches are not echoed. When unset, pattern gates still run and CI logs a warn-only summary notice; no fail, no backlog item. Fork PRs without secrets skip the name pass with a warning. | `check_privacy.py`, `check_secrets.py`, gitleaks |
| V-04 | The gates cover authored and built material: sources, nested data blocks, registry, root docs, workflows, and the built `site/` output. | `build.py` (sources and output) |
| V-05 | No private records, prompts, scores, keys or budgets in URLs or previews. Never cache private data in a shared cache. | `check_secrets.py` (URL fields); manual |
| V-06 | Sanitize to the maximum: scan every ref, the published site, file metadata and CI logs for secrets and personal data. Never print a found secret; report only its type and location. Unscanned history is not clean and is never fixed by a rewrite (M-07). | gitleaks, `check_secrets.py`; full-history and TruffleHog scans |
| V-07 | If a leak is suspected, even only in history, the site or logs: stop, merge nothing that would publish it, and report through the repository Security tab and to the owner. The owner chooses the remediation (rotate or revoke first). | manual; W-01 |
| V-08 | Squash subject and neutral body on `main`. PR: warn branch commits; fail leaking title/body. `main` push: fail bad trailers or non-noreply email. Older `main` grandfathered. | `check_commit_privacy.py` in deploy `secrets` |

## Allowed in public material

Historical quotes with attribution, copyright lines a licence requires, and public organisations, products, places, plus repository addresses (`owner/repo` and their links) in SourceSifter. Sample data uses neutral labels ("Person A"). Pages are for any visitor; no personal branding in chrome or docs.

## Gate tools

Optional private name list: V-03. Fork PRs without `PRIVACY_NAMES` skip the name pass (warn only).

| Tool | Checks |
| --- | --- |
| `site/scripts/check_privacy.py` | PII patterns (contact, ids, paths, handles, workplace, handover phrases) plus optional name list |
| `site/scripts/check_commit_privacy.py` | PR: warn branch commits; fail title/body. `main` push: fail message, trailers, non-noreply email |
| `site/scripts/check_secrets.py` | Forbidden paths, sensitive URL queries, connection URIs with credentials, env-style secret lines |
| Gitleaks (CI, optional pre-commit) | `.gitleaks.toml` on working tree; full history on `main` push; PR commit range on pull requests (deploy summary) |
| TruffleHog (CI) | Verified secrets in checkout (`--only-verified`); unverified not gated |

Policy docs may mention "private handover" only to forbid it; live handover content must not appear.

## When you add or change material

Use neutral fixtures. Run `python builder/build.py`. If a licence must name a person, add the exact line to `site/scripts/privacy-allow.json`.
