# Data sources, Plain Notes, and FRAMEWORK draft

Recorded: 2026-12-02. Public sources only; dates are read dates.

---

## Scoped evaluations (add-on)

### Open Food Facts

| Field | Finding |
| --- | --- |
| Source | Terms of use, read 2026-12-02: https://world.openfoodfacts.org/terms-of-use |
| Database | Open Database License (ODbL); contents DbCL; product photos CC BY-SA |
| Code repo | `openfoodfacts/openfoodfacts-server` on GitHub reports AGPL-3.0 (metadata 2026-12-02); not shipped |
| Telemetry | Account optional on world site; static snapshot needs no account |
| Offline | Full exports exist but are large and ODbL constrained |
| CSP | Live API would need user-started `connect-src` hosts |

**Decision: reference-only** for SpoonSpool and RecipeRolodex until a content pass. Do not vendor the live database inside the MIT page tree without an ODbL attribution and share-alike plan. Prefer user-entered recipes and small **dated manual nutrition citations** from government tables with clear licences. Optional future: user-imported OFF JSON file treated as user data, not shipped.

**Red-team:** Share-alike photos and ODbL derivatives clash with a default MIT page unless notices and SA obligations are explicit.

---

### Offline dictionaries

| Candidate | Licence (verified) | Maintenance | Size | Decision |
| --- | --- | --- | --- | --- |
| **wooorm/dictionaries** (Hunspell UTF-8) | MIT (GitHub API 2026-12-02); pushed 2024-09-09 | active | per-locale files | **adopt** for spellcheck in tools that need it (TrimTuck OCR text, IntelInsight Tools); vendored per locale, lazy |
| Princeton WordNet 3.1 | WordNet license permits use with attribution (https://wordnet.princeton.edu/license-and-commercial-use, read 2026-12-02) | stable snapshot | compress subset | **adopt** optional English gloss lookup if bar requires it; attribute in NOTICES |
| Wiktionary and Kaikki dumps | CC BY-SA | large | multi-GB | **reject** vendored (SA and size) |
| FreeDict | GPL family on many dicts | varies | varies | **reject** runtime (P-14) |

**Offline:** Hunspell and WordNet subsets work offline once vendored. No runtime CDN.

---

### Offline map tiles and vectors

| Candidate | Licence (verified) | Offline | Decision |
| --- | --- | --- | --- |
| **Natural Earth** 110m vectors | Public domain (https://www.naturalearthdata.com/about/terms-of-use/, read 2026-12-02) | yes, small layer | **adopt** for IntelInsight and any offline outline map |
| Live OpenStreetMap raster tiles | ODbL; network tiles | no default offline | **reject** as default map background (P-10) |
| **Protomaps** PMTiles basemap | BSD tools; map data ODbL per https://protomaps.com/docs/licensing (read 2026-12-02) | single archive possible | **reference-only**; do not ship planet PMTiles in repo; user may mount a file later if ODbL obligations are documented |

**IntelInsight plan stands:** Leaflet plus small Natural Earth land layer; no tile network in core.

---

### Plain Notes decision

**Meaning:** User-facing notes and imported text stay **plain** (escaped markdown or `textContent`), not rich HTML editors or WYSIWYG bundles.

| Alternative | Why not |
| --- | --- |
| TipTap, Quill, ProseMirror | Size, XSS surface, framework weight |
| Apple Notes depth | Out of static budget |

**Decision: keep (policy).** PromptPlayground, PlaylistProf transcripts, IntelInsight case notes, and Prompt Clipboard already follow escape-first or text-only display. Rebuild adds **web components** for chrome, not a rich editor SDK. In-app **search and filter on notes** are allowed; hub stays search-free (P-03).

**Source:** Existing Omnevum pattern in PromptPlayground import path (plain notes for role mapping); aligns with OWASP XSS guidance for client-only apps (reference-only, no URL fetch).

---

### L-093: CC BY-SA exercise art (FlexxFiles bar)

| Field | Finding |
| --- | --- |
| Catalogue lead | `bryllim/workout-guide` (RepoRadar bookmark); MIT code, **CC BY-SA 4.0 assets** per https://github.com/bryllim/workout-guide/blob/main/README.md (read 2026-12-02) |
| Upstream art | Everkinetic data, CC BY-SA 4.0 (same README) |
| Size | 906 SVG frames (README); over soft budget if all inlined |

**Decision: adopt subset, reference-only bulk.** Ship at most a **bounded** set of poses in FlexxFiles with CC BY-SA 4.0 notice, attribution file, and unmodified assets (or SA-compliant derivatives). Do not npm-fetch at runtime. Full gallery is **reference-only** for form cues; default UI remains text-first. AGPL wger remains **reject** as vendored app.

**Red-team:** CC BY-SA requires correct attribution and SA on adapted artwork; do not mix into MIT-licensed inline art without a visible licence block.

---

## Sibling pass (hidden network and telemetry)

| Prior pick | Issue | Patch |
| --- | --- | --- |
| Open Food Facts API | ODbL plus network | reference-only; no default fetch |
| Protomaps planet file | ODbL redistribution | reference-only |
| PeerJS | cloud signal | declined (see expansion-survey) |
| Invidious directory on load | network | user-started only |
| Google Cast | Google infra | opt-in only |
| OFF account flows | not static | not used in Pages app |

---

## Red-team (this add-on)

| Hole | Patch |
| --- | --- |
| SA exercise art inside MIT HTML | Licence section on page plus separate NOTICES entry |
| ODbL food DB in repo | Do not commit; user import only |
| Hunspell locale bombs | Lazy load one locale; cap download in worker |
| Natural Earth at high res | Stay on 110m until budget proof |

---

## FRAMEWORK draft (handoff block)

<!-- FRAMEWORK-DRAFT-BEGIN: peak quality and hub coherence (do not edit FRAMEWORK.md here; handoff only) -->

### Proposed rule block (new subsection under Product or Rebuild)

**P-peak (proposed ID; gate: manual then `check_specs.py` per app)**

Each live and planned hub page must meet a written **best-in-class bar** in `docs/rebuild/foss/` (or successor spec) against the strongest FOSS and commercial apps in its everyday category, with a distinct **topic-fitting** UI and UX (not a single shared skin). The bar lists:

1. **Features:** parity with the reference set, or a **justified trim** recorded in the app spec (one sentence, tied to budget or scope).
2. **Accessibility:** WCAG 2.2 AA with measurable checks (keyboard path, focus visible, text alternatives for non-text visuals, 320 px reflow).
3. **Performance:** cold open and primary action within budgets (hub 300 KB, app 3 MB soft, file 25 MB warn); `big` and lazy flags when over precache policy.
4. **Offline:** core job works with network off unless the spec names a user-started online step.
5. **Portability:** export and import of user data on every storing page; versioned schema with tested migration (P-09).

**Acceptance:** Each app spec gains numbered `AC-bar-1` through `AC-bar-5` mapped to Playwright or unit tests before Phase 6 hub switch for that app.

**P-hub-coherence (proposed)**

The hub must score as **greater than the sum of tiles**, without making every app look the same. Coherence is **data and frame**, not a uniform skin.

- **Shared minimal frame only:** platform floor (home link, offline, update toast, factory reset, demo plus tour, privacy, a11y). Layout and nav are app-owned when KPIs beat default frame slots; CI **warns** on layout drift (`docs/rebuild/APP-FRAME.md`). Each page keeps its own **hue, type rhythm, density and layout** (P-19, P-20).
- **Shared formats and data:** `omnevum-vault` export, engine FSRS cards, CSV import guards, versioned schemas.
- **Cross-app hand-offs:** user-started file pick or export import only; **no** third-party signalling servers (P-07); no silent namespace reads.

**Acceptance:** Vault round-trip test; factory reset isolation; hand-off matrix in rebuild plan; hub UI has no search or filters (P-03). Each spec cites peers in `docs/rebuild/foss/peer-benchmarks.md` and UX north stars in `ux-emulate-index.md`. In-app search and filter remain allowed.

<!-- FRAMEWORK-DRAFT-END -->