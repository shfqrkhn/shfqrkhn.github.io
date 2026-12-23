# ESP32-C3 X3/X4 Native Pilot Qualification Runbook

Status: `NOT_RUN` (no physical X3, X4, or X4 Pro hardware test has been run).
Device qualification order: `ND-01` through `ND-06` (the plan file is not in the repo yet).

This runbook governs local hardware qualification for the ESP32-C3 X3/X4 native pilot. Complete cloud gates, merge, and web deployment before touching physical devices. Simulator runs do not count as hardware qualification.

## 1. Pre-Flash Recovery Verification Gate (`ND-01`, `ND-06`)

Never flash a locked unit or any device without a verified recovery path. Treat X4 Pro as a separate hardware target; do not assume cross-device parity between X3, X4, and X4 Pro.

Complete every step before writing any custom image:

- [ ] Confirm the target board is unlocked and exposes a documented recovery or bootloader entry path.
- [ ] Capture and verify a full backup of stock flash partitions locally (never commit dumps or device identifiers to git).
- [ ] Record hardware revision, flash size, RAM size, and panel controller model without serial numbers, MAC addresses, or owner details.
- [ ] Prove stock firmware restore from backup works cleanly on the same unit.
- [ ] Confirm Wi-Fi and Bluetooth remain disabled by default in the pilot build (`ND-04`).
- [ ] Confirm clean uninstall and rollback return the device to its pre-pilot state (`ND-05`).

## 2. Third-Party SDK and Firmware Licence Audit (`ND-06`)

No runtime licence exception is permitted. Read the primary `LICENSE` file, source headers, transitive dependencies, and pin definitions before adopting any research lead.

| Lead | Upstream Scope | Risks Noted (2026-12-09) | Audit Status |
| --- | --- | --- | --- |
| CrossPoint Reader | X3/X4/X4 Pro firmware | SD plugins limited to firmware operations; locked-device risk | `NOT_RUN` |
| OpenX4 SDK | Modular X4 components | MIT metadata listed; transitive dependency audit pending | `NOT_RUN` |
| Launcher-X4 | X4 launcher | X4 OTA reported not working | `NOT_RUN` |
| ESP32Sim | ESP32-C3 draft simulator | Console-only; does not qualify physical display or power | `NOT_RUN` |

Required checks before adopting any third-party component:

- [ ] Verify top-level licence text matches repository metadata and is OSI-approved permissive or compatible with static firmware distribution.
- [ ] Audit every vendored driver, font, and HAL file for transitive licence obligations or proprietary blobs.
- [ ] Verify GPIO pin mappings against the measured board revision before powering the e-paper panel.
- [ ] Confirm no hidden network call, telemetry endpoint, or default Wi-Fi enable exists in startup code.

## 3. Hardware Measurement Log (`ND-04`)

Target constraints: single monochrome framebuffer where supported, no duplicate full-screen buffers, bounded allocations, microSD streaming via `pmquiz.idx` and `pmquiz.dat` (largest single record: 1,199 bytes across 1,774 questions), event-driven refresh, Wi-Fi off by default, and initial additional working memory below 32 KiB.

Do not record serial numbers, MAC addresses, or personal data in this table.

| Metric | Target / Budget | X3 / X4 Measured | X4 Pro Measured | Notes |
| --- | --- | --- | --- | --- |
| `peak_heap_bytes` | < 32,768 additional working RAM | `NOT_RUN` | `NOT_RUN` | Measure during microSD record seek + render |
| `largest_free_block` | No progressive fragmentation over 500 seeks | `NOT_RUN` | `NOT_RUN` | Record before and after 500 question transitions |
| `stack_high_water` | Safe margin on main and IO tasks | `NOT_RUN` | `NOT_RUN` | Capture via FreeRTOS high-water mark |
| `flash_bytes` | Fits app partition with rollback slot | `NOT_RUN` | `NOT_RUN` | Record binary size and partition layout |
| `refresh_ms` | Event-driven monochrome partial/full refresh | `NOT_RUN` | `NOT_RUN` | Measure button press to settled panel update |
| `power_loss_recovery` | Zero log corruption across forced power cuts | `NOT_RUN` | `NOT_RUN` | Verify atomic write-and-rename checkpoint recovery |

Additional required field logs (also `NOT_RUN`):

- Battery drain during idle sleep and active 30-minute quiz sessions: `NOT_RUN`.
- Cold offline restart restoring last active question and review log checkpoint: `NOT_RUN`.

## 4. Generating MicroSD Content Fixtures

Generate `pmquiz.idx`, `pmquiz.dat`, and `pmquiz_parity.json` on the host before copying the `.idx` and `.dat` files to microSD:

```bash
python -m native.exporter.export_pmquiz --out build/sd-pmquiz
python -m unittest native/exporter/tests/test_export_pmquiz.py -v
```

Verify that native question lookups, answer checking, and FSRS-5 due-date replay match `pmquiz_parity.json` before advancing past step 1 of the rollout.

## 5. Power-Loss Atomic Write Test (`ND-05`)

Run this sequence on physical hardware before declaring `power_loss_recovery` as `PASS`:

1. Start a session, answer at least 5 questions, and write a checkpoint to a temporary file followed by fsync and atomic rename.
2. Cut power repeatedly during checkpoint writes (at least 10 trials) and reboot offline.
3. Confirm either the previous complete checkpoint or the new complete checkpoint loads cleanly, with zero truncated JSON/binary records and no silent destructive merge.

## 6. P1 Native Pilot Rollout Order

Advance to the next app only after the preceding slice passes install, recovery, parity fixtures, and measured memory/refresh budgets on physical hardware:

1. `ProjectPopQuiz` (`pmquiz`): single-question microSD streaming (`pmquiz.idx` / `pmquiz.dat`), choices, scoring, and FSRS-5 review checkpoint parity.
2. `BalanceBuddy`: static chapter reader, pagination, and bookmark checkpoint.
3. `TickleTodo`: bounded task list, toggle/add/edit, atomic local persistence, and focus timer.
4. `FlexxFiles`: set/rep workout logger and barbell plate calculator with bounded history.
5. `RecipeRolodex`: recipe reader, servings scaling, and kitchen timers.
