# Native device qualification plan

Status: approved target direction; implementation and hardware qualification pending.
Scope: the existing Omnevum app collection. Preserve the web PWA, its routes, registry IDs, icon mappings, data, and four groups. No new app or runtime dependency is adopted. Phase 6 and existing rename-only holds remain unchanged.

## Architecture and acceptance

- ND-01: prove a recoverable native install on ESP32-C3 X3/X4. X4 Pro is a separate target. No claim of stock firmware plugin support or cross-device parity until verified.
- ND-02: reuse canonical content, schemas, Tabler icons and domain test vectors. Native rendering uses bounded lists, pagination, choices, text and numeric input; no browser, DOM or general script interpreter on MCU.
- ND-03: mobile, tablet and desktop keep standard accessible PWA behavior with a monochrome ink profile, optional paper and charcoal themes, text scaling, explicit focus, keyboard and touch enhancement. Do not rely on color or motion to communicate state.
- ND-04: one monochrome framebuffer where supported, no duplicate buffers; bounded allocations, stream indexed content from microSD, event-driven updates, Wi-Fi off by default. Initial additional working memory target below 32 KiB; actual peak heap, largest free allocation, stack, flash, battery, refresh and latency are NOT_RUN and must be measured before release.
- ND-05: validate data exchange, atomic/recoverable writes, power interruption, offline operation, updates and rollback; no silent destructive merge or default external connection.
- ND-06: installation, recovery and rights review precede firmware distribution. Never flash a locked unit without a verified recovery path. No runtime licence exception.

## Portfolio ordering

Planning assignments by stable registry ID, not a change to catalogue presentation or archive state. Reconcile against the current registry before integrating into app-goals; preserve all current goal text.

| Tier | IDs |
| --- | --- |
| P0 host development helper | sourcesifter-github-catalogue |
| P1 initial native | pmquiz, balance-buddy, done-depot, strength-tracker, apex-egg-salad |
| P2 native expansion | stat-safari, moral-map, system-sage, deal-dojo, process-pilot, lead-lantern, global-gambit, scope-scribe, config-compass, watt-watcher, support-scout, blueprint-buddy, gear-guardian, codex-ludus, hades-eris-protocol, canadian-eco-garden |
| P3 adapted native | noodle-nudge, cash-crunch, debt-dial, frugal-ferret |
| P4 web-primary | ts-dash, modeltab, humhaven-radio, riffready-music-practice, youtube-subscriptions |
| P5 preserve archived | ledgersuite, commonground, stepsleuth-steps, fifa-wc-sim, rog-game-finder, build-boss |

Builder, Knowledge Distiller, portable vault, prompt tooling and validation gates are host/platform infrastructure, not mandatory native runtime packages.

## First release slice

1. Compare current firmware install paths with a clean-sheet minimal native engine. Verify licence text, component licences, hardware support and recovery.
2. Prove install, boot, list navigation, reader, persistent checkpoint, and offline restart on original X4.
3. Port one ProjectPopQuiz question at a time using existing question identity, answer and progress semantics. Compare web and native results against common fixtures.
4. Add BalanceBuddy reader, then TickleTodo, FlexxFiles and RecipeRolodex only after the relevant primitives pass.
5. Expand other apps only against measured budgets; web-primary features remain fully useful on supported browsers.

## Research leads (not adopted)

Primary repository README and metadata reviewed 2026-12-09: [CrossPoint Reader](https://github.com/crosspoint-reader/crosspoint-reader) (X3/X4/X4 Pro; SD plugins limited to firmware operations; locked-device risk), [OpenX4 SDK](https://github.com/open-x4-epaper/community-sdk) (modular X4 components; MIT metadata; transitive audit pending), [Launcher-X4](https://github.com/juicecultus/Launcher-X4) (X4 OTA reported not working), [ESP32Sim](https://github.com/mikroverk/esp32sim) (C3 draft, console-only). Read actual licences, pins and source before use. Simulator success is not hardware qualification.

## Integration gates

Use the existing builder, selftest and privacy gates for web changes. Native pilot must pass install/recovery and measured budgets independently. The ledger and scouting entry points are updated in the integration branch. Merge or reconcile the existing RiffReady app-goals change before updating that file. See the related change request in converge/change-requests. No test of a physical device has been performed.
