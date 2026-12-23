# Update harness (agents and operators)

Autonomous agents use this harness to see **what content can go stale**, **where it lives**, and **how to ship** without rereading the whole repository.

## Files

| File | Role |
| --- | --- |
| `converge/update-manifest.json` | Machine-readable cadence, paths, tests, per-surface checklists |
| `builder/update_harness.py` | CLI: `list`, `status`, `checklist`, `validate` |
| `builder/registry.json` | Canonical 40 app ids, archive flags, source globs |
| `docs/STATUS.md` / `docs/BACKLOG.md` | Standing gaps, disclosures, skip-on-purpose rules |

Platform-wide refresh (RepoRadar, build gates) remains `python converge/omnevum_update.py` — see `converge/RADAR.md`.

## CLI

From the repository root:

```text
python builder/update_harness.py list
python builder/update_harness.py status
python builder/update_harness.py checklist <id|all>
python builder/update_harness.py validate <id|all>
```

- **list** — cadence, primary data paths, archived flag, step/test counts.
- **status** — reads embedded `dataVersion`, `date`, `catalogue-version`, or ledger `generated` when present.
- **checklist** — markdown steps: surface-specific work, then standard build/ship gates.
- **validate** — cheap checks only (paths exist, expected meta markers, test files listed).

Targets accept manifest `id`, registry `id`, or `all`.

## Cadence meanings

| Cadence | Intent |
| --- | --- |
| monthly | External catalogues or APIs drift quickly (e.g. model providers, hub Today) |
| quarterly | Hand-curated catalogues, calendars, planning prices, FOSS ledger |
| as-needed | Editorial guides, templates, exercises, or policy lists when facts change |
| rare | Static study readers or defaults; change only for corrections or exam updates |
| never | No bundled catalogue, archived apps, or pure tools/user-data-only |

Archived apps (seven since 2026-12-18) stay in the manifest with `cadence: never` so agents do not schedule routine work on them.

## Agent workflow

1. Run `list` and `status` to choose due surfaces (compare dates to today and owner schedule).
2. Run `checklist <id>` for the surface you will edit.
3. Edit **sources** under `sources/apps/` or `sources/method/` (or `builder/today_data.json`, `converge/reporadar-ledger.json` for platform rows).
4. Bump embedded version markers (`dataVersion`, `date`, or catalogue meta) in the same commit.
5. `python builder/build.py` — CSP and style hashes are recomputed when inline blocks change.
6. Run tests named in the checklist; full confidence: `python builder/selftest.py`.
7. Ship with `python builder/ship.py "message"` on a feature branch (`--yes` to open PR).

## Honest limits

- **MellowMuffle** station lists are mostly live from Radio Browser; routine updates are **EXCLUDED_HOSTS** and tag policy, not a frozen station dump.
- **BatteryBingo** is **archived**; its Steam catalogue is a 2026-10 snapshot unless the app is revived.
- **KD courses** share one engine; content updates are rare factual fixes, not quarterly refreshes.
- **validate** does not run Playwright, scan licences, or call GitHub — use converge tests and radar for that.