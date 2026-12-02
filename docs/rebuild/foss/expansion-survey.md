# Approved expansion FOSS survey

Recorded: 2026-12-02. Covers the expansion surface beyond the 37 registry pages: **SlySolve** (games host), **ledger fold-ins L-055 through L-071**, **AuctionAcademy QR lobby**, and **TrimTuck batches B through E**.

**Ledger ids:** The canonical host map for L-055..L-071 is owned by the parallel expansion roadmap pass on `docs/rebuild/PLAN.md` and `docs/BACKLOG.md` (do not duplicate that table here). Rows below survey FOSS and best-in-class bars by **working name** from BACKLOG and SECURITY until ids link on `main`.

**Architecture (accepted):** serverless device sync (P-07): `RTCPeerConnection` plus QR or pasted SDP codes, or `BroadcastChannel` for same-origin tabs. No third-party signalling servers. Passphrase encryption via Web Crypto (PBKDF2 plus AES-GCM, same pattern as NoodleNudge vault). New UI: plain **web components** plus minimal shared frame; each app keeps its own hue and layout (P-19). No React or Vue on new surfaces unless an existing UMD page is frozen until rebuild.

**Hub vs app chrome:** P-03 forbids search and filters on the **hub** landing only. In-app search, sort and filter remain allowed (StreamScholar catalogue, TrimTuck file lists, IntelInsight case search, SlySolve puzzle index).

## Sync and multiplayer pattern (all expansion)

| Approach | Licence | Hidden network | Decision |
| --- | --- | --- | --- |
| **Plain WebRTC** + manual SDP | web standard | none when LAN only | **adopt** |
| **davidshimjs/qrcodejs** | MIT | none | adopt for SDP paste strings |
| **BroadcastChannel** | web standard | none | adopt same-browser scoreboards |
| **peerjs / peers/peerjs** | MIT | default PeerServer cloud | **reject** (violates P-07) |
| **Socket.IO / hosted relay** | various | yes | reject |

**AuctionAcademy QR lobby (design ref `docs/design/concepts/07-auction-lobby.jpg`):** Host shows QR encoding offer SDP fragment; guests scan or paste answer; game state authority on host tab; `connect-src` stays `'none'` for game runtime. Lobby code only in URL fragment or pasted text, no cloud broker.

**AuctionAcademy today:** three.js embed, `connect-src 'none'`. Lobby work is wiring the pattern above, not a new signalling SDK.

---

## SlySolve (games host, working name)

**Goal:** One **home and gear** games tile hosting local logic puzzles and party games (fold target for PuzzleParlour and related mini-games), offline, seed-replayable (S-03).

**UX emulate:** NYT Games daily plus Simon Tatham puzzle collection.

**Best-in-class bar:** FOSS refs: Simon Tatham Portable Puzzle Collection (MIT ports), Lichess puzzles (server ref); commercial: NYT Games, Baba Is You.

**Gaps today:** PuzzleParlour not on `main`; no unified games shell; MeepleMentor and WorldCupWizard are separate.

| Candidate | Licence | Notes | Decision |
| --- | --- | --- | --- |
| Native canvas or DOM grids | n/a | S-03 pure logic | keep |
| seedrandom (MIT) | MIT | deterministic seeds | adopt if needed |
| React game UMD | MIT | legacy MeepleMentor | reject for SlySolve; web components |
| peerjs | MIT | cloud signal | reject |

**In-app:** level picker search and filter allowed inside SlySolve only.

**Cross-app:** Optional FSRS on puzzle decks via shared engine (Phase 5). Export puzzle packs as JSON.

---

## Fold-ins L-055 through L-071 (FOSS by working name)

Each row is a **fold into host app** (P-04). Re-survey when ledger rows land on `main`.

