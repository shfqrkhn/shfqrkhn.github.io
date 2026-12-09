# PC and real-device tasks

Work listed here needs the owner's physical PC, phones, or microcontrollers. Cloud CI and agents in this repository cannot complete it. Any AI coding agent on that machine (Cursor, Codex, Claude Code, Antigravity, or similar) can pick up a task **cold** using only this repository and public upstream docs.

**Authority:** procedure only. Rule IDs stay in `docs/FRAMEWORK.md` and `docs/PRIVACY.md`.

**Sequence:** finish repository work that can run without the physical device first. Local Codex or another authorized coding agent can then resume from the current `main`, the open PR queue and the native-device plan. Record actual measurements; do not treat a planned task as completed. Optional workstation experiments are last and are not release blockers.

| Read first | Path |
| --- | --- |
| Repo rules and cycle | `AGENTS.md`, `docs/FRAMEWORK.md` |
| Open defects | `docs/BACKLOG.md` |
| Resumption snapshot | `docs/STATUS.md` |
| Hub update cycle | `docs/runbooks/omnevum-update-cycle.md` |
| Playwright pin | `docs/STAGE0-BASELINE.md`, `requirements.txt` |

## Shared setup (every task)

### Clone and Python

```text
git clone https://github.com/shfqrkhn/shfqrkhn.github.io.git
cd shfqrkhn.github.io
```

**Windows (PowerShell)**

```powershell
winget install Python.Python.3.12
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U pip
pip install -r requirements.txt
```

**macOS**

```bash
brew install python@3.12
python3.12 -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -r requirements.txt
```

**Linux (Debian/Ubuntu)**

```bash
sudo apt update
sudo apt install -y python3.12 python3.12-venv
python3.12 -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -r requirements.txt
```

### Build gates (before claiming done)

```bash
python builder/build.py
python builder/selftest.py
```

Use `python builder/selftest.py --no-playwright` only when Playwright is not installed yet; note that skip in the PR. Hub axe smoke (matches CI):

```bash
python site/scripts/check_axe_hub.py
```

### How to record results (all tasks)

1. Reuse the existing owning stream where possible. Open a small PR only when needed. Merge through the repository rules and required checks (M-01, M-03); verify deploy and live smoke before the next merge. Keep the last verified release for rollback.
2. Use a **neutral title**; squash merge only on the repo (V-08, M-11).
3. In the PR body include:
   - `**Stream:**` the workstream name (for example `device-smoke`, `reporadar`, `rebuild`).
   - `**Depends on:**` other PR numbers or `none`.
   - What you ran and the outcome (G-03). No agent run ids in public text (R-04).
4. Fill the repository PR template sections; use `none` with reason where needed (R-03).
5. Never commit secrets, model weights, serial numbers, personal names, or private paths (V-01).

---

## T1. BlipBridge device smoke

| Field | Value |
| --- | --- |
| **Goal** | Load the live hub, install as PWA if offered, open two tiles, then confirm offline reopen. |
| **Why PC** | Physical target browser and PWA install; CI uses headless Linux only. |
| **Repo** | `builder/registry.json` (live routes); built tree after `python builder/build.py` under `site/`. |
| **Branches** | Branch from `main`; optional follow-up PR only. Survey context: draft PR #88. |

**Prerequisites**

| Tool | Windows | macOS | Linux |
| --- | --- | --- | --- |
| Modern browser | Edge or Chrome | Safari or Chrome | Chromium or Firefox |
| Network | Wi-Fi to the public site | same | same |

**Steps**

1. First verify the target has a supported browser and install mechanism. If it does, open `https://shfqrkhn.github.io/`; otherwise record UNSUPPORTED instead of assuming PWA support.
2. If the browser offers install or add to home screen, accept and launch from the icon.
3. Open one **Learning** tile and one **Health habits** tile from the hub catalog.
4. Load each page once online, then enable airplane mode (or disconnect Wi-Fi).
5. Reopen the hub and both pages from cache.
6. At ~390 px width, check hub muted text (`.tg`, `#dt`, section counts `.n`) for horizontal scroll.

**Acceptance**

- Hub and both apps readable without horizontal scroll.
- Offline reopen works; no third-party login (P-07, P-10).
- Note pass or fail per step in the PR receipt; optional screenshot descriptions only (no device serials).

**Unblocks**

- Stronger T-04 evidence; notes for survey intake #88 if the owner adds a hardware page.

---

## T2. Cardputer Zero smoke

| Field | Value |
| --- | --- |
| **Goal** | Same hub smoke on a very small viewport (touch or keyboard). |
| **Why PC** | Sub-320 px hardware; not reproducible on cloud runners. |
| **Repo** | Live hub URL; design tokens in `site/scripts/ui.css`. |
| **Branches** | `main`; docs-only PR if findings change `docs/ANTI-SLOP-DESIGN.md` or BACKLOG. |

**Prerequisites**

