# AI and Tools FOSS survey

Recorded: 2026-12-02. Group: AI and Tools (`ai`).

---

## ChartChomp Charts (`ts-dash` / TrendTracker; rename per #50)

**Goal:** User CSV time-series charts offline.

**UX emulate:** Observable Plot plus Desmos interaction.

**Best-in-class bar:** FOSS — Grafana (server ref), Observable Plot; Commercial — Tableau, Desmos.

**Gaps:** uPlot version unrecorded (GHSA prototype pollution risk); React 19.2.5 behind 19.3.1; below Grafana dashboard polish but fits static budget.

| Candidate | Licence | Last activity | Size note | Decision |
| --- | --- | --- | --- | --- |
| uPlot 1.6.32 | MIT | 2025-03-14 release | small | adopt |
| PapaParse 5.7.1 | MIT | pushed 2026-11-12 | ~20 KB claim unverified min | adopt |
| Dexie 4.4.7 | Apache-2.0 | pushed 2026-11-28 | medium | adopt |
| React 19.3.1 | MIT | npm | large UMD | adopt hygiene |

**Synergy:** Ingest PennyPlanner CSV via user import only.

---

## PromptPlayground (`modeltab`)

**Goal:** BYOK multi-provider chat offline vault.

**UX emulate:** ChatGPT thread picker plus local vault row.

**Best-in-class bar:** FOSS — Open WebUI (Docker ref), LiteLLM; Commercial — ChatGPT.

**Gaps:** Wide `connect-src`; escape-first markdown good; below Open WebUI feature depth by design.

| Candidate | Decision |
| --- | --- |
| marked / langchain | reject |
| Native Web Crypto vault | keep |

**Synergy:** Optional future assist for IntelInsight 1.0 with same vault pattern; no shared chat history.

---

## SourceSifter (`repo-radar` / RepoRadar method page; rename per #50, not a new app)

**Goal:** Offline FOSS catalogue with verify digest.

**UX emulate:** Libraries.io list density.

**Best-in-class bar:** FOSS — awesome lists, libraries.io; Commercial — Snyk advisor (network).

**Gaps:** Size ~2.3 MB; metadata refresh on #10; no telemetry.

**Decision:** keep catalogue; adopt ledger entries when shipping libraries. erkamyaman/unslop-anything in catalogue (2 hits v4.5.1): **reference-only** for gates, not runtime.

---

## IntelInsight Workbench (planned)

See `docs/plans/IntelInsight-PLAN.md`. Survey aligns with that dependency table.

**UX emulate:** Hunchly case board minus cloud sync.

**Best-in-class bar:** FOSS — Maltego (commercial), Hunchly (commercial), OSINT Framework (links); FOSS tools — CyberChef patterns (reference), Obsidian (AGPL ref).

**Gaps:** Not shipped; bar requires offline case + custody log + graph/timeline 1.0.

| Candidate | pushed_at check | Decision |
| --- | --- | --- |
| MiniSearch | 2025-09-16 | adopt MVP |
| cytoscape.js | 2026-11-10 release | adopt 1.0 |
| PDF.js | mozilla active | adopt 1.0 bundle |
| Leaflet + Natural Earth | BSD + PD data | adopt 1.0 |

**Synergy:** Reads TrimTuck exports; links RepoRadar URLs as sources (manual). Vault ns `intelinsight`.

**P-04:** distinct job; no fold into TrendTracker or RepoRadar.