| Ledger id | Working name | Likely host | Top FOSS / pattern | Hidden network audit | Decision |
| --- | --- | --- | --- | --- | --- |
| L-055 | YapYard (prompts) | PromptPlayground | keep escape-first; no langchain | local LLM hosts in CSP only | fold; no new SDK |
| L-056 | StashSensei (planner) | PennyPlanner | Dexie pin; strip dead AI SDKs | none if keys user-only | fold; reject bundled Gemini |
| L-057 | NestEggNinja | PennyPlanner embed | same as StashSensei | embed only | keep pattern |
| L-058 | PuzzleParlour | SlySolve | puzzle engines in-tree | none | fold |
| L-059 | RootRoutine | TBD host | habit loops | none | survey on id link |
| L-060 | FixtureFortune | archived host | static data | legacy API hosts in CSP | freeze |
| L-061 | AgendaAnchor | archived | static | CSP listed hosts | freeze |
| L-062 | MullMatrix | TBD host | grid math | none | survey on id link |
| L-063 | MusingMug rename | NoodleNudge | Chart.js, DOMPurify | none | rename #20 |
| L-064 | ChartChomp rename | TrendTracker | uPlot pin | none | rename #20 |
| L-065 | SpoonSpool hold | RecipeRolodex | data cites later | none | P-06 |
| L-066 | LevelLore hold | WalkthroughWizard | structure only | none | P-06 |
| L-067 | PlaylistProf | StreamScholar | hls.js light lazy | Invidious/Piped user-started | fold-in plan |
| L-068 | TrimTuck batch A | TrimTuck | canvas, EXIF strip | none | PR #20 |
| L-069 | RasterRework merge | TrimTuck | same as TrimTuck | none | #20 |
| L-070 | IntelInsight MVP | new app | MiniSearch, fflate | MVP connect none | plan |
| L-071 | Hub factory reset map | shell | idb vault | none | PR #35 |

Ids L-059, L-062 hosts stay **TBD** until the expansion roadmap table merges; FOSS posture is in-app search allowed, no hub search, web components for new UI.

---

## TrimTuck batches B through E

Batch **A** (image trim, EXIF, CSP camera) ships on PR #20. Later batches stay inside **one tools tile** (no hub sprawl).

| Batch | Job | Best-in-class bar | Candidates | Size / risk | Decision |
| --- | --- | --- | --- | --- | --- |
| **B PDF** | merge, split, extract text pages | FOSS: Stirling-PDF (AGPL ref), Adobe Reader; commercial: Smallpdf | **PDF.js** (Apache-2.0); **pdf-lib** (MIT) | PDF.js workers may need `form: bundle`; measure pin | adopt pdf-lib edits; PDF.js for extract; no remote render |
| **C Image codecs** | convert, compress, strip metadata | Squoosh (Apache ref), XnConvert | Canvas API; **UPNG.js** (MIT); jsquash WASM codecs (Apache) optional | WASM budget; lazy load | adopt Canvas plus UPNG first; WASM only if measured under soft budget |
| **D Diagrams** | flowcharts, simple graphs | diagrams.net (Apache ref), Mermaid Live | **Rough.js** (MIT) sketch; **ELK** (EPL-2.0 **reject** runtime); **dagre** (MIT) if needed | Mermaid full bundle heavy | adopt Rough or hand SVG; reject EPL runtime |
| **E OCR** | extract text from image | Tesseract desktop; iOS Live Text | **tesseract.js** (Apache-2.0) | large WASM; 25 MB file cap | defer until measured; lazy worker; or reject if over budget |

**TrimTuck in-app:** file list search and filter allowed. Export plus SHA-256 for IntelInsight hand-off (user file pick).

**Telemetry sweep (sibling picks):** reject any default phone-home: PeerJS cloud, Workbox analytics, Cast without user gesture, Invidious directory auto-fetch on load, SponsorBlock default-on, Gemini or Faker in production bundles, error reporting SDKs. Google Cast and SponsorBlock stay **opt-in** with disclosed `connect-src`.

---

## Web components and encryption (expansion-wide)

| Concern | Rule |
| --- | --- |
| UI framework | Custom elements plus `site/scripts/ui.css` tokens; migrate off React UMD when an app is rebuilt |
| Vault export | `omnevum-vault` JSON; optional passphrase wrapper (Web Crypto) |
| Device sync | QR plus pasted SDP only; no PeerServer |
| Passphrase | never in URL; keys in vault namespace only |

## RepoRadar follow-up (expansion)

After PR #10, qualify: davidshimjs/qrcodejs, mozilla/pdf.js (if not present), roughjs/rough, ogusaka/upng-js or equivalent MIT PNG tool. Do not add PeerJS.