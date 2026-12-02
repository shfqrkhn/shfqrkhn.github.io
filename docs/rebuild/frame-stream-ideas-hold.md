# Frame stream ideas (hold)

Queued from (a) a repeat survey of catalogued resources and (b) a gap pass over projects not yet catalogued. **Ideas only:** clean-room design and build; no copied code unless a ledger row is **adopt** or **adapt** with a permissive licence. Any library ships only as an **unmodified latest-stable pin** when the idea actually lands.

**No open PR** while twenty or more PRs are open (declared hotfixes excepted). Fold into a single-concern PR after the current frame queue (**#49**, **#47**, **#59**, pedagogy audit hold) unless the cap allows sooner.

**Product rules (unchanged):** no hub search or filters; no background network; Tabler icons only; factory reset and isolated demo with guided tour per app.

| # | Target | Idea | Value | Effort | Notes |
| --- | --- | --- | --- | --- | --- |
| 1 | Course engine | **Predict-then-reveal** and **worked-example fading** as standard step types; a **failure-inspection** step ("why did this fail") after each check. | H | M | New step kinds in `ENGN-KD-App`; CSP pins per app. |
| 2 | Course engine | **FSRS-style review queue:** after each check, schedule retrieval practice in local storage; **daily five-card** session. | H | M | **Refined by gap G3** (vendored FSRS scheduler). Align with `batch-learning.md`; P-09 keys if extended. |
| 3 | Hub | Per-app **ready offline** badge and **storage-used** line from cache and storage estimate (no network); per-app **factory reset** link. | H | M | Builds on app frame (#49): vault, SW cache, demo isolation. |
| 4 | Course engine | **Prerequisite map** and **syllabus outline** per course (nodes, estimated minutes) as a printable roadmap; no scans or third-party content. | M | S | Topic labels only; cross-ref `shfqrkhn/syllabus-outline` ledger row and pedagogy hold. |
| 5 | Builder | **Inline-everything** build step with **render check:** single HTML output, no external requests, size report and asset-hash manifest. | H | M | Extends `builder/build.py` gates; whole-site budgets unchanged. |
| 6 | Course engine | Per-course **glossary drawer** with term-on-hover; cards generated from it for the review queue. | M | S | Reuse existing key-term markup where possible. |
| 7 | Course engine | **Progress export/import** as small JSON; **printable completion** summary. | M | S | Lossless round-trip; factory reset must not orphan exports (document in spec). |

## Gap pass (uncatalogued leads)

| Id | Target | Idea | Value | Effort | Notes |
| --- | --- | --- | --- | --- | --- |
| G1 | Hub, builder | **Export all my data** as one zip plus **validated import** (schema check before any write); **save a copy of this app with my data** export. | H | M | Vault and per-app namespaces from app frame (#49); no network; zip built in-browser. |
| G2 | Builder | **Sanitise user-supplied Markdown or HTML** before render, tied to existing **innerHTML-scope** hardening. | M | S | Gate or shared helper in builder or `site/scripts`; CSP unchanged. |
| G3 | Course engine | **Vendored FSRS scheduler** as the review-queue engine (implements catalog **#2**). | H | M | Pin MIT FSRS in `sources/engine` only if shipped; no ESM or runtime fetch. |

## Suggested implementation order (after cap and frame queue)

1. **#5** builder inline manifest (unblocks size and CSP proof for engine changes).
2. **G2** sanitise before render (pairs with innerHTML-scope PRs when they land).
3. **#3** hub offline badge (depends on #49 frame).
4. **G1** hub zip export or import (after vault APIs from #49).
5. **#1** step types, then **#6** glossary, then **G3** and **#2** review queue.
6. **#4** roadmap (after syllabus-outline topics on pedagogy hold).
7. **#7** per-course progress export (may share schema pieces with **G1**).

## Branch

Prepared on `cursor/frame-resource-survey-ideas-9808` (pushed, no PR).