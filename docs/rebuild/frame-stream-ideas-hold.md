# Frame stream ideas (hold)

Queued from a repeat survey of catalogued resources. **Ideas only:** clean-room design and build; no copied code unless a ledger row is **adopt** or **adapt** with a permissive licence.

**No open PR** while twenty or more PRs are open (declared hotfixes excepted). Fold into a single-concern PR after the current frame queue (**#49**, **#47**, **#59**, pedagogy audit hold) unless the cap allows sooner.

**Product rules (unchanged):** no hub search or filters; no background network; Tabler icons only; factory reset and isolated demo with guided tour per app.

| # | Target | Idea | Value | Effort | Notes |
| --- | --- | --- | --- | --- | --- |
| 1 | Course engine | **Predict-then-reveal** and **worked-example fading** as standard step types; a **failure-inspection** step ("why did this fail") after each check. | H | M | New step kinds in `ENGN-KD-App`; CSP pins per app. |
| 2 | Course engine | **FSRS-style review queue:** after each check, schedule retrieval practice in local storage; **daily five-card** session. | H | M | Align with `batch-learning.md` FSRS promotion; one engine default; P-09 keys if extended. |
| 3 | Hub | Per-app **ready offline** badge and **storage-used** line from cache and storage estimate (no network); per-app **factory reset** link. | H | M | Builds on app frame (#49): vault, SW cache, demo isolation. |
| 4 | Course engine | **Prerequisite map** and **syllabus outline** per course (nodes, estimated minutes) as a printable roadmap; no scans or third-party content. | M | S | Topic labels only; cross-ref `shfqrkhn/syllabus-outline` ledger row and pedagogy hold. |
| 5 | Builder | **Inline-everything** build step with **render check:** single HTML output, no external requests, size report and asset-hash manifest. | H | M | Extends `builder/build.py` gates; whole-site budgets unchanged. |
| 6 | Course engine | Per-course **glossary drawer** with term-on-hover; cards generated from it for the review queue. | M | S | Reuse existing key-term markup where possible. |
| 7 | Course engine | **Progress export/import** as small JSON; **printable completion** summary. | M | S | Lossless round-trip; factory reset must not orphan exports (document in spec). |

## Suggested implementation order (after cap and frame queue)

1. **#5** builder inline manifest (unblocks size and CSP proof for engine changes).
2. **#3** hub offline badge (depends on #49 frame).
3. **#1** step types, then **#6** glossary, then **#2** FSRS session (shared storage namespace).
4. **#4** roadmap (after syllabus-outline topics are recorded on pedagogy hold).
5. **#7** export/import (last; fixtures for P-09).

## Branch

Prepared on `cursor/frame-resource-survey-ideas-9808` (pushed, no PR).