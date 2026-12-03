# BlipBridge Device Companion (held)

Status: apps stream, held branch, no PR until #46 and #53 merge and open PR count is under 20.

Authoritative case, security design, library table and work order: **`docs/rebuild/frame-stream-ideas-hold.md`** on branch `cursor/frame-resource-survey-ideas-9808` (single record; do not duplicate here). RepoRadar holds survey rows.

## Scope (v1 held slice)

One app in Home and Gear (`topic: home`): views **Remote**, **Mesh**, **Deck** only. One pairing flow, one transport abstraction, one simulated backend (usable without hardware), one theme, factory reset, isolated demo, guided tour.

Ship **file** and **QR export** first; sound transfer and camera QR scan are lazy placeholders until pins are measured. **Live transports stay off** until owner device spike passes (see frame doc order 1).

## Backlog (inside this app only)

Infrared sweep, sensor lab, radio scanner, NFC and sub-GHz lab, team map, notes sync, camera viewfinder, remote desktop; connection state machine; remote library; stale cards; animated QR share; word-code pairing; mesh freshness UI. No terminal, package install, or Meshtastic in v1.

## Daemon

Separate MIT component, not in this repo artifact; no binaries committed.