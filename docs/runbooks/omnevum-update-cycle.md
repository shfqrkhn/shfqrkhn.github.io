# Omnevum update cycle

**When:** the owner or coordinator says **update Omnevum** (whole hub, one app, or a family of apps).  
**Authority:** procedure for **O-01**; do not restate rules here. Cite FRAMEWORK rule IDs when you decide.

| Need | Read |
| --- | --- |
| Rules and gates | `docs/FRAMEWORK.md`, `docs/PRIVACY.md` |
| What is live | `builder/registry.json`, `converge/app-goals.json` |
| Open defects and follow-ups | `docs/BACKLOG.md` |
| Resumption | `docs/STATUS.md` |
| RepoRadar protocol | `converge/RADAR.md` |
| Change workflow | `AGENTS.md` (cycle and lessons learned), `docs/HOWTO.md` |
| Rebuild staging | `docs/rebuild/PLAN.md` (shell, vault, per-app packages post-#30) |
| Spec shape | `specs/TEMPLATE.md`, or `docs/plans/<slug>-PLAN.md` for planned apps |
| Deploy and rollback | `docs/STAGE0-ROLLBACK.md` (D-04, D-03), **D-05** (installed auto-update) |
| Mechanical refresh | `python converge/omnevum_update.py` or workflow `update.yml` (reports only, O-02) |

## 1. Baseline

1. Read `docs/FRAMEWORK.md`, `builder/registry.json`, and `docs/BACKLOG.md`.
2. Run `python builder/build.py` and record gate outcomes (G-03, G-06).
3. Audit the built hub and every live page:
   - Quality: `check_pages.py`, `check_kit.py`, `check_design_slop.py`, `check_app_copy.py` (as wired).
   - Accessibility: `check_contrast.py`; axe-core in CI when present (P-12, section 7).
   - Performance and budgets: hub, app and site caps (P-11); note warns in the report.
   - Privacy: privacy and secrets gates (V-*).
   - Links and offline: hub catalog, worker table, sample offline open (`test_browser.py` / T-04).

4. **Content accuracy and sanitization (hub and every app in scope):** deep read of user-visible copy, embedded data and registry chrome. Check facts, dates, units and claims against public primary sources (R-04, R-05). Re-run sanitization rules (V-*, secrets gate, no personal data in pages or docs). Record findings in a **per-run table** (scope, file path, issue, severity, planned fix PR). Ship fixes in **per-app PRs** (M-03), not one mega branch.

5. **Content-level source survey (hub and every app in scope):** for each page, document vetted RepoRadar or upstream picks with **file-path evidence** (for example `sources/apps/<file>`, `builder/registry.json` id, or a method catalogue row). **No shipped app without at least one recorded pick** for the cycle; the hub gets the same treatment.

Fix nothing yet in this step beyond capture; capture FAIL, WARN and UNVERIFIED (G-06).

## 2. Refresh RepoRadar (inside and outside the catalogue)

Follow `converge/RADAR.md` and **O-03** to **O-06**, **O-10**, **O-11**. Step 2 is two passes: **re-mine what we already list**, then **search beyond it**.

### (a) Re-mine existing RepoRadar entries

- Read `sources/method/TECH-AINT-GH-Omni-Resource-Catalogue-v*.html` and matching ledger rows (`converge/reporadar-ledger.json`).
- For each entry in scope: is it still maintained, still the best fit, and **already used** on the hub or in an app? Flag unused rows worth adopting, and rows that need a version, licence or URL refresh.
- Drift from `radar_refresh.py` (archived upstream, renamed repo, stale pin) feeds this pass.

### (b) Search fresh, outside RepoRadar

- New FOSS projects, standards, public datasets, commercial product leaders (reference only, not runtime), and academic or expert primary resources that could serve the hub or an app.
- **Standing link collections (revisit every cycle):** large public GitHub-oriented feeds and lists, including Reddit communities such as r/CardPuter, r/M5Stack, r/OSINT, r/selfhosted, r/LocalLLaMA, and r/commandline; Show HN; Lobsters; and major awesome-lists. These are **seeds only**: each cycle also hunts for **additional high-signal sources** not already in RepoRadar, the ledger, or `converge/radar-queries.json`.
- **Public primary sources only** for claims (R-04, R-05); community feeds and scout output are leads, not proof.
- Run `python converge/radar_refresh.py`, `scout_cycle.py`, or the radar/scout steps of `python converge/omnevum_update.py` to gather leads; vet by hand. Link communities and indexes are configured in `converge/radar-queries.json` (`community_sources`, `feed_sources`, `github_index_sources`).

### Vetting, adopt and reject

Before a row is trusted or shipped:

- Licence (P-14), maintenance, measured size (P-11), CSP and privacy, no default network.
- Independently check each claim at its primary source; mark UNVERIFIED when you cannot (G-06).

**Adopt or update:** add vetted finds to RepoRadar (next catalogue release in `sources/method/`) and the ledger with disposition, date, reason and apps served. Keep licence text and pins beside vendored code (P-15).

**Reject:** record in `converge/reporadar-ledger.json` (O-05) with a **reject** disposition, reason and date. Re-evaluate only when evidence changed or the owner asks.

Reports stay in run summaries, PRs or `converge/receipts/` (git-ignored). Do not open issues (O-08).

## 3. Gap analysis

Against best-in-class for each in-scope app and the hub, and against `docs/rebuild/PLAN.md` for in-flight rebuild work:

- Missing or weak features versus the app goal row.
- Stale content (dates, versions, sources on the page).
- UX friction (P-17 grandma test, accessibility gaps).
- Cross-app synergy: shared engine and `site/scripts/ui.css` (B-03), not duplicate logic.

**Product bar (every live or rebuilt app):**

- **Shared minimal frame, own look:** platform floor only (obvious back to hub, update toast, factory reset, isolated demo plus tour, offline, square corners, `[hidden]`, WCAG 2.2 AA, privacy). Each app owns layout and navigation when KPIs beat the default frame; layout mismatches **warn** in `check_app_frame.py` / `check_kit.py` (`docs/rebuild/APP-FRAME.md`, AGENTS lesson 8).
- **Isolated demo:** demo entry, demo data namespace, and factory reset wired to `sources/engine/demo-mode.js` and its README; legacy pages may warn until their rebuild PR lands.
- **No required login or key:** no account, API key, or background network (P-07, P-10). User-started network only, with a terms warning before the first outbound call when an app uses the public internet.
- **One rebuild PR per app:** queue pending work into that app's single rebuild stream; no scattered legacy patches (AGENTS lesson 9).

When a new product rule ships (for example the no-login bar), sweep specs, plans, `docs/BACKLOG.md`, and open PRs for contradictions in the same pass (AGENTS lesson 11).

Respect **P-04** (no sprawl), **P-07** (offline, no accounts), **P-10** (no silent network).

### PC-only opportunities (optional)

Track desktop-only ideas **separately** from hub and app work: examples include agentic Blender workflows via MCP or local LLM stacks on a workstation. List them in the run summary or `docs/BACKLOG.md` under a **PC-only** heading. **Never** a requirement for shipped pages; do not vend into runtime or imply users need a PC-only toolchain to use an app.

## 4. Rank and converge

Score each candidate change on value, effort and risk against FRAMEWORK product rules (sections 3 to 7):

- Dedupe: one owner per capability (O-05, O-10).
- Reject sprawl, logins, third-party signalling, and network dependence without an owner act.
- **Do nothing** is valid; record why.

Use `converge/` scripts for triage; do not commit raw scout output.

## 5. Spec each update

Before code, add or update `specs/<slug>.md` (S-01), or extend `docs/plans/<slug>-PLAN.md` when the app is not yet in sources: AC ids, storage, offline, accessibility, budget, demo dataset, feature tour, factory reset, and frame hooks per the demo engine README.

Add failing-first tests per AC (T-01, T-02), including selftests for back-to-hub, update toast, factory reset, and demo entry when the rebuild stream touches an app (AGENTS lesson 8).

Keep per-app narrative out of `docs/rebuild/PLAN.md` and `docs/BACKLOG.md`; record defects and cross-app gaps only (AGENTS lesson 14).

## 6. Ship in small PRs

One concern per PR (M-03). Each PR:

- Full `build.py` and `selftest.py` (and Playwright when UI changes).
- PR template complete, including red-team (R-01, R-03).
- Open only; the **auto-merge routine** merges (W-05, M-03).

Production ships on merge to `main` (**D-01**). Installed PWAs pick up the release on the next cold launch (**D-05**).

## 7. Live smoke and failure

After deploy:

- Live smoke per **D-02** (`check_live.py`, proposed `test_live_smoke.py`).
- On failure: **D-03** redeploy by ref or revert PR (**D-04**, `docs/STAGE0-ROLLBACK.md`). Roll forward on `main` (M-07).

## 8. Record

Update in the same merge window when durable:

- Ledger rows and the next RepoRadar review date (O-05, `converge/RADAR.md` per-app section).
- `docs/CHANGELOG.md` for user-visible or rule-level changes.
- `docs/BACKLOG.md`: done, skipped with reason, or new defect.
- `docs/STATUS.md` only when resumption state changes (O-09).

Do not duplicate FRAMEWORK text in STATUS.

---

## Update cycle checklist (copy per run)

```markdown
### Omnevum update: <scope> — <date>

- [ ] 1 Baseline: FRAMEWORK, registry, BACKLOG read; `build.py` run; hub and apps audited (quality, axe if run, perf/budgets, privacy, links/offline); content accuracy and sanitization table; per-app source survey with paths (no app without picks)
- [ ] 2 RepoRadar: (a) re-mined existing catalogue for unused/stale rows; (b) fresh search outside RepoRadar (standing Reddit, Show HN, Lobsters, awesome-lists plus new high-signal sources); vetted adds and rejects in ledger with reasons
- [ ] 3 Gaps: features, stale content, UX friction, synergy; frame/demo/login/bar checked vs PLAN and AGENTS lessons 8 to 11; PC-only ideas noted separately if any (not in app scope)
- [ ] 4 Rank: value/effort/risk vs FRAMEWORK; deduped; sprawl/login/network rejects recorded
- [ ] 5 Specs: `specs/<slug>.md` plus demo tour where applicable; failing tests planned (T-01)
- [ ] 6 PRs: small branches opened; gates green; red-team in PR body; routine merge only
- [ ] 7 Live: smoke after deploy; rollback path rehearsed if failed (D-03/D-04)
- [ ] 8 Record: CHANGELOG, BACKLOG, STATUS if needed; next review date set

**Outcome summary:** (adopt / defer / reject counts; PR links; next review YYYY-MM-DD)
```