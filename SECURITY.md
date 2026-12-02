# Security

## Reporting a problem

Please report a vulnerability or a privacy leak privately: open the repository's **Security** tab and choose **Report a vulnerability**. This is the only contact; the repository takes no issues.

Include the page or file, what you saw, and how to reproduce it. A leak of personal information in any page or document counts, and is treated as a vulnerability.

Agents follow rule V-07 in `docs/PRIVACY.md`: stop, publish nothing, report privately, and leave remediation to the owner.

## What is covered

The live site (https://shfqrkhn.github.io) and the `main` branch. Every page is a static file; nothing runs on a server and no page sends your data anywhere on its own. The page-quality gate blocks external scripts, styles, images, media, fonts, frames, objects, forms, `<base>` tags, other-site `<link>` tags, meta refresh redirects and link pings (ordinary links to other sites stay allowed); four apps that use an AI or data service (YapYard, StashSensei, and the archived but still served AgendaAnchor and FixtureFortune) list its hosts in their Content Security Policy and can contact only those (YapYard also local addresses, for a model on the user's own machine; FlexxFiles allows its own site only), and each app pins its inline scripts with a Content Security Policy (styles may be inline).

## How it is kept safe

- Workflow, pinning and repository settings rules: X-01 to X-05 in `docs/FRAMEWORK.md`. Dependabot policy: M-06.
- `main` accepts changes only through pull requests with passing `secrets` and `build` checks, and blocks force-pushes and deletion.
- The privacy and sanitization gates (`builder/build.py`) run on every build and in CI; see `docs/PRIVACY.md`. CI also runs gitleaks (`.gitleaks.toml`). All checks are pattern-based (V-03).
- Known trade-off: the shared look script (`personalize.js`, first-party and checked) runs from the site's own origin, so each app's `script-src` also allows `'self'`.
