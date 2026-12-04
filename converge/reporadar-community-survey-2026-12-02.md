# Community survey log (held intake)

Date: 2026-12-02. Sources: `converge/radar-queries.json` community_sources (r/BestGitHubRepos, r/coolgithubprojects, r/IMadeThis, r/sideprojects). Reddit feeds were fetched read-only (post URLs only; no titles or usernames stored).

| Subreddit | GitHub links seen | New vs ledger (before run) |
| --- | ---: | ---: |
| BestGitHubRepos | 49 | 44 |
| coolgithubprojects | 45 | 43 |
| IMadeThis | 0 | 0 |
| sideprojects | 0 | 0 |

Eighty-seven unique new repositories were vetted via the GitHub API (default-branch pin and licence at write time), deduplicated against existing ledger rows, and appended with disposition and reason. Seven leads were marked `unavailable` when the API returned 404 or no commit pin. **Two of four community feeds returned no GitHub links** (r/IMadeThis and r/sideprojects; table above).

Ledger totals on held intake after survey work (before BlipBridge batch): **87** Reddit-vetted rows, **476** coordinator bulk rows (parts 1–2), **121** plan-gap rows, **19** hardware-companion rows; scope counts **29499** low-fit rejects and **94** harvest 404s without per-repo lines. Reference rows `mjmirza/app-store-compliance` (store rules) and `dottxt-ai/provider-routing` (provider routing) are on the held ledger with fresh pins.

Bulk pass (parts 1 and 2, 476 rows from coordinator tables): `python3 converge/community_survey_intake.py`. Source tables: `converge/community_survey_part{1,2}_raw.txt`. Scope note records 29499 low-fit rejects and 94 harvest 404s without per-repo rows. Theme matrix row: print-safe chart patterns, timestamp-exact timers, portable CSV ledgers, program templates, spaced-review rules. Regenerate fit matrix after ledger edits: `python3 converge/reporadar_fit_matrix.py --check` then `python3 converge/reporadar_fit_matrix.py`.

No PR from this survey; one batch intake PR after catalogue #10 merges (merge `main` first).