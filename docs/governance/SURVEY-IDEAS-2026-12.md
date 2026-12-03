# Governance survey ideas (queued)

**Stream:** governance. **Status:** ideas only; no implementation PR while governance queue items (#52, #57, #73, and related) are open. Open PR count was 16 on 2026-12-02 (under the 20 cap; still hold this doc on branch `cursor/governance-survey-backlog-5a39` until coordinator slots a docs PR).

Repeat survey of every catalogued resource: harvest adoption ideas and new-app ideas (O-03, O-06). Implement **clean-room** only; copy no code unless the ledger verdict is adopt or adapt and the licence is permissive (P-14, O-11). Product constraints unchanged: no hub search or filters, no background network, Tabler icons only, factory reset and isolated demo with guided tour per app.

**Already in flight (do not re-queue):** PR Receipt and definition-of-done patterns (R-03, template, warn CI); secret and PII scan; merge-conflict marker gate.

## Proposed framework rule (land with a docs PR after #52 and #57)

Every survey also harvests adoption ideas and new-app ideas.

Target homes: one row in **AGENTS.md** (cycle or operate table) and **FRAMEWORK** scouting section (O-03 or O-06), DRY with existing scout language.

## Framework (quality of rules and agent work)

| # | Idea | Value | Effort | Notes |
| --- | --- | --- | --- | --- |
| F1 | Offline static checks on skill and rule files: schema, size, licence, PII, unicode tricks, secrets; tier-1 CI with no secret key. | H | S | Complements V-03 pattern-only modes and X-03 pins. |
| F2 | Lessons table fed from **reviewer corrections** (what was rejected and why), hand-written DRY rules; **never** raw session logs or session-capture tools (V-01). | H | S | Extends lesson 6 / W-02 parking; credit public patterns only. |
| F6 | Context-economy rules: index-then-line-range reading, fail-closed compression of tool output, answer-first reports, measured not claimed savings. | H | M | Framework profile material when unified tree lands. |
| F8 | Fresh-context reviewer pass and tiered gates (floor, reflex, finish) mapped onto convergence passes. | M | S | Align `converge/` pass names; no weakening G-01. |

## Quality gate (built site and CI)

| # | Idea | Value | Effort | Notes |
| --- | --- | --- | --- | --- |
| Q3 | Rule-ID anti-slop detector on built HTML: generic gradients, emoji icons, placeholder copy, low contrast; ranked report. | H | M | Builds on `check_design_slop.py` / P-21; Tabler-only P-18. |
| Q4 | Extend axe CI: reduced-motion, target-size 24px, focus-visible, forced-colors; contrast on rendered theme tokens. | H | M | P-14 CI-only axe; no Lighthouse CI. |
| Q5 | Generate and verify strict per-app CSP meta (no external origins; hashes for inline script and style); fail on outbound URL. | H | M | Extends B-04, `check_pages.py`; align with #52 frame gate. |
| Q7 | Soft-budget report (hub 300 KB, app 3 MB, file 25 MB) with justification field per overage; never auto-trim content. | M | S | P-11; pair with protected-path justification (review_protected_paths). |

## Implementation order (when cap and dependencies allow)

1. F1, F2, Q7 (small, high signal).
2. Q3, Q4, Q5 (medium; one PR each).
3. F6, F8 (docs and converge wiring).

No new open PR until governance stream clears its declared queue unless owner declares a hotfix.

## Proposed lessons (unnumbered, from the hardware-companion survey)

Candidates only: not entered into the AGENTS.md lessons table until reviewed.

### P-A. Capability honesty

Never present a control that the current browser, device or data cannot support. Hide it or show it disabled with the reason. No tap may lead to a dead end. Check: run each journey on the weakest supported browser and confirm every control is working or disabled-with-reason.

### P-B. Versioned export/import contract

Exports are versioned JSON with an export version and timestamp. Imports validate the version, merge by id with newest-wins per record, and report counts imported, skipped and conflicted. A corrupt or wrong-version import changes nothing. Secrets and tokens are excluded by schema. Action: compare with the existing vault export and fold only the gaps.

### P-C. Stale-data marking

Any live or imported value older than a stated window is visibly marked stale, and the window is stated. Applies to dashboards, charts and logs. Check: disconnect or age the data in demo mode and confirm the badge appears.

### P-D. Hostile-import tests

The gate includes malformed, oversized, wrong-version and script-bearing import files, plus a scan of exports for secrets. Expected: data unchanged, clear error shown. Action: check whether the current self-test already covers this; add the missing cases.

### P-E. Platform-truth note: Safari and LAN access (verified 2 Dec 2026 against public docs)

- Safari and every iOS browser have no Local Network Access and no `targetAddressSpace`. An HTTPS page cannot fetch or open a WebSocket to an HTTP address on the local network; mixed content is blocked. WebKit relaxed mixed-content blocking for localhost only.
- Chrome 142 and later gate public-to-local requests behind a Local Network Access permission prompt, and the grant also lifts mixed-content blocking for those requests. The older Private Network Access preflight is not the mechanism.
- Web Bluetooth, Web NFC and wired Web Serial are Chromium-on-Android enhancements. Safari on iOS supports none of them natively; third-party browsers exist but are not a basis for design.
- Consequence: no Omnevum app may depend on an HTTPS page reaching an HTTP LAN or localhost endpoint, or on Bluetooth, NFC or serial. Optional enhancements only, with the file and QR paths always present.
- Recheck when a new Safari or Chrome major release ships.

### Review notes (hardware-companion proposals)

- Proposed placement: P-A, P-B and P-D into the existing DRY rules; P-C and P-E into FRAMEWORK §6.2.
- No numbering until reviewed. No PR from this recording step.