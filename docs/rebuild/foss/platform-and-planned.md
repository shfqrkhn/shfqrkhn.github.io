# Platform, hub, method FOSS survey

Recorded: 2026-12-02.

---

## Hub shell (rebuild Phase 0–6)

**Goal:** One installable shell, vault, Today-first home within 300 KB hub budget.

**UX emulate:** iOS home grid plus GOV.UK hub clarity.

**Best-in-class bar:** FOSS — Habitica shell (server ref); static — GOV.UK Design System offline docs.

**Gaps today:** Preview gating; partial vault UI; Phosphor in legacy apps; factory reset scattered (PR #49 unifies).

| Candidate | Activity 2026-12-02 | Decision |
| --- | --- | --- |
| Hand-rolled SW | hub code | keep |
| Workbox | — | reject weight |
| idb 8.0.3 | npm modified 2026-10-06 | adopt vault |
| axe-core 4.14.x | CI only MPL | adopt dev |

**Bar checklist:** WCAG on hub chrome; offline hub open; vault export round-trip (`test_vault.py`); Update-ready (PR #49).

**Synergy:** Owns `hub.prefs.v1`, `hub.yours.v1`, `hub.today.v1`; never reads app namespaces without user export.

---

## Factory reset (PR #49 + rebuild)

**Goal:** Per-app and hub reset without clearing other apps.

**UX emulate:** iOS erase with typed confirm.

**Best-in-class bar:** iOS Settings erase; GDPR export-then-delete patterns.

**Gaps:** storage-map incomplete for all keys; MeetingMediator has pattern.

**Decision:** keep shared reset module from #49; extend map per batch PR.

**Red-team:** accidental hub wipe — require typed phrase; test cross-app isolation.

---

## Method: Knowledge Distiller markdown

**Goal:** Authoring spec for courses.

**UX emulate:** Medium reader typography.

**Decision:** keep; no FOSS runtime.

---

## Method: Prompt Clipboard

**Goal:** Copy prompts offline.

**UX emulate:** Raycast snippet list.

**Decision:** keep minimal; no new libs.

---

## Method: SourceSifter (rename of RepoRadar `repo-radar`)

Covered in `batch-ai-tools.md`; version baseline v4.5.1 on PR #10.

---

## Shared frame vs per-app identity

| Layer | Shared | Per-app (topic-fitting) |
| --- | --- | --- |
| Frame | home link, worker toast, reset, look hook | hue, typography pairing, spacing density |
| Icons | Tabler in chrome (#32) | tile icon and in-app metaphor |
| Data | `omnevum-vault` export, FSRS engine | namespace and export shape |
| UX bar | `ux-emulate-index.md` one line each | layout, motion, chart style |

**UX emulate (hub):** iOS home density plus GOV.UK hub clarity.

**Onboarding bar:** Today, one suggestion, four groups, Archive collapsed (P-03). No tutorial carousel.