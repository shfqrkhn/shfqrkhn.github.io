# FOSS shopping log

Per-app and shell library decisions for the rebuild. Full survey with best-in-class bars: **`docs/rebuild/foss/index.md`** and batch files. Qualification matches SourceSifter (method catalogue): MIT-compatible licence for vendored runtime (P-14 exceptions documented), maintenance, size, no telemetry, strict Content-Security-Policy, offline use. Libraries vendored in-tree; no runtime CDN.

Recorded: 2026-12-02. Status **adopt** means ship in rebuild; **keep** means retain current inline code; **decline** means do not add; **reference-only** means gates or docs only.

## Shell and platform

| Item | Decision | Notes |
| --- | --- | --- |
| Workbox | decline | Hand-rolled worker matches per-app caches |
| idb 8.0.3 | adopt | Vault wrapper only; ISC; npm time 2026-10-06 |
| peerjs (peers/peerjs) | **decline** | Default PeerServer violates P-07; use RTCPeerConnection plus QR or pasted SDP |
| davidshimjs/qrcodejs | adopt phase 5 | MIT; pushed 2024-05-01; encode offer strings only; pin and hash |
| Plain WebRTC + BroadcastChannel | adopt | No third-party signalling (P-07); AuctionAcademy lobby, SlySolve party modes |
| Comlink | decline | postMessage first |
| erkamyaman/unslop-anything | reference-only | MIT; build-time rules; in v4.5.1 catalogue |
| axe-core 4.14.x | adopt dev-only | MPL CI tool |
| PDF.js | adopt RepoRadar phase 5 | Apache-2.0; legacy worker for offline readme extract; vendored pin |
| dictionary-en (wooorm/dictionaries) | adopt RepoRadar phase 5 | MIT Hunspell en; npm pin from registry |

## Cross-app shared vendors (pin once in builder)

| Item | Decision | Consumers |
| --- | --- | --- |
| Chart.js 4.6.2 | adopt | NoodleNudge, SproutScheduler |
| DOMPurify 3.5.x | adopt | HTML-heavy apps |
| Dexie 4.4.7 | adopt | TrendTracker, PennyPlanner |
| PapaParse 5.7.1 | adopt | TrendTracker, IntelInsight MVP |
| uPlot 1.6.32 | adopt | TrendTracker |
| FSRS-5 in-tree | adopt → engine | pmquiz, KD readers, PlaylistProf 1.0 |

## Health and Habits (summary)

| App | Top adopt | Top decline |
| --- | --- | --- |
| NoodleNudge | Chart.js, DOMPurify | Bootstrap |
| HumHaven | CC0 audio, Cast PE | hls.js full |
| TickleTodo | keep CSV | Dexie |
| FlexxFiles | keep IDB, add DOMPurify | n/a |
| RecipeRolodex / SpoonSpool | data cites later | libs until content |

## Home and Gear (summary)

| App | Top adopt | Top decline |
| --- | --- | --- |
| PennyPlanner | Dexie pin, strip faker/Gemini | dead SDKs |
| SproutScheduler | Chart.js shared, Canadian data | n/a |
| TrimTuck | fflate if needed | CDN image APIs |
| Archived pages | openfootball CC0 for WC | live ESPN |

## AI and Tools (summary)

| App | Top adopt | Top decline |
| --- | --- | --- |
| TrendTracker | uPlot, PapaParse, Dexie, React 19.3.1 | n/a |
| PromptPlayground | keep crypto vault | langchain, marked |
| IntelInsight | MiniSearch, exifr, fflate, tldts, ipaddr.js, jsdiff; 1.0 cytoscape, leaflet, PDF.js | MapLibre, ReplayWeb |
| RepoRadar | ledger rows on pin | runtime npm |

## Learning (summary)

| App | Top adopt | Top decline |
| --- | --- | --- |
| KD + courses | FSRS engine | ts-fsrs |
| PlaylistProf | hls.js light lazy | AGPL app vendoring |
| RiffReady | alphaTab MPL exception | size cuts |
| LevelLore hold | structure only | n/a |

## SourceSifter coordination

Baseline: **v4.5.1** on PR #10. After merge, open follow-up PR for catalogue rows listed in `docs/rebuild/foss/index.md` if still missing. When an `adopt` row ships, add the repository through SourceSifter qualification (licence, maintenance, size, CSP, offline). Do not duplicate bookmark entries. Merge `main` before editing `sources/method/TECH-AINT-GH-Omni-Resource-Catalogue-v*.html` (lesson 3: no rebase).

## HumHaven casting (Phase 2)

| Project | Decision | Why |
| --- | --- | --- |
| Google Cast Web Receiver | adopt when wired | User-initiated stream URL; no Google account in app |
| AirPlay (Safari) | adopt when supported | `webkitShowPlaybackTargetPicker` or audio element AirPlay; feature-detect only |
| No always-on discovery | keep | Avoid background network when radio is idle |

## Data sources (summary)

See **`docs/rebuild/foss/data-licences-and-quality.md`**: Open Food Facts reference-only; Natural Earth plus wooorm/dictionaries adopt; Protomaps and OFF dumps reject in-tree; Plain Notes text policy; L-093 CC BY-SA exercise subset.

## Expansion (summary)

Full bars: **`docs/rebuild/foss/expansion-survey.md`** (SlySolve, L-055..L-071 fold-ins, AuctionAcademy QR lobby, TrimTuck B through E). Host map for ledger ids stays in the parallel PLAN and BACKLOG expansion tables (do not duplicate here).

## Declined global patterns

Runtime npm or CDN loaders; analytics SDKs; external fonts; frameworks without measured win; automatic cross-app data reads; **PeerJS or any default cloud signalling**; React or Vue on new expansion UI (web components only).