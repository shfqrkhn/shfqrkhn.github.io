# RepoRadar vendor payloads

Planned offline libraries for RepoRadar rebuild phases (QR device sync, PDF readme extract, spellcheck). Nothing here is wired into the catalogue HTML yet.

See `BUDGET.md` (byte sizes, lazy load, precache policy), `SECURITY.md` (PDF.js CVE-2024-4367, `isEvalSupported: false`), and `LICENSES.md`.

Run from repo root:

```bash
python3 sources/reporadar/fetch_vendor.py          # download when lock or files drift
python3 sources/reporadar/fetch_vendor.py --verify # hash check only; SKIP if no lock (exit 0)
python3 sources/reporadar/fetch_vendor.py --force  # re-download even when lock matches
```

PeerJS is intentionally excluded from this bundle (WebRTC classroom work stays on BlueprintBuddy).