| Tool | Windows | macOS | Linux |
| --- | --- | --- | --- |
| M5Burner | https://docs.m5stack.com/en/download | same | same |
| USB driver | Vendor driver for the USB bridge | same | `udev` rules per M5Stack docs if flashing on Linux |
| esptool (optional) | `pip install esptool` in `.venv` | same | same |

**Steps**

1. Confirm the firmware, available browser and recovery route. Do not flash without explicit scope and verified recovery.
2. If a supported browser is present, join Wi-Fi and open `https://shfqrkhn.github.io/`; otherwise record the unsupported capability and evaluate a native path separately.
3. Open the hub and one short guide tile.
4. Exercise **Look** and navigation home if controls are visible.
5. After one successful load, test offline hub open.

**Acceptance**

- Primary navigation reachable; focus ring visible on first control.
- Offline hub still opens.

**Unblocks**

- T-04 matrix gap under 320 px; optional anti-slop screenshot checklist extension.

---

## T3. Blender (AuctionAcademy pipeline)

| Field | Value |
| --- | --- |
| **Goal** | Install Blender (GPL), run procedural art steps in game sources; confirm export matches shipped assets. |
| **Why PC** | GPL desktop tool; not on CI images. |
| **Repo** | `sources/apps/APPS-GAME-AuctionAcademy-v5.1.3.html`; `art/blender/` paths in that source. |
| **Branches** | `main`; do not commit generated binaries unless the owner requests a release PR. |

**Prerequisites**

| Tool | Windows | macOS | Linux |
| --- | --- | --- | --- |
| Blender 5.2.x | `winget install BlenderFoundation.Blender` or https://www.blender.org/download/ | `brew install --cask blender` | `sudo apt install blender` or vendor tarball |

**Steps**

1. Install Blender; record version in the PR receipt.
2. Clone and run shared setup build.
3. Read AuctionAcademy source for export or render commands.
4. Run export; compare format and size to `site/games/` output (no binary commits).

**Acceptance**

- Export completes without error; formats match shipped intent.

**Unblocks**

- Safe AuctionAcademy media refresh; RepoRadar Blender rows stay accurate.

---

## T4. Blender MCP evaluation

| Field | Value |
| --- | --- |
| **Goal** | Trial https://github.com/ahujasid/mcp-for-blender: licence, permissions, egress; adopt or reject for RepoRadar only. |
| **Why PC** | Requires Blender plus local MCP host (T3). |
| **Repo** | `converge/reporadar-ledger.json`; `converge/RADAR.md`. |
| **Branches** | Ledger or docs PR on `main`; no runtime dependency in shipped pages. |

**Prerequisites:** Blender (T3); Python 3.12 venv (shared setup).

**Steps**

1. Complete T3.
2. Clone upstream; follow README for the MCP server.
3. Run one read-only scene query; no production credentials.
4. Record licence, network calls, and uninstall steps.

**Acceptance:** Adopt or reject ledger entry with reason; no new network dependency in `sources/apps`.

**Unblocks:** RepoRadar hygiene; survey PC tool notes in draft #88.

---

## T5. Local LLM host (Ollama or llama.cpp)

| Field | Value |
| --- | --- |
| **Goal** | Verify a local OpenAI-compatible host against PromptPlayground escape-first rules. |
| **Why PC** | Models stay local; not vendored in the repo. |
| **Repo** | `sources/apps/APPS-TOOL-PromptPlayground-v0.6.12.html`; built `site/tools/promptplayground-ai-chat/`. |
| **Branches** | `main`; may relate to rebuild #47 when active. |

**Prerequisites**

| Tool | Windows | macOS | Linux |
| --- | --- | --- | --- |
| Ollama | https://ollama.com/download | `brew install ollama` | Download and verify a pinned official release |
| llama.cpp | Build per https://github.com/ggml-org/llama.cpp | same | same |

**Steps**

1. Install host; pull one small open model.
2. `python builder/build.py`; `cd site && python -m http.server 8080`.
3. Open `http://127.0.0.1:8080/tools/promptplayground-ai-chat/`.
4. Add base URL only through in-app settings; confirm warnings and CSP.
5. Confirm the page works with no host configured.

**Acceptance:** Opt-in connection works; default load stays offline-first.

**Unblocks:** Rebuild documentation; local-host guidance without new page SDKs.

---

## T6. MCP Python SDK (local dev only)

| Field | Value |
| --- | --- |
| **Goal** | Install the official Python MCP SDK in a separate venv; keep it off the deployed site unless O-11 approves a repo pin. |
| **Repo** | `requirements.txt` (no edit without O-11 PR). |

```bash
python -m venv ~/mcp-venv
# Windows: ~\mcp-venv\Scripts\activate
# macOS/Linux: source ~/mcp-venv/bin/activate
pip install "mcp>=1.0,<2"
```

**Acceptance:** Receipt lists version; `requirements.txt` unchanged unless O-11 PR passes.

