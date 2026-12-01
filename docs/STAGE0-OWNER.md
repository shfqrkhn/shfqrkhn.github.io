# Stage 0 owner checklist

Manual steps the repository cannot do by itself. Complete these before enabling preview deploys or auto-merge rules.

## 0. Production setup (new clone or new account)

1. Settings > Pages > Source: GitHub Actions.
2. Settings > Actions: allow actions and reusable workflows.
3. Optional repository secret `PRIVACY_NAMES`: one private name per line. Without it the privacy gate runs pattern checks only.
4. Secret scanning and push protection: on.
5. Branch protection on `main`: optional; the owner's choice.
6. Locally, put private names in `builder/privacy_names.txt` (git-ignored) before you build.

## 1. Preview GitHub Pages origin (separate org or account)

Production stays at https://shfqrkhn.github.io/. Preview must use a **different** GitHub account or organization so browser storage and the service worker scope do not overlap with production.

**Owner creates:**

1. A new organization (name TBD) or dedicated GitHub account for preview only.
2. A repository for Pages, typically `<preview-org>/<preview-org>.github.io` (user/org site) or a project repo with Pages enabled on `gh-pages`.
3. Pages enabled on that repo (GitHub Actions or branch source, per your hosting choice).

**Owner configures in the production repo** (`shfqrkhn/shfqrkhn.github.io`):

| Setting | Type | Purpose |
| --- | --- | --- |
| `PREVIEW_PAGES_ENABLED` | Repository variable | Set to `true` only when preview is ready. Default unset or `false` keeps the workflow idle. |
| `PREVIEW_PAGES_REPO` | Repository variable | Full name `owner/repo` of the preview Pages repository. |
| `PREVIEW_DEPLOY_TOKEN` | Repository secret | Fine-grained PAT or classic token with `contents: write` on the preview repo only. Not used on production deploy. |

**Do not** set `PRIVACY_NAMES` on preview workflow runs. Pattern-only privacy checks are enough; preview builds must not receive production private name lists.

**Workflow:** `.github/workflows/preview-pages.yml` runs on `workflow_dispatch` and on pushes to `preview/*` branches when enabled. It builds the checked-out ref, runs gates and self-test, then pushes the `site/` tree to the preview repo.

After first deploy, verify on the preview origin: relative routes, manifest `id` and `scope`, worker scope `/`, CSP, and asset paths. Use synthetic data in apps; no secrets in the preview tree.

## 2. Production deploy authority (unchanged)

`.github/workflows/deploy.yml`:

- Pull requests: build and test only, never deploy.
- `main` push: build, test, deploy to production Pages.

Preview and production use different credentials and repositories.

## 3. Merge and CI policy (recommended rulesets)

The repo does not auto-enable merge rules. Suggested classification for GitHub rulesets or branch protection:

| Risk | Paths (examples) | Merge policy |
| --- | --- | --- |
| Low | `docs/STAGE0-*`, typos in `README.md`, Dependabot security patches that pass CI | Owner may allow auto-merge when all checks pass |
| Medium | `sources/method/`, `converge/`, registry copy edits via `rename.py` / `archive.py` | One human review |
| High | `sources/apps/`, `builder/build.py`, `builder/registry.json`, `.github/workflows/`, worker template | Owner approval required |

Optional label: `risk-high` on pull requests that touch high-risk paths (manual or future bot). No force-push on `main`. No settings changes without the owner.

## 4. Secrets inventory

| Secret | Used by | Production | Preview |
| --- | --- | --- | --- |
| `PRIVACY_NAMES` | `deploy.yml` | Optional | Must not be set |
| `GITHUB_TOKEN` | Actions | Pages deploy | N/A |
| `PREVIEW_DEPLOY_TOKEN` | `preview-pages.yml` | N/A | Required when preview enabled |

## 5. Baseline upkeep

When storage keys, routes, or worker naming change on purpose:

```bash
python3 builder/build.py
python3 builder/stage0_inventory.py
```

Update `docs/STAGE0-BASELINE.md` commit table if `main` moves for a new baseline.