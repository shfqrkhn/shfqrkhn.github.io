# RepoRadar vendor payloads

Planned offline libraries for RepoRadar rebuild phases (QR device sync, PDF readme extract, spellcheck). Nothing here is wired into the catalogue HTML yet.

Run from repo root:

```bash
python3 sources/reporadar/fetch_vendor.py
python3 sources/reporadar/fetch_vendor.py --verify
```

PeerJS is intentionally excluded from this bundle (WebRTC classroom work stays on BlueprintBuddy).