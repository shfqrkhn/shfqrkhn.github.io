# Spec template (`specs/<slug>.md`)

One file per page or feature change (S-01). Copy this skeleton and delete unused sections.

## Job

One sentence: what the user can do when this ships.

## Non-goals

What this change does not try to solve.

## Group and budget

Hub group (one of four), topic, and size or performance budget if non-default.

## Acceptance criteria

- **AC-1:** ...
- **AC-2:** ...

## Storage and offline

Keys, schema version, export and restore, migration notes (P-08, P-09).

## Accessibility

Keyboard path, labels, focus, reduced motion, 320 px reflow.

## Demo dataset and feature tour

Embedded demo mode (P-24): isolated storage namespace (never reads or writes live data), guided tour
that reaches every feature, **Exit demo** wipes demo data only, works offline with no network, factory
reset clears demo data (P-23), sample content original or public domain only. Note the shared
`site/scripts/omn-demo.js` hooks when used.

## Frame and layout (rebuild apps)

State how this app meets the platform floor (`docs/rebuild/APP-FRAME.md`). If custom layout or navigation
beats the default frame slots on app KPIs, say so here; CI layout conformance is warn-only.