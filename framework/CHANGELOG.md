# Changelog

## 10.0.0 (2026-12-02)

One framework. The earlier Omni core (9.5.0) and its companions, and the Omnevum rule set, are merged.

- **Added** `core/CHANGE-FLOW.md`: the pull-request, merge and cap discipline, generalised from Omnevum (CF-01 to CF-28), with receipt, definition of done, parking lot, clock-out gate and conflict-marker check.
- **Changed** the core is split into `core/` files by topic; the seven companions moved to `companions/`.
- **Changed** the product-specification and single-file profiles (sections 13 and 14) now live in Web-Apps; the single-HTML app generator lives in Prompt-Kits.
- **Moved** everything Omnevum-specific to `profiles/omnevum/`: rules, privacy, anti-slop, how-to, lessons, runbook, and the hub and master specification as background reference.
- **Added** `profiles/_template/` and a harness (`check.mjs`, `migration.mjs`, `shoplint.mjs`).
- **Removed** from the shipped set: the live-story and ledger harness of 9.5.0 (it assumed the old flat file layout; not ported, so `OmniSelf` reports those passes as NOT_RUN).
- **Version** one number for the whole set (`VERSION`). The convergence line is `PENDING`: no pass has run on this set.

- **Receipt, definition of done, parked defaults and clock-out** in `core/CHANGE-FLOW.md` (CF-13 to CF-17) follow the wording of Omnevum pull request #52 (T-01, G-03, R-03, W-02), with credit to [nightshift](https://github.com/orwa-mahmoud/nightshift) (MIT; study only).
- **Not shipped:** the hub framework and master specification. Kept box-only; its MIGRATION rows are marked "private reference, not shipped".
- **Knowledge and Prompt-Kits** library recipes are generic: no private vault, folder or tool names.
- `MIGRATION.md` maps every earlier heading and rule ID to its new home.