**Unblocks:** T4; future local preview tools.

---

## T7. Mobile background audio (HumHaven)

| Field | Value |
| --- | --- |
| **Goal** | BACKLOG follow-up: background play on iPhone and Android for HumHaven radio. |
| **Repo** | `sources/apps/APPS-LIFE-HumHaven-v0.1.0.html`; `sources/humhaven/README.md`. |

**Steps:** Open radio route; start playback; background the app; test second OS family if available.

**Acceptance:** Matches spec or gap in `docs/BACKLOG.md` with device family only (no serials).

**Unblocks:** App follow-up O5; not a hub merge blocker.

---

## T8. Repository settings audit (X-04)

| Field | Value |
| --- | --- |
| **Goal** | Verify GitHub settings match X-04 in `docs/FRAMEWORK.md` and `docs/STAGE0-OWNER.md`. |
| **Why PC** | Owner account; agents document drift only (W-01). |

**Steps:** Read Settings and rulesets; compare to X-04; list drift in a neutral docs PR.

**Acceptance:** Drift list or empty pass in PR.

**Unblocks:** Proposed `check_settings.py`; M-08 branch hygiene.

---

## T9. Full Playwright selftest (optional)

| Field | Value |
| --- | --- |
| **Goal** | Run browser shards locally when CI is slow or skipped. |
| **Repo** | `builder/selftest.py`, `site/scripts/test_browser.py`. |

```bash
python -m playwright install --with-deps chromium
python builder/build.py
python builder/selftest.py
```

**Acceptance:** All shards pass or hotfix PR with reproduction.

**Unblocks:** Faster UI PR feedback before merge.

---

## T10. Native Xteink install, recovery and qualification

**Status:** NOT_RUN on physical devices. This is required before claiming native compatibility, not a gate for the existing web PWA.

**Inputs:** current repository `docs/plans/embedded-device-PLAN.md` if merged, official firmware and SDK docs, actual X3 or X4 (ESP32-C3), and a separate X4 Pro profile. Use the current branch and verified source, not a stale firmware binary.

1. Check firmware version, bootloader restrictions, board support, actual flash and available RAM. Read actual upstream and transitive licences and compare the smallest viable native install path with existing firmware. Do not assume arbitrary SD plugins or PWA browsers are supported.
2. Establish a verified backup and restoration procedure; preserve reader data and SD contents. Do not flash locked or unsupported hardware, remove working firmware or change device security settings without the required authority. Stop on an uncertain recovery path.
3. Use a pinned, audited toolchain in an isolated workspace. Build only the approved minimal launcher/reader target. Verify installation, launch without a phone, offline restart, removal and recovery before expanding scope.
4. Record firmware hash, available/peak heap, largest free allocation, stack high-water mark, flash and package size, refresh latency, ghosting, idle/sleep behavior and battery observations. Use one monochrome buffer where possible; no browser engine or arbitrary scripting.
5. Validate physical-button focus, page boundaries, readable text and interruption recovery on each actual target. Verify safe persistence, schema compatibility, and power-loss recovery. Test ProjectPopQuiz only after the platform is qualified, using common web/native behavior fixtures.
6. Record PASS, FAIL, NOT_RUN or UNSUPPORTED for each model and exact build. Keep serial numbers, credentials and user data out of repo, logs and test fixtures.

**Acceptance:** recoverable native installation and independent offline launch, bounded measured resources, valid licence and rollback evidence. Simulator or web tests do not establish native device support.

## T11. Physical PWA and ink-layout smoke

**Status:** NOT_RUN on physical devices. Run after web CI and live deployment pass.

- Web baseline from PR #105: the generated launcher passed Chromium geometry checks at 320, 390, 480, 528, 768, 1024, 1280 and 1900 CSS px. A separate Chromium check found no horizontal overflow with 200 percent text at 320, 390, 528 and 1280 CSS px. Both archive tiles opened their existing routes.
- On supported phones/tablets/desktops, install or open the PWA, test cold start and offline reopen. Test 320, 390, 480 and 528 CSS px or closest available profiles, larger tablet/desktop widths and 200 percent text. Verify keyboard focus, touch targets, no clipping or horizontal scrolling, and readable paper/charcoal themes.
- Confirm active group membership, the collapsed Archive, and direct access to the archived PennyPlanner and SproutScheduler routes; existing data stays recoverable. Do not clear real user data for tests.
- Verify actual update activation and recovery on next cold launch. Use a clean test profile for reset/restore tests.
- Test real device audio separately under T7. Report the exact tested device/browser family and failures, not identifiers.

**Acceptance:** supported physical browser checks pass or a scoped defect is recorded. A browser viewport is not an Xteink native test.

## Out of scope

- Merging unready or held PRs, bypassing required checks, or rewriting history.
- Installing paid or non-OSS tools without O-11 approval.
- Vendoring LLM weights or Blender binaries into git.
