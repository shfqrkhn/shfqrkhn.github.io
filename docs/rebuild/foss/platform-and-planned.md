# Platform, hub, method FOSS survey

Recorded: 2026-12-02.

---

## Hub shell (rebuild Phase 0–6)

**Goal:** One installable shell, vault, Today-first home within 300 KB hub budget.

**Best-in-class bar:** FOSS — Habitica shell (server ref); static — GOV.UK Design System offline docs.

**Gaps today:** Preview gating; partial vault UI; Phosphor in legacy apps; factory reset scattered (PR #35 unifies).

| Candidate | Activity 2026-12-02 | Decision |
| --- | --- | --- |
| Hand-rolled SW | hub code | keep |
| Workbox | — | reject weight |
| idb 8.0.3 | npm modified 2026-10-06 | adopt vault |
| axe-core 4.14.x | CI only MPL | adopt dev |

**Bar checklist:** WCAG on hub chrome; offline hub open; vault export round-trip (`test_vault.py`); Update-ready (PR #36).

**Synergy:** Owns `hub.prefs.v1`, `hub.yours.v1`, `hub.today.v1`; never reads app namespaces without user export.

---

## Factory reset (PR #35 + rebuild)

**Goal:** Per-app and hub reset without clearing other apps.

**Best-in-class bar:** iOS Settings erase; GDPR export-then-delete patterns.

**Gaps:** storage-map incomplete for all keys; MeetingMediator has pattern.

**Decision:** keep shared reset module from #35; extend map per batch PR.

**Red-team:** accidental hub wipe — require typed phrase; test cross-app isolation.

---

## Method: Knowledge Distiller markdown

**Goal:** Authoring spec for courses.

**Decision:** keep; no FOSS runtime.

---

## Method: Prompt Clipboard

**Goal:** Copy prompts offline.

**Decision:** keep minimal; no new libs.

---

## Method: RepoRadar / SourceSifter

Covered in `batch-ai-tools.md`; version baseline v4.5.1 on PR #10.

---

## Unified design system synergy

| Layer | Source | Whole greater than sum |
| --- | --- | --- |
| Tokens | `site/scripts/ui.css` + `rebuild/tokens.css` | one token change updates all kit pages |
| Icons | Tabler (#32) | one icon set |
| Export | `omnevum-vault` JSON | one backup for all apps |
| Import | per-app overlay rules | additive merges |
| Onboarding | hub Settings one help path | no per-app account |

**Onboarding bar:** First visit: see Today, one suggestion, four groups, Archive collapsed (P-03). No tutorial carousel.