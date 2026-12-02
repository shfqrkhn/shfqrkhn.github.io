# RiffReady Music Practice

**Job:** Offline guitar tab practice with playback, tools, and optional demo scores.

**Group:** Home and Gear (`topic: home`).

**Non-goals:** Accounts, cloud sync, copyrighted tab hosting, network fetches.

## Acceptance criteria

- **AC-1:** Hub lists RiffReady under Home and Gear, not Learning.
- **AC-2:** Four embedded sample tabs (original or public domain) ship in the vendor blob; licence text is visible per sample.
- **AC-3:** Try demo enters isolated storage (`omn.demo.data.*`), runs a keyboard tour via the data engine, and Leave demo wipes demo keys only.
- **AC-4:** Until the frame ships, RiffReady exposes export-then-reset offline (two-step confirm). Reset calls `OmnevumDemo.factoryReset` for demo and app keys. Replace UI when app-frame stream (PR #49) lands.
- **AC-5:** Playback, speed, loop range, transpose, metronome, tuner, and reference tones work offline on samples.

**Storage:** `omn.apps.riffready-music-practice.v1`, `omn.demo.active.v1`, `omn.demo.data.riffready-music-practice.*` (see `sources/rebuild/storage-map.json`).

**Accessibility:** Skip link, labelled icon buttons, dialog tour with Escape and focus on actions.