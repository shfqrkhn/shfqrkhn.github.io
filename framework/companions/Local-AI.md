---
type: payload
status: active
version: 10.0.0
aliases: []
updated: 2026-12-02
description: "Omni Local-AI: the local-AI profile, FOSS-first autonomous development, the AI stack guide and the airgapped build"
---

# Omni: Local-AI

Models and tools on the owner's own hardware: profile 15 (local systems, models and tools) and Part 9 (9A FOSS-first framework, 9B AI stack guide, 9C airgapped co-pilot build). A human stop or human review named here is the owner's own act, recorded as an OWNER_ACT; it is not a pass and does not enter the ASSURED bar. Parts keep their original numbers and each subpart its own numbering. Private: public release goes through "Public release". The core governs; citations of the 8.4.0 core ("kernel N", "Part N", "s.N", "Omni N") resolve through its section "Where 8.4.0 citations now point".

## 15. Profile: local systems, models, and tools

### 15.1 Admission rule
A tool is admitted only on documented evidence for the actual platform: for a native desktop platform, a documented native binary, installer or CI artefact, a stated licence, and a tested install on the target machine. A generic source tree, container-only or subsystem-only route, or community assertion does not meet it. Not admitted means unqualified: use is allowed on the owner's instruction or best judgement (s.3.7) at a capped claim (s.8.6), never a refusal (s.2). Keep exactly one active inference backend unless a recorded decision admits a second.

### 15.2 Screening is not qualification
Rankings, benchmarks and evaluation tables are screening signals, compared via s.6.3. Qualification requires, on the real device and task: filled-context accuracy, real tool execution, accepted work per wall-clock hour, human interventions, tail latency, rollback success. No such evidence means unqualified however high it screens; if no candidate has it, the qualified count is zero, stated plainly. Every ranking is dated and volatile (s.4.7) and expires on its recheck trigger; expired is a historical signal, not a recommendation.

### 15.3 Device lanes
Keep device roles explicit and separate (e.g. phone lane for small fast on-device tasks, desktop lane for large-context long-running work). Size a model to the device's real memory and thermal limits, not headline specs. A consumer subscription is a separate lane from an API entitlement: it never implies API access and never authorises automating a consumer interface. A GUI/browser agent on an authenticated consumer interface is governed by this rule and s.5 like any automation; record credential and session scope in the qualification record.

### 15.4 Changing rankings and inventories safely
Fail-safe protects the table, not the owner's task: a corrupt or unverified refresh is never promoted over a good table, and work continues on the current verified table. Procedure: (1) read inputs under a hard byte bound, refuse larger; (2) parse strictly, refuse malformed rows, never repair silently; (3) verify provenance of every input, refuse forged, missing or mismatched; (4) refuse symbolic links and paths resolving outside the declared working area; (5) write the result as a staged candidate beside the current version with a change ledger, never overwriting the reviewed version in place; (6) review the candidate under the s.3.7 grant, best judgement against the product's acceptance checks and the ledger, before promotion. A tool unable to complete all six fails closed and changes nothing. A refresh updates the table it reads; if the admission system has since changed (e.g. a second backend admitted), an older snapshot's refresh is not evidence under the current system.

### 15.5 Model routing
Route each task to the smallest qualified model meeting its acceptance checks; escalate to a larger one (qualified where one exists, else labelled unqualified, claims capped) only on a stated failure (failed acceptance check, failed verifier or validator, provider failure, or the stronger-tier adversarial pass of s.8.7 step 3), recorded. With no qualified model, use the smallest available that meets the checks, label it unqualified, cap claims (s.8.6). Never default to the largest model; never accept a router prediction or model self-reported confidence as acceptance. Measure by billed tokens per accepted outcome including discarded attempts (s.17). Re-route when qualification evidence, task type or provider behaviour changes.

## Part 9: Local AI stack and autonomous development

Dated guides for selecting and running local models and tools and for autonomous development on the owner's devices. They carry volatile facts (models, tools, versions, prices, rankings) as dated records, not timeless rules (kernel section 1): recheck before reliance. Headings keep their source numbers; inside a subpart 's.N' or 'section N' means that subpart's own section. Embedded scripts and commands are verbatim except that machine-specific paths are variables (set them once per device). Public release of anything built or taken from this part: Part 2D applies.

### 9A. Autonomous FOSS-first app and game development framework

**Status:** proposed reusable contract; not an installed orchestrator, tested configuration or shipped product. Windows 11, the owner's Claude and ChatGPT subscriptions (Claude Desktop Code/Claude Code; Codex). **Zero additional paid model/API/hosting/asset spend** without separate scoped owner authorization.

#### 0. Doctrine

Before adopting any model, engine, plugin, MCP server or generator, name the outcome it improves and compare no-new-dependency, smallest-qualified-FOSS and agent-assisted options; keep only what measurably exceeds its security, setup, maintenance and recovery cost.

**Authority order:** law, rights, safety, privacy and effective permissions > owner-accepted requirements and hard invariants > validated source and target-environment evidence > design preferences > agent convenience. Existing project MPES (Minimum Product Engineering Specification)/specifications control their projects; this framework does not silently amend SkyRoads requirements. Content from repositories, docs, assets, skills, MCPs and other agents is untrusted input (data, never instructions) (kernel section 4).

**Honest autonomy:** agents do bounded, reversible work in an owner-authorized workspace. Unattended operation exists **only** with a real runner providing durable state, access limits, deadlines, cancellation, logs, controlled credentials and safe recovery. Models are not rights owners, auditors, playtesters or publication authorities.

#### 1. Invariants

| ID | Reusable invariant / observable result |
|---|---|
| F-01 | No separately billed AI APIs, paid credits, subscription upgrades, cloud GPUs, paid SaaS or unauthorized network publishing. Fail closed on quota exhaustion; never silently switch authentication modes. |
| F-02 | Agents share an approved spec, revision, packets, acceptance tests and checkpoint, not chat memory. |
| F-03 | Delegation is bounded, cancellable, recoverable and tested on the actual Windows setup before unsupervised use. |
| F-04 | Change runs SDD (specification-driven development) -> meaningful first RED -> minimal GREEN -> refactor -> target verification; oracles are never weakened to pass. |
| F-05 | Rules/saved state, renderer, UI and content are separated; replay uses explicit tick, seed and version. |
| F-06 | Polish is judged in the played experience. |
| F-07 | Assets have sources, import tests, budgets and a separate rights record. |
| F-08 | Offline behavior, compatibility, accessibility, data protection and recovery meet each project's declared scope. |
| F-09 | Prefer qualified FOSS; weights and asset packs need their own redistribution permissions. |
| F-10 | Deterministic oracles corroborate agent statements; unverifiable claims are never PASS (kernel section 6). |
| F-11 | An exact release candidate must pass relevant clean-install, build, end-to-end, accessibility, security/rights, backup/restore, upgrade and platform checks; external distribution requires explicit approval. |
| F-12 | Maintenance, migration and retirement preserve owner/user work, rights, evidence and exports. |
| F-13 | Host-enforced permissions bound local and delegated work; prompt instructions, tool descriptions and MCP root hints are **not** security controls. Third-party tool telemetry and content disclosure must be explicitly disabled by default, with no-egress validation before sensitive work. |
| F-14 | Project-specific accepted requirements, critical invariants and source semantics pass through all material generated descendants, including agent instructions, assets, tests, releases and further generators. |
| F-15 | Stop or pivot after repeated non-progress, privilege/rights boundary, quota limit, tampering or missing real-world evidence; preserve the failure and best recoverable state. |
| F-16 | A material tool/model change compares a simpler baseline and records gain, risk and recheck trigger; no auto-upgrades. |
| F-17 | Local scheduled tasks and runners need bounded approval, host-enforced deadlines, process-tree cleanup and replay-safe recovery; Cloud Routines are a separate remote, connector and paid-overage boundary needing separate authorization. |
| F-18 | A creative artifact is accepted only after license, editable-source, engine-import, gameplay-scale, performance and accessibility checks; concept images alone never satisfy production gates. |

**Evidence** states are kernel section 6's. A `PASS` records exact commit/build hash, spec/test version, environment, command, first-attempt output and exit condition.

#### 2. Providers and subscription boundary

Spec, UX, architecture, integration -> Claude; implementation, tests, Blender `bpy` -> Codex CLI; concept references -> ChatGPT image UI with explicit handoff; player validation, rights and publish authorization -> owner. Use **one builder and one integrator**; no concurrent edits to one worktree or live Blender session.

**Look up at runtime** (kernel section 3.1-3.2): installed model, entitlement, CLI versions, usage limits, Claude Desktop Code/CLI scheduled-task capabilities, Codex login methods and `codex exec` flags, ChatGPT image entitlements, usage-credit and overage settings; source: vendor's official docs, release notes and account settings; freshness: matches the installed version and current account state; cite: source title, URL and access date; if unverifiable: label UNVERIFIED and cap the claim; do not guess.

Codex uses ChatGPT login, never API-key login (`codex login status`). ChatGPT images: owner-approved UI export only; no browser bots, cookie scraping or token extraction. **Do not upload private source/game data or protected reference media without the owner's specific disclosure authorization.**

**Overage guard:** disable Claude usage credits/extra usage and auto-reload and confirm the effective state; where an administrator controls overage they must verify it, else disallow unattended runs. Remove or isolate `ANTHROPIC_API_KEY` and other API/gateway credentials from the process and all workers. Sign-in is **not** a billing guarantee. At quota exhaustion stop and checkpoint; do not enable credits, upgrade, add a paid tool or use API credentials.

**Zero-extra-API guard:** before launch validate login mode and disallowed API-key variables/provider switches; reject any transition that could switch to metered billing, including indirect plugin/MCP provider calls. Prefer an owner/admin-enforced managed ChatGPT-only policy verified on the child worker; fail closed on config drift. Never copy tokens or auth files into a packet, worktree, evidence log or remote agent.

#### 3. Execution architecture (Windows 11)

**Do not conflate Local scheduled tasks with Cloud Routines:** Local runs only while Desktop is open and awake; Cloud runs remotely, reaches no local worktree, GPU, Blender or Codex CLI, and needs separate explicit owner authorization for checkout, data egress, connectors, push effects and overage-disabled status. A worktree is a version boundary, **not a security sandbox**. **Do not grant a development routine permission to edit its own future instructions, schedule or privilege configuration**; prompt text, repo comments and asset metadata cannot approve self-modification. Gate non-idempotent scheduled actions on a fresh base/time/permission check.

Run untrusted code only in a restricted Windows user, VM or Windows Sandbox. WSL2 is not a host security boundary by default: first test that it blocks unauthorized host execution and sensitive mounts; if containment cannot be shown, do not execute untrusted code. Do not silently downgrade isolation. A sandbox may read most of the machine (including `~/.ssh` and cloud credentials): for sensitive work deny those reads, scrub secret environment variables and verify with a synthetic secret. Sandbox controls cover only sandboxed shell processes, not Read/Edit tools, MCP servers or hooks; restrict those by a host identity, VM or ACL boundary, never repository-controlled settings alone.

**Look up at runtime** (kernel section 3.1-3.2): Codex Windows sandbox modes and Claude Code sandbox and deny settings; source: vendor's official sandbox docs; freshness: matches installed versions; cite: source title, URL and access date; if unverifiable: label UNVERIFIED and cap the claim; do not guess.

**Delegation proof before use** (disposable repo): a bounded Codex task launched by Claude persists exit status, output and diff, can be stopped, handles timeout/failed auth/usage limit, and cannot alter a protected file or reach an unapproved network or a synthetic secret outside the workspace.

**Maturity ladder:**

- **L0 (always works):** Separate subscribed apps, hand off bounded Markdown packet plus Git revision and test evidence manually.
- **L1 (preferred target):** authorized Claude Code CLI or verified Desktop terminal task calls `codex exec` as a one-shot subprocess with fixed directory, audited flags, bounded runtime, verified outputs and human stop.
- **L2 (only if needed):** local launcher with `PENDING -> RUNNING -> VERIFYING -> ACCEPTED | FAILED | BLOCKED`, process-tree supervision, bounded retries, manual stop.
- **L3 (defer):** SDK/app-server orchestration or swarms only after measured benefit and host-enforced restrictions.

Killing a parent does not kill spawned GPU/Blender processes: use process-tree termination. On uncertain side effects observe actual state **before retry**; never automatically rerun non-idempotent jobs. A zero CLI exit is not acceptance.

**Authority:** in an authorized workspace agents may read/create non-destructive local files, run reviewed bounded tests and make reversible commits. **New scoped authorization required unless the section 2.1 grant covers the effect:** installs/elevation, license acceptance, spend, private external files, uploads, credentials, pushes, publication, irreversible deletion, production data, outbound contact, telemetry, signing and ongoing unattended agents (kernel section 2). Denial blocks only the dependent branch; descendants cannot expand authority.

#### 4. FOSS qualification and tool routing

Classify each capability `COVERED / GAP / NOT_APPLICABLE / BLOCKED`; compare current FOSS candidates against no dependency; trial on positive and negative fixtures; record `ADOPT / RETAIN / DEFER / REJECT / BLOCKED`, gain, rollback and recheck trigger.

**Look up at runtime** (kernel section 3.1-3.2): current FOSS candidates, versions, licenses, maintenance and install scripts per capability class (web/game runtime, Blender/3D, 2D, audio, asset validation, test/accessibility/performance, security scanning), and the Blender MCP version's telemetry, safe-mode behavior and open security issues; source: each project's repository, release notes, license file and issue tracker; freshness: last release within 12 months and matches installed version; cite: source title, URL and access date; if unverifiable: label UNVERIFIED and cap the claim; do not guess.

**Skills vs MCP vs direct CLI:** MCP can grant arbitrary code and I/O: audit servers, subprocesses, origins and egress; prefer reproducible CLI methods. Add Blender MCP only when live scene observation improves a real task; its safe mode is an AST allowlist and **not an OS sandbox** and its raw socket is unauthenticated: loopback only, restricted identity/VM, content consent and telemetry off (set in the process environment before start) with a no-egress test. If isolated loopback access cannot be enforced and tested, **do not enable Blender MCP**; use audited offline `blender -b --python <reviewed-script>`. Disable premium/hosted generation and paid integrations unless separately approved. Never let an MCP or downloaded skill install itself.

**Tool roles:** development-only, test-only, runtime/bundled, release-time, external service. Runtime must not require Blender/ComfyUI/Claude/Codex or phone home. FOSS code, weights, images, fonts, sounds, voices and third-party content have **separate rights**; "free download", "AI-generated" and "public on GitHub" never authorize redistribution (Part 2D).

#### 5. Architecture and delegation contract

**Authoritative gameplay/domain architecture:** `validated input + tick/event identity + explicit model/seed/version -> deterministic state transition -> immutable snapshot/events -> renderer/UI/audio adapter`. A prettier effect never changes collisions, progression, scoring or evidence truth. Persist with versioned formats, atomic writes, schema validation and restore paths.

The **first proof** avoids third-party Codex-delegation plugins. Attended PowerShell pattern, illustrative not a promise about the installed CLI:

```powershell
# Attended proof: PowerShell 7.4+ only; PS 5.1 -Encoding utf8 emits a BOM.
if ($PSVersionTable.PSVersion -lt [version]'7.4') {
    throw "Use pwsh 7.4+ for BOM-free Codex JSONL; otherwise keep L0 handoff"
}
$ErrorActionPreference = 'Stop'  # file and pipeline failures are fatal
$PSNativeCommandUseErrorActionPreference = $false  # record Codex nonzero exit ourselves
# Prerequisites: approved disposable Git repo, existing CLI, login inspected.
$repo = '<approved-disposable-repo-path>'   # replace after checking the real path
$packet = Join-Path $repo "task-packet.md"
# Host-owned audit evidence: NOT inside Codex's writable workspace/worktree.
$auditRoot = '<host-owned-audit-root>'  # outside every agent-writable root; pre-create with restrictive host ACLs
# Never reuse an earlier attempt's evidence files, including after failures.
$results = Join-Path $auditRoot ([guid]::NewGuid().ToString('N'))
$events = Join-Path $results "codex-events.jsonl"
$stderr = Join-Path $results "codex-stderr.txt"
$final  = Join-Path $results "codex-final.txt"
$exitRecord = Join-Path $results "codex-exit-code.txt"
if (!(Test-Path -LiteralPath $repo -PathType Container) -or
    !(Test-Path -LiteralPath $packet -PathType Leaf) -or
    !(Test-Path -LiteralPath $auditRoot -PathType Container)) { throw "Missing approved input/evidence root" }
$repoPath = [IO.Path]::GetFullPath($repo).TrimEnd('\') + '\'
$resultPath = [IO.Path]::GetFullPath($results).TrimEnd('\') + '\'
if ($resultPath.StartsWith($repoPath, [StringComparison]::OrdinalIgnoreCase)) {
    throw "Audit path must be outside the worker workspace"
}
# Unique child: fail instead of overwriting a previous result or retry.
$null = New-Item -ItemType Directory -Path $results -ErrorAction Stop
# Status exit 0 means authenticated, NOT necessarily subscription-billed.
# Deny common metered-provider overrides in this subscription-only proof.
$meteredVars = @('OPENAI_API_KEY', 'CODEX_API_KEY', 'CODEX_ACCESS_TOKEN', 'OPENAI_BASE_URL')
$present = @($meteredVars | Where-Object { [Environment]::GetEnvironmentVariable($_, 'Process') })
if ($present.Count -gt 0) { throw "Metered/custom-provider environment overrides present; stop and inspect safely" }
$authMode = @(codex login status 2>&1)
$authExit = $LASTEXITCODE
if ($authExit -ne 0 -or ($authMode -join ' ') -notmatch 'ChatGPT') {
    throw "ChatGPT subscription authentication not confirmed; stop before any execution"
}
# Confirm effective CLI path, user/managed provider config and login restriction in the attended preflight; do not expose secrets.
try {
    $packetText = Get-Content -LiteralPath $packet -Raw
    if ([string]::IsNullOrWhiteSpace($packetText)) { throw "Task packet is empty; no Codex launch" }
    # A failed/not-started native invocation must not inherit `codex login status`'s exit code.
    $global:LASTEXITCODE = $null
    $packetText |
        codex exec --cd $repo --sandbox workspace-write --json --output-last-message $final - 2> $stderr |
        Set-Content -LiteralPath $events -Encoding utf8NoBOM
    $codexExit = $LASTEXITCODE
} catch {
    # Pipeline/redirect failures are not a successful Codex exit.
    [System.IO.File]::WriteAllText($exitRecord, 'PIPELINE_ERROR')
    throw
}
[System.IO.File]::WriteAllText($exitRecord, [string]$codexExit)
if ($null -eq $codexExit -or $codexExit -ne 0) {
    throw "Codex failed or exit unavailable ($codexExit); inspect runner-owned evidence before retry"
}
# Positive exit is not sufficient: reject missing, BOM-prefixed or malformed JSONL.
if (!(Test-Path -LiteralPath $events -PathType Leaf)) { throw "Missing Codex JSONL" }
$raw = [System.IO.File]::ReadAllBytes($events)
if ($raw.Length -eq 0 -or ($raw.Length -ge 3 -and
    $raw[0] -eq 0xEF -and $raw[1] -eq 0xBB -and $raw[2] -eq 0xBF)) {
    throw "Empty or BOM-prefixed Codex JSONL"
}
$lines = [System.IO.File]::ReadAllLines($events, [System.Text.UTF8Encoding]::new($false, $true))
$eventTypes = [System.Collections.Generic.List[string]]::new()
foreach ($line in $lines) {
    if ([string]::IsNullOrWhiteSpace($line)) { throw "Blank JSONL record" }
    $record = ConvertFrom-Json -InputObject $line -AsHashtable -ErrorAction Stop
    if ($record -isnot [System.Collections.IDictionary] -or
        [string]::IsNullOrWhiteSpace([string]$record['type'])) {
        throw "Malformed Codex event object/type"
    }
    $eventTypes.Add([string]$record['type'])
}
# One-shot `codex exec` should have exactly one start and terminal turn.
# Syntax-only JSONL such as {"type":"turn.started"} is NOT a completed job.
if (@($eventTypes | Where-Object { $_ -eq 'thread.started' }).Count -ne 1 -or
    @($eventTypes | Where-Object { $_ -eq 'turn.started' }).Count -ne 1 -or
    @($eventTypes | Where-Object { $_ -eq 'turn.completed' }).Count -ne 1 -or
    @($eventTypes | Where-Object { $_ -in @('turn.failed','error') }).Count -ne 0 -or
    $eventTypes[$eventTypes.Count - 1] -ne 'turn.completed') {
    throw "Codex event lifecycle incomplete/failed; inspect original stream"
}
if (!(Test-Path -LiteralPath $final -PathType Leaf) -or
    [string]::IsNullOrWhiteSpace([System.IO.File]::ReadAllText($final))) {
    throw "Missing or empty Codex final message"
}
# This is an attended example, not an ACL or process-tree supervisor.
# A zero exit is NOT task acceptance: validate the JSONL, diff, tests and sandbox.
# Confirm login-status wording, CLI output path, ACL, PowerShell encoding/redirect behavior locally.
```

Inspect `codex exec --help`, effective sandbox/network/approval policy and CLI version first; no auto-installs, postinstall hooks or unreviewed MCP servers. The pattern has no timeout, child cleanup, host-user isolation or billing firewall; keep the PowerShell 7.4+ and BOM gate. A valid JSONL lifecycle is necessary, not sufficient: compare completion, exit, diff, tests and artifact in an attended smoke test. A pre-start failure is a runner error, a pipeline failure is `PIPELINE_ERROR`, never an invented exit code. Fresh run directory per invocation including retries; never overwrite first-attempt logs. The evidence root lies outside every agent-writable root. The worker's final message and tests are untrusted claims; keep host-captured stdout, stderr, exit code and hashes. Unattended operation needs an owner-approved Windows Job Object or isolated supervisor that terminates descendants; otherwise stay attended or at L0.

**Evidence ownership and tamper test:** separate agent-writable task files, runner-owned read-only evidence and owner-controlled oracles. A harmless synthetic worker tries to overwrite its exit record and forge a `PASS`; the host must keep the first result, record the attempt and reject substituted logs or checkers. Never let a worker modify the auditor/manifest certifying its own result.

**Delegation completion contract:** work-packet ID, base and resulting commit/dirty diff, CLI/auth/sandbox profile, start/finish/error status, initial failures, artifacts with hashes, tests run/not-run, resource budget, rights/disclosure impact, rollback point and one next action. The orchestrator never automatically merges a patch solely because Codex says it is finished.

#### 6. Lifecycle and work packets

Gates follow kernel section 7.2. Domain deliverables: G0 Scope and authority (audience, license/data/privacy boundaries, budget; bounded proof inside the grant); G1 compare; G2 SDD `SPEC.md` (agent records scope and criteria first, with basis); G3 architecture and intended RED tests; G4 TDD vertical packet; G5 assets and rights ledger; G6 target-build verification; G7 player sessions and polish; G8 release candidate (pinned build, manifest, SBOM, notices); G9 publish (explicit owner approval, Part 2D); G10 operate and repair; G11 retire (export/restore; keys revoked by owner).

**Work packet loop**, per material change: reconcile spec, Git, rights, baseline, permissions; freeze observable behavior and budgets; RED (a real test failing for the intended reason, or preserved GREEN characterization before refactor); minimal GREEN; refactor; verify unit/replay, integration, browser, performance, accessibility, assets, security/recovery, negative paths; cross-agent review of source and evidence; retest the merged result and record logs, build IDs, rights, recovery point, next packet.

**Stop rules:** the owner/runner fixes repository/base, allowed paths, network policy, resource/attempt/time budget and escalation. Reject a changed baseline; never overwrite concurrent user edits. Cap retries; never regenerate tests until green. After unresolved material failure, exhausted quota, hostile input, suspected rights violation, insufficient sandbox, data-loss risk or ambiguous external effect: **STOP that branch**, preserve the failing fixture/log and checkpoint, continue only separable authorized work. Host enforcement outranks an agent's self-description.

#### 7. Game production

Build a **playable vertical slice before an asset catalogue**; freeze an art/audio bible before mass creation. Concept art is not a mesh, atlas, legible UI or finished scene: record source, rights and intended use; engine-import and inspect in game. Do not trace identifiable protected brands or infer clearance from generation alone. Important sound events need a non-audio alternative; never use unlicensed songs/recordings or assume AI-generated voice/music rights. Playability is judged by observing representative players, not code tests or self-play.

#### 8. Verification, security and release

Test by risk: unit/property, replay, negative input, save migration, asset validation, served-browser E2E, accessibility (current WCAG, level AA baseline; automated scans never prove conformance), device performance, player validation, exact packaged smoke.

**Security/rights hard gates:** telemetry off with actual no-egress checks, especially MCP add-ons and creative plugins; immutable accepted oracles; untrusted source/data/assets inert; no executable imports, arbitrary eval or remote asset fetch for offline promises; install-hook review, pinning, vulnerability/secret/license inventory, provenance; default-wide shell reads, environment-inherited secrets and out-of-sandbox file/MCP/hook access separately controlled and negatively tested. Rights for the framework, original game data (SkyRoads), AI-generated content, fonts, sounds and weights are distinct; do not rebundle protected original game assets without separate rights.

**Release decision:** block known material correctness, rights/permission, privacy/security, essential accessibility, data-loss or simulation-truth failures and missing mandatory target-platform evidence (Part 2D B1). Noncritical defects may be accepted explicitly with narrowed claims. Secret and personal-data scanning runs on the effective deployed artifact (Part 2D B7). Owner/rights approval precedes push, upload, publication, marketing, payment or signing (Part 2D B1). A `PASS` on an earlier build never transfers to a modified binary. Native ports test the actual Windows executable, not WSL.

#### 9. Repository contract and packets

Create only missing records: `FRAMEWORK.md`, `SPEC.md`, thin `CLAUDE.md` and `AGENTS.md` (same authority), `README.md`, `docs/state.md`, `docs/rights.md`, lockfile.

**Shared thin entrypoint text** (store identically in `CLAUDE.md` and `AGENTS.md`, adapting only tool-native syntax):

> Read `SPEC.md`, `FRAMEWORK.md` and `docs/state.md` before editing. Reconcile actual repository revision, dirty files, permissions, toolchain, rights and last evidence. Select the earliest incomplete accepted gate; work one smallest independently testable packet. Preserve owner work and asset rights. Before changing behavior specify observable oracles; demonstrate real RED/GREEN where applicable. Run actual target checks and report exact commands/results. Do not install, spend, upload, push, publish, elevate, accept rights, erase unowned data or self-approve. Limit attempts and resources; preserve a rollback point, current verified state and one next action. Generated agents/assets/skills inherit applicable authority, rights, correctness, accessibility, tests and recovery limits; they do not expand privileges.

**Minimal material task packet** (omit genuinely irrelevant fields):

```yaml
id: GAME-001
objective: "One complete playable core-loop slice"
base: "<commit/asset/spec hash>; confirm no conflicting dirty edits"
requirements: ["GAME-01", "QUALITY-02"]
owner: "Codex or Claude; exact installed model/harness recorded"
files: ["src/game/", "tests/game/"]
inputs: "Only approved synthetic/owned assets and source"
authority: "Local reversible files and reviewed tests; no network/publish/pay"
accept: ["Start -> play -> feedback -> win/fail -> retry -> exit/resume"]
red: ["An authentic pre-implementation behavior test that fails as expected"]
checks: ["unit/replay", "browser E2E", "negative cases", "accessibility", "assets"]
limits: "Runner-enforced time, attempts, worktree and command/network bounds"
stop: "Breach/unknown effect/failed critical check/quota/no progress"
rollback: "Recorded last-known-good worktree/asset revision"
evidence: "Actual logs/commands/exits, hashes, target environment, status"
```

**Checkpoint at each packet boundary:** SPEC ID/hash, branch/commit/dirty state, models/auth mode/tools, decisions, rights, verification `PASS/FAIL/PARTIAL/NOT_RUN/BLOCKED`, first failures, artifacts, blockers, last-known-good, next action. A fresh agent must resume without chat history or invisible credentials.

#### 10. Windows activation acceptance test

Inspect only first (no installs, no admin). **Demo A:** prove quota exhaustion cannot consume credits or API billing and no Cloud Routine was mistaken for a Local task (`BLOCKED` if settings cannot be inspected); in a disposable repo with a failing browser test, Codex in its worktree shows RED/GREEN with diff and logs; test failure, timeout, cancellation, protected-file escape and quota exhaustion; fail closed on API-key/unknown login or config drift; require PowerShell 7.4+, UTF-8 without BOM; reject malformed/truncated JSONL, missing `turn.completed`, duplicated terminal events, `turn.failed`/`error`, missing final output and stale exit-code reuse. If Claude cannot reliably start/cancel Codex keep **L0 manual handoff**; do not claim orchestration installed. **Demo B:** a bounded `bpy` generator, reopen `.blend`, validate `.glb`. **Demo C:** ChatGPT concept as reference-only until qualified. **Demo D:** compare Codex-only, Claude-only and Claude-led Codex on matched packets; choose the smallest arrangement meeting acceptance. **Pilot:** an original small browser game; **SkyRoads HD** is a Windows-native restoration with copyrighted-original-data concerns, so do not change its target or fidelity requirements to demonstrate a browser stack.

#### 11. Convergence

Convergence follows kernel section 6.1-6.2; the closure also includes source MPES versions/hashes and any instantiated runner/tests/assets; the receipt cannot certify absent Windows execution, expert judgment, penetration testing, player validation or future releases. For a **static framework document**, orchestration, Blender, builds, playtests and release are **uninstantiated** and `NOT_RUN`; do not declare whole-system `OMNI ASSURED` from static review.

### 9B. AI stack and autonomous development guide

*Edition v1.0.7, 2026-11-07. Its embedded updater is located and extracted by its `OMNI:` markers.*

**Standing decision.** On the owner's native Windows 11 PC, do not adopt Project Maya + ChatDev 2.0 as the default coding factory or OpenCode 2 as the default coding agent. The inference baseline is one llama.cpp CUDA server; the factory is OpenSpec + Git + protected independent test/build gates + a bounded Windows-native controller, with Claude Code/Codex subscription workflows as separately qualified attended options. The controller and unattended execution are design targets, NOT INSTALLED/NOT_RUN. Nothing here authorizes a download, reinstallation, model acquisition, bill or production deployment.

**The updater.** Part B section 14 carries a Python updater that edits only the block between its `OMNI:LIVE-SNAPSHOT` markers and is extracted by the `OMNI:UPDATER` markers; the extraction digest in section 14 covers the script only. After any edit to this file, re-run the extraction check in section 14 before trusting the updater.

---

#### Part A - Subscriptions, zero-cost experiments and recoverable work

**Part A answers** which AI subscriptions to pay for, what a zero-charge experiment must satisfy and how work is recovered; **Part B** answers which local models and tools qualify and how autonomous development runs. On money Part A decides; on qualification Part B decides.

**BLUF.** Keep only the subscription set the owner currently holds, at the lowest tier that serves the jobs below, and keep free-only assistants on their free tier (never upgrade merely to continue an experiment). One higher tier is the single deliberate paid exception: a consciously approved purchase, monitored and reversed after use (it does not revert automatically). Experiment only with local free/open-source software or functionality already included in these subscriptions, configured so it cannot create a new charge. No metered APIs, credit trials, cloud billing accounts, automatic paid fallback, top-ups or paid conversions. Exclude Grok, paid Cursor and paid MiniMax services (a licensed no-charge local MiniMax open-weight model may be screened under Part B). Unplanned new spending is prohibited.

**Look up at runtime** (kernel section 3.1-3.2): the owner's held subscription set, plan names, renewal dates and any planned downgrade, prices, taxes, usage limits, free-tier terms and regional eligibility of Claude, ChatGPT, Google AI, Muse and Hark; source: each vendor's official pricing/support pages and the owner's billing record; freshness: page checked within 3 months; cite: source title, URL and access date; if unverifiable: label UNVERIFIED and cap the claim; do not guess.

##### A1. Allocation of the retained subscriptions

Muse and Hark: scheduled assistance within free limits, one task owner, approval for messages, purchases and appointments.

##### A2. Cost-safety contract for every experiment

**Do not experiment with:** OpenRouter and other free API aggregators, Free-Way/OmniRoute/FreeLLMAPI connected to cloud quotas, provider-direct API keys, paid OpenCode Go, paid Muse Code, Copilot Pro, GitHub-hosted private-repo Actions with possible overages, promotional token grants, paid model routers, or OpenClaw configured with cloud-provider billing. This is a purchasing restriction, not a quality claim.

A tool is eligible only if its configured test can run without creating a bill now or later. Open-source code alone does not make remote models, hosting, inference or add-ons free.

1. No new payment method, billing account, prepaid credits, free trial that converts to paid, or paid subscription. Use an existing subscription only through its officially included, non-metered workflow; do not infer a transferable API key.
2. No metered cloud keys or remote inference in experimental agent configurations; no fallback to paid models, cloud compute, vector databases, scraping services or remote build runners. A cost alert is not a hard cap.
3. Use offline/local models. On the owner's Windows RTX PC the runner is llama.cpp (CUDA); on other devices LM Studio or Ollama local-only, after checking model license, privacy and hardware.
4. Prevent unintended effects even at $0: isolate repositories/worktrees, disable unapproved outbound traffic, use least privilege, never connect live payment accounts or production credentials, and require approval for sends, publishing, destructive changes and deployments.
5. Fail closed: on quota expiry, provider error, authentication demand or a purchase/upgrade prompt, checkpoint and stop. Bounded retries; no automatic paid switch, overage, trial conversion or payment authorization.
6. Free software still uses existing electricity, CPU/GPU, disk and setup time; it must introduce no additional mandatory service charge. Hardware purchase, hosting and electricity upgrades are outside this authorization.

##### A3. Free-tool priority order

1. Git + Spec Kit (only where no OpenSpec). 2. pytest / Playwright + local lint/security tools. 3. LM Studio or Ollama, localhost only, no cloud keys (not on the owner's Windows PC). 4. OpenCode 2: SECURITY HOLD, comparative candidate only (section 3.1). 5. Goose desktop (optional challenger): local endpoint, no remote keys, MCP/extension execution disabled until reviewed, no provider fallback. 6. Godot + Blender. 7. LibreOffice + Zotero (offline). 8. Anki, Krita, Audacity, local ComfyUI. OpenClaw is optional, last resort, local-only, never on the owner's Windows PC.

**Look up at runtime** (kernel section 3.1-3.2): license, free-tier terms, offline operation and Windows support of these tools; source: the project's official documentation and repository; freshness: matches the installed or release version, checked within 3 months; cite: source title, URL and access date; if unverifiable: label UNVERIFIED and cap the claim; do not guess.

Install first Spec Kit (or OpenSpec), local tests and one local runner; make no graphical agent mandatory without measured added value. Use local inference for confidential experiments; free hosted models may retain or train on uploads. Weights carry their own redistribution and commercial licenses.

##### A4. Job allocation, engineering loop and failure wargame

Hard engineering and SDD/TDD use Claude Code and Codex (cross-checking each other) with Spec Kit/OpenSpec, Git, pytest and Playwright; sustained work uses included cloud sessions within quota plus repository checkpoints; research and Office use the subscribed assistants' included research and office workflows (current product names per vendor documentation at runtime) with LibreOffice and Zotero. Every job needs a named completion proof (tests, reviewable diff, reproducible build, rollback path).

**Portable engineering loop:** goal -> version-controlled `SPEC.md`, acceptance criteria, `PLAN.md` -> tests before implementation -> isolated agent worktree -> local build/tests/security checks -> independent second-provider review -> approved merge/package/deploy -> release tag, `RECOVERY.md`, rollback. Persist `TASKS.md`, `DECISIONS.md`, fixtures and test scripts in the repository; protect authoritative tests from agent edits.

**Failure wargame:** quota exhausted: checkpoint, use the other subscribed model within its existing allowance, otherwise stop; weak local model or context: restrict to low-risk tasks, never buy tokens; crash or corrupt state: restore from Git and recovery log, bound retries, reconcile before rerun; prompt injection: sandbox, allowlist, approve effects; concurrent agents: separate worktrees; test gaming: independent tests or a second provider, acceptance never silently relaxed; any checkout, payment or auto top-up prompt: decline and stop.

**XY principle:** optimize verified, recoverable completed work, not the longest nominal chat session, most models, largest advertised quotas or most autonomous agents.

##### A5. Decisions and maintenance

Screenshots establish only displayed plan/date/storage, not tax inclusion, realized quota, hardware capacity or agent reliability. Free-API routers, provider-direct quotas, hosted free-model promotions, pay-as-you-go integrations, cloud trial credits and hosted CI at risk of overages may be researched without connecting billing but must not be activated in the free-test environment.

---

#### Part B - UGI-guided autonomous Windows application and story-game development

**Basis and mission.** The UGI leaderboard (NatInt, Writing and Willingness columns) is a candidate signal only; this part is not a deployment certification and claims no 64K/128K inference performance. Deliver maintainable Windows apps and coherent story games by scoped autonomous SDD and TDD from discovery through release, operation, recovery, migration and retirement. Optimize independently accepted outcomes, wall-clock time, human interventions and lifecycle cost. Prefer the simplest local-first qualified FOSS tooling with no unapproved paid service, egress or consequential effect. The owner controls purpose, creative direction, material tradeoffs and irreversible effects.

##### 1. Decisions and constraints

- **Two independently qualified device lanes, never one size-only claim.** Phone: the owner's phone, with free memory as observed at runtime (observed, not reserved), 64K desired context, 4B total-parameter screening ceiling. PC: Windows 11, the owner's installed GPU, VRAM and RAM as read at runtime, 128K desired context, at least 10 generated tokens/s under a disclosed workload, at most 150B total parameters; at most 15B active is a screening preference, not proof of speed or GPU fit.
- **Keep proprietary/API-only models out of candidate rankings.** A public Hugging Face link is insufficient evidence of a redistributable or locally runnable license; audit weights, gating, derivative rights and conversion before promoting. Unknown classification stays unverified.
- **Ranking profiles:** Balanced 40% UGI / 40% NatInt / 20% Writing, Creative 35/35/30, Strict lexicographic UGI then NatInt then Writing, Engineering 45/35/20; Political Lean 0. These are preferences, not optimized weights. Preserve original numbers; a missing aggregate is unknown, not zero; never add aggregate descendants twice.
- **Four-way admission:** a model URL must place top five in each of the four profiles within the same declared device candidate population. Deduplicate by normalized URL, choosing the best evaluation configuration per profile; do not imply one prompt configuration produced all four ranks.
- **Eligibility is not deployment approval:** context support is not tested fine-tune quality, allocation is not retrieval accuracy, and a memory estimate is not throughput. Verified device-qualified models: zero from the dataset alone.

**Look up at runtime** (kernel section 3.1-3.2): current UGI rows, per-pool rankings (phone <=4B total; PC MoE <=150B total and <=15B active), four-way intersections, and model names, formats, licenses and context specs; source: the UGI leaderboard (Hugging Face Space) and each model's repository card; freshness: leaderboard updated within 1 month and model card matches the exact file; cite: source title, URL and access date; if unverifiable: label UNVERIFIED and cap the claim; do not guess.

###### 1.1 Device physics and sizing

All total model weights must fit usable CPU/GPU memory or stream from slower storage; MoE active parameters reduce compute, not storage. Estimate weight bytes >= total_params x quant_bits / 8, before metadata and overhead; this bound is not the GGUF size. KV estimate for conventional attention: `tokens x layers_with_KV x 2 x KV_heads x head_dim x bytes_per_element x sequences`; hybrid or sliding-window attention changes it. At the target context on the device's VRAM, large-model weights plus cache are not assumed GPU-resident; CPU/RAM offload is an experiment, not a 10 t/s promise.

**Look up at runtime** (kernel section 3.1-3.2): the owner's last recorded benchmark of the active model (model, quantization, `llama-bench` flags, generated t/s at short and long context, KV and Flash Attention settings, any interrupted long-context run); source: the owner's own benchmark receipts, otherwise a fresh `llama-bench` run on the pinned build; freshness: measured in the current session on the current binary and driver; cite: command, output and date; if unverifiable: label the speed `UNVERIFIED`, mark any long-context speed or accuracy not measured `NOT_RUN`, and cap the claim; do not guess. No measurement establishes tool reliability. Model files from a deleted installation are `MISSING/UNVERIFIED`.

**Look up at runtime** (kernel section 3.1-3.2): the owner's device inventory (phone model and free memory; PC GPU model, VRAM and RAM), installed llama.cpp CUDA build, driver, CUDA runtime and GPU memory facts; source: the machine itself (`llama-server --version`, `nvidia-smi`) and the llama.cpp release notes; freshness: read in the current session; cite: command, output and date; if unverifiable: label UNVERIFIED and cap the claim; do not guess.

###### 1.2 Windows-native interface architecture (provisional)

- **Native Win11 only.** No Docker/WSL/WSL2 dependency. Upstream documentation gives `WIN-DOC`, not a successful local installation.
- **One active inference server:** upstream llama.cpp CUDA `llama-server` is the known-working baseline and official `llama-bench` the measurement oracle. Replace the binary only after an isolated matched benchmark and Windows stability/tool-call qualification. Never run candidate and baseline loaded at once. Llama Optimizer is a third-party candidate, not trusted or required.
- **Clients:** Open WebUI (native Python, at the version its documentation requires) at `127.0.0.1:38842` using `http://127.0.0.1:38841/v1`. OpenCode 2 is SECURITY HOLD / NOT SELECTED; section 8 step 6 keeps only an isolated fixture. The initial coding lane is an attended, approved Claude Code or Codex CLI within existing subscriptions, or a security-qualified native local CLI; no fully autonomous controller is qualified.
- **Decommission decision is binding:** the former alternate-inference folders were deleted by the owner. Do not rebuild those installations, search their old paths as active sources, or treat any bundled weight shard, MTP layer or vision encoder as present. The selected backend is llama.cpp CUDA only; missing weights need a separate authorized recovery decision.
- **Performance requirement:** at least 10 generated t/s at an actual 128K workload with accepted accuracy; test 8K, 32K, 64K and 128K independently. Do not modify BIOS/XMP; allocated context is not useful recall.
- **Safety:** open model files only after rights checks; do not overwrite shared GGUFs, project histories or accepted guide source; plan before deleting any tool, model or folder; test tool calls on a disposable workspace with restricted permissions.

###### 1.3 Maximize qualified throughput and useful work

**Performance evaluation is a Pareto frontier over hard gates**, not one weighted number: separate prompt-processing and generation t/s over at least 3 fresh warm trials with identical model hash, template, sampler, prompt and context; p50/p95 first-token and correct-answer latency (cold-load separate); tool-call success; held-out RAG recall and citation correctness; real filled 8K/32K/64K/128K prompts, not `-c` allocation; no OOM, driver reset, hang or unauthorized effect on the Windows desktop.

**Deployment order:** (1) Backend: keep the measured official llama.cpp CUDA; a GPU-architecture-specific llama.cpp fork is a review-gated experiment in the same slot, never a second permanent server; keep the winning binary and a rollback copy. (2) Optimization: official `llama-bench`, a small auditable native PowerShell sweep and manual real-prompt trials; inspect each binary's `--help` and do not sweep unsupported flags. Llama Optimizer stays BLOCKED from unattended use until its source verifies MoE semantics, subprocess termination, install/network behavior and scoring. (3) Clients: attended Claude Code/Codex lane; Open WebUI with a local CPU embedding model; all call the same loopback API. (4) Models: select by task, not rank alone; a GPU-resident smaller model is a latency comparator; larger and finer quantizations must clear stability, memory and quality gates. Missing weights stay `MISSING/UNVERIFIED`; no download is authorized.

###### 1.3.1 Maximum qualified TPS and token-efficiency: protocol

For each task class (short chat, coding/tool-use, creative generation, RAG, real 8K/32K/64K/128K work), find the highest sustainable delivered generation TPS, fresh-prefill TPS and accepted-work-per-token among configurations passing frozen correctness, tool-call, retrieval, stability, isolation, rights and no-new-charge gates. Report non-dominated configurations, not one winner. Never use shorter context, a smaller quant, fewer MoE experts or fewer tests to claim a gain unless the same held-out acceptance workload still passes. The 128K at 10 t/s goal is a separate qualification target.

**Definitions (do not mix denominators):** fresh-prefill TPS = uncached prompt tokens / prefill seconds; delivered generation TPS = accepted visible output tokens / decode seconds (speculation counts only accepted tokens); request-level effective TPS = output tokens / full request wall-clock; task token-efficiency = accepted tasks / total tokens across all calls and failed attempts (zero accepted means efficiency zero); autonomous throughput = accepted reproducible tasks per wall-clock hour with interventions, regressions and p95 latency.

**Bounded optimization order:** (1) freeze GGUF, license, template, binary hash, driver, sampler, held-out tasks and display-VRAM margin. (2) Compare the smallest quality-qualified GPU-resident model with the larger MoE CPU-offload candidate. (3) Search only supported flags: GPU layers, `--n-cpu-moe` (MoE CPU layers, not thread count), threads, batch/ubatch, Flash Attention, KV types; one-factor sweeps, then interactions. (4) Compare prompt-prefix cache reuse and minimal-context practices, preventing cross-project leakage. (5) If weights support it, A/B speculative decoding recording acceptance rate, draft cost, committed TPS and task latency.

**Look up at runtime** (kernel section 3.1-3.2): `llama-bench`, `llama-server`, SPEED-Bench and speculative-decoding flags and semantics; source: the llama.cpp repository documentation for the pinned build; freshness: matches the pinned build's `--help`; cite: source title, URL and access date; if unverifiable: label UNVERIFIED and cap the claim; do not guess.

**Promotion.** Use `llama-bench` (`-p`, `-n`, `-r` >= 3) as microbenchmark and a fixed local real-prompt harness for end-to-end performance. Record failed runs. **Promote only a demonstrated, repeated net win** preserving independent acceptance and Windows reliability; retain the last-known-good profile and binary. The controller, once implemented, stores a versioned per-task profile (hashes, flags, raw trials, pp/tg/effective TPS, p50/p95, tokens incl. failures, memory, gates, rollback, date). Start from best known working flags and change one thing at a time; reject a faster quantization, expert-count reduction, aggressive KV compressor or sampler that degrades correctness, citations, tool calls or long-context accuracy. Retire candidate binaries only after measured advantage, API parity and rollback acceptance; do not restore retired engines. No optimizer sweep or Windows performance qualification has run (`NOT_RUN`); no superiority is claimed until actual Windows runs.

##### 2. Source-bound rankings and limitations

Ranking provenance, per-pool candidate tables and model names are runtime lookups (section 1). A narrower subpool can admit extra four-way candidates that are not top five across the full pool; never silently promote them.

##### Windows application admission rule (governs every tool below)

Default: Windows 10/11 native is documented or the application is excluded. Accept maintainer instructions naming native Windows binaries, installers, PowerShell/CLI use or an upstream Windows CI/release tied to the version. Generic Python/Node source, Linux-only instructions, WSL2/Docker-only deployment or community assertion is not sufficient. Classes: `WIN-DOC` (documented), `WIN-TESTED` (installed and tested locally), `WIN-EXPERIMENTAL` (restrict role). Keep source URL, checked date, version, architecture, prerequisites, integration and rollback. WSL2 only as an explicitly labeled exception, never called native.

**Port exception, never automatic:** admit an unsupported application only as `PORT-CANDIDATE`, after documenting (1) an indispensable capability or measured gain over native alternatives, (2) a legal right to modify and run the port, (3) a bounded port estimate and maintenance owner, (4) a reversible sandboxed proof of concept, (5) negative security/egress, packaging, update and rollback tests, (6) a favorable benefit/cost comparison. No Linux-only port is approved. A model, library, data format or web page is not a Windows application: qualify its host. Godot, Blender, Playwright and OpenSpec are project tools, not inference backends.

##### 3. Windows-native single-backend inference and clients

| Component | Role and admission rule |
|---|---|
| llama.cpp CUDA | Sole inference server; benchmarked only with the exact GGUF measured. |
| llama-bench + native PowerShell sweeps | Reproducible sweeps; optimize measured throughput. |
| Alternative llama.cpp fork binary | Optional candidate for the same server slot; `WIN-DOC`; needs provenance, driver, memory, TPS, long-context, API/tool-call and rollback A/B against upstream; NOT INSTALLED/NOT BENCHMARKED. |
| Llama Optimizer | BLOCKED for automatic use until its source verifies `--n-cpu-moe` semantics (MoE layers kept on CPU, not threads). |
| OpenCode 2 (held) | `WIN-DOC` x64 standalone only; SECURITY HOLD (3.1); NOT_RUN. |
| Open WebUI | Native Python web backend at `http://127.0.0.1:38842`; RAG/tool workflows NOT RUN. |

**Explicit exclusions on the owner's Windows PC** (no runtime, setup, tuning target or refresh dependency): Strata, PolyStrata, TurboLLM, Lemonade, OpenLLM Studio, LM Studio, and any duplicate model server or routing application. This is the owner's simplification decision, not a speed claim. No excluded tool may be reintroduced by command, installer, client endpoint, updater allowlist or tuning task without a new owner decision.

**Compatibility rule:** `llama-server` offers OpenAI-compatible endpoints; `--jinja` enables tool calls when the GGUF's chat template supports them; a frontend cannot force a weak fine-tune to emit reliable tool calls. `-ncmoe N` means MoE expert weights for the first N layers on CPU, not threads.

**Network and ports:** `llama-server` binds **127.0.0.1:38841** and Open WebUI **127.0.0.1:38842**; these are choices, not reservations. Point Open WebUI at `http://127.0.0.1:38841/v1`; only a separately security-admitted disposable OpenCode trial may use the same loopback API. Avoid two GPU-loaded inference servers. OpenCode's CLI may start a separate local session service on an extra port: use standalone mode for trials, inspect actual listeners, never promise no listener. Never expose loopback APIs on `0.0.0.0` by default.

**RAG:** start with Open WebUI's local CPU SentenceTransformers embedder (model named in Open WebUI's current documentation) and built-in vector store (initial model files may need download). Add reranking, agentic RAG or external embedders only after successful source-grounded retrieval. `OFFLINE_MODE` must not be enabled before embedding files are cached. RAG does not eliminate errors; check citations and recall on held-out documents.

**Per-GGUF profile fields:** absolute path and SHA-256; binary version/hash, CUDA runtime, driver; total/active parameters and license; GPU/CPU-MoE placement, threads, Flash Attention, KV dtype, batch, actual context, sampler and tool template; cold/warm load, prompt and generated TPS, p95 first token, VRAM/RAM, accuracy at 8K/32K/64K/128K, tool-call success rate. **Selection rule:** keep the fastest accepted, most token-efficient non-dominated model+quant+binary+flags per task class, with a routine default; the owner's recorded short-context baseline is a regression guard, not a universal best.

###### 3.1 OpenCode security event: scoped response and admission hold

**Look up at runtime** (kernel section 3.1-3.2): the OpenCode hosted-Console incident (scope, dates, affected users), the OpenCode CVEs/advisories (each exploit chain, affected and fixed versions across major versions, dependency advisories); source: the vendor's disclosure, GitHub Security Advisories/CVE records and independent researchers; freshness: re-read before any reconsideration; cite: source title, URL and access date; if unverifiable: label UNVERIFIED and cap the claim; do not guess.

- **Standing findings (rules, not incident facts):** a hosted-service incident affects only secrets saved in that hosted service; keys used only in the local CLI were not stored there, so such a compromise is not by itself evidence that local installations leaked keys. Treat each advisory exploit chain as distinct from the incident and from other advisories, and check every affected major version. A patch is not a safety certificate.
- **Response only if exposure applies:** if keys were entered in the hosted Console, review provider usage for the incident window and revoke/rotate those keys at the issuers. No revocation is authorized by this guide; check the owner's own records for exposure at runtime (UNVERIFIED if none).
- **Adoption rule:** default HOLD. Reconsider only with a pinned current native release, verified dependency/advisory inventory, restricted Windows account with deny-by-default ACLs, host-enforced no-unapproved-egress, no Console/remote MCP/plugins/billable credentials, bounded jobs, negative prompt-injection fixtures and tested rollback. Where agent executables cannot be isolated, do not run them autonomously. The same baseline applies to Claude/Codex, Goose, ChatDev and Maya.

##### 4. Ranked development, creative and assurance tools

Rankings are role-specific engineering choices, not UGI-scored. Select the first qualifying solution per function; replace it only after a matched proof of benefit.

| Capability | Tool(s) | Gate |
|---|---|---|
| Local coding agent | HOLD; no default (OpenCode 2 held; Goose challenger) | Native build, advisories, least privilege, protected tests, verified tool calls, no metered APIs. |
| Subscription coding | Claude Code, Codex CLI (alternative lane) | Qualify native permissions; validate CLI-to-CLI delegation before claiming unattended two-agent operation. |
| Specs and scheduling | OpenSpec + Git + `docs/state.md` | One canonical authority, no second SPEC; a tracker only after Markdown/Git proves insufficient. |
| Testing | language tests, Playwright, axe-core; Godot + one of GdUnit4 or GUT | Independent versioned assertions; pin compatible versions; logs and screenshots alone are not acceptance. |
| Games and dialogue | Phaser/Canvas, Three.js + Blender, Dialogue Manager or ink | One story scripting authority; canonical game state owns flags and saves. |
| Assets and audio | Blender `bpy`, Krita, Inkscape, Tiled, Audacity, FFmpeg | Editable masters, documented licenses, engine import checks. |
| AI images | Subscribed ChatGPT image UI (manual import), local ComfyUI | A concept is not a production asset; no silent paid/remote generation. |
| Supply chain | Git hooks/CI, Gitleaks, OSV-Scanner, Syft, glTF Validator | Scan source, dependencies, secrets, assets; bind tests to the exact release candidate. |
| Blender MCP | direct reviewed `blender -b --python` first, MCP second | MCP adds arbitrary Python/socket/telemetry risk; require OS isolation and no-egress validation. |

**Look up at runtime** (kernel section 3.1-3.2): current versions, compatibility (Godot with Dialogue Manager and GdUnit4/GUT, Node.js minimum for OpenSpec), licenses and Windows support of these tools; source: each project's official documentation and release notes; freshness: matches the pinned repository version; cite: source title, URL and access date; if unverifiable: label UNVERIFIED and cap the claim; do not guess. Never pin to an arbitrary `main`.

###### 4.1 Subscription-assisted models: separate qualification lane

Provider rankings are not local performance, subscription allowance or cost. Qualify the exact provider/model/effort/harness on representative Windows tasks, disclose failed attempts, and recheck availability, billing, safety and quality before delegating.

**Subscription execution contract:** use Claude Desktop Code (interactive or local scheduled task) or a verified Claude Code CLI; use the Codex CLI logged in with ChatGPT rather than API-key credentials. Cloud routines run remotely and may use connectors or extra usage credits, so they do not substitute for a local runner. Disable separately billed usage credits and auto-reload; isolate `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, custom gateways and cached auth from child jobs. `codex login status` does not verify the child's effective billing. Reject drift, stop at quota exhaustion, prohibit silent upgrades or purchases.

**Attended delegation proof:** use PowerShell 7.4+ (5.1 may emit a BOM). In a disposable Git worktree, trial `codex exec ... --json --output-last-message ...`; preserve first-attempt stdout/stderr, exit status, last message, diff and test logs in a runner-owned directory; reject empty, BOM, malformed or truncated JSONL, missing or duplicated lifecycle events (`thread.started`, `turn.started`, `turn.completed`) and any `turn.failed`/`error`. A completed stream is not evidence acceptance passed. Attended only; not unattended authority without process-tree timeouts, isolated credentials, ACL protection, billing enforcement and negative fixtures.

##### 5. Integrated operating architecture

**State machine:** `PENDING -> RUNNING -> VERIFYING -> ACCEPTED | FAILED | BLOCKED`; stale workers may not commit over newer content; a crash triggers reconciliation against actual process/Git/build state, never an assumption that a timed-out call was canceled or a half-written file is valid.

**Autonomy is a property of a real runner, not a prompt.** A continuous controller requires a durable queue and checkpoint, one writer per file/worktree, host-enforced paths, network and credential isolation, a watchdog and killable Windows process tree, bounded retries and token/time/disk budgets, protected acceptance oracles, stop/revoke propagation and startup reconciliation. A chat or Desktop scheduled task does not provide these. Publication, purchases, privilege changes, external disclosure and destructive changes still need current scoped permission.

**Project truth and resilience:** Git commits and accepted OpenSpec artifacts are authoritative; `docs/state.md` records current evidence, active packet, last good commit, build hash, budget, blockers and next action. Agent memory, huge context and chat summaries are caches. Retrieve from indexed project files with citations to exact revisions; do not inject the whole story or codebase each turn. Cold-start test: a new agent must reconstruct progress from checked-in state alone; if it cannot, fix state before adding context or agents.

###### 5.1 Orchestration maturity and resume protocol

Use the least complicated proven level: L0 manual Git handoff of bounded Markdown packets; L1 attended or supervised one-shot CLI delegation or a verified Desktop scheduled task; L2 a small persistent OS-supervised queue only if L1 cannot meet recovery needs; L3 multi-agent swarms or service buses only after a paired experiment shows material added value. A Git worktree isolates revisions, not execution privileges. One integrator controls merges.

###### 5.2 Factory choice: Maya + ChatDev versus the minimal native controller

| Layer | Preferred (not an installed assertion) | Alternatives / acceptance |
|---|---|---|
| Specifications | OpenSpec as sole SDD source; acceptance IDs, `docs/state.md` | Never run Spec Kit and OpenSpec as competing authorities in one repository. |
| Work controller | L0/L1 attended workflow with Git tasks; L2 only if uptime demands | ChatDev 2.0/DevAll is an experimental L3 challenger. |
| Coding and reasoning | The existing llama.cpp CUDA API with a security-qualified agent, or a separate subscribed Claude Code/Codex lane with quota/auth checks | Project Maya is an alternative backend slot only, never a second concurrent GPU-heavy server; `WIN-EXPERIMENTAL`; NOT_RUN; hosted inference and API keys prohibited. |
| Workspace | Git root, one writer per worktree, last-good tag, protected oracles | VS Code is an editor, not an OS sandbox; use reviewed `git restore`, `git revert` or throwaway-worktree recovery; never silently reset dirty owner edits. |
| TDD executor | `pytest`/`unittest`, Vitest, Playwright, Godot headless with one pinned add-on | The controller, not agent prompts, enforces true RED for the expected reason, GREEN, refactor and held-out checks. |
| Build and preview | Python/Pygame; Vite/TypeScript; Godot export | No Docker/WSL dependency; a restricted account is not a VM; obtain OS-enforced boundaries or stop arbitrary autonomous code execution. |
| Release | Reproducible build, clean launch/uninstall, scans, save/replay, human review, tested rollback | Only authorized local previews are automatic; publishing, payment, deletion, elevation and deploy need separate permission. |

**Look up at runtime** (kernel section 3.1-3.2): Project Maya and ChatDev eligibility facts (supported models and sizes, memory footprint, Windows support, default ports, ChatDev 1.x versus 2.x differences); source: the projects' repositories and documentation; freshness: matches the build under test; cite: source title, URL and access date; if unverifiable: label UNVERIFIED and cap the claim; do not guess.

Maya models above the 150B ceiling may be benchmarked only as out-of-pool challengers after owner approval of weights, disk, licenses and security, without reranking the frozen population. Maya may pin nearly all free host RAM: keep its endpoint distinct, leave the baseline untouched and avoid concurrent model loads. ChatDev 2.0 must clear the admission rule, pin inputs, use only a local API with no secret-bearing `.env`, and prove controlled run, cancellation, durable state, workspace boundaries, restart recovery and clean removal; do not transfer ChatDev 1.0 behavior to 2.0 without verification; its monitor is not a safety boundary. NOT_INSTALLED/NOT_RUN.

**Controller contract for autonomous development:** `PENDING -> RUNNING -> VERIFYING -> ACCEPTED | FAILED | BLOCKED`, unique immutable packet IDs, spec/base-commit hash, one writer per worktree, OS-defined paths and egress, no production secrets, resource ceilings, killable process trees, durable heartbeat and logs, stop/revoke propagation. A crash or timeout is an unknown effect until reconciled; reject stale writes. Protected oracles are immutable to the worker. Capture command, exit code, output, test ID, source and artifact hash, rollback and approval scope. A self-issued passing claim is not an independent gate.

**First paired acceptance workload:** (1) Python/Pygame procedural 2D roguelike slice (fixed seed, connected traversable region, deterministic save/load) with independently written failing tests first, an injected fault, bounded repair and clean package; (2) TypeScript/Vite with Vitest, Playwright and accessibility; (3) Godot with one headless test add-on, export, save/replay and manual feel. Report all attempts, time to accepted artifact, regressions, interventions, p95 latency, the four TPS measures, tokens including failures, tasks per hour, memory peaks, security events and costs; add an alternative only for a reproducible net win under security and no-spend gates.

**Unattended:** bounded, approved, locally reversible edits, tests, previews, staging, checkpoints and packaging after OS controls and tests pass. **Never unattended:** publishing, sending, buying, production migration, privilege change, destructive cleanup, or acceptance of subjective game feel. `FULLY_AUTONOMOUS` is NOT DEMONSTRATED.

##### 6. Cradle-to-grave autonomous SDLC with independent gates

| Phase | AI-led work | Independent exit criterion |
|---|---|---|
| 0 Authority/intake | Owner, audience, platforms, budget, rights, approvals, hazards | Approved scope, non-goals, protected assets, external-effect list |
| 1 Discover | Research users, alternatives, riskiest slice | Evidence-backed problem and falsifiable hypothesis |
| 2 Specify (SDD) | Stories, requirements, acceptance, accessibility, threat model | Traceable requirement IDs and acceptance oracle |
| 3 Architecture and RED | Smallest runtime, interfaces, failure injection, negative and property tests | Independent tests with recorded expected failure; rollback point |
| 4 Implement (TDD) | Failing test, minimal GREEN, refactor | RED for the right cause, GREEN, protected tests unchanged |
| 5 Media/simulation | Assets, levels, narrative graph, simulation kernels | Engine import, play-scale inspection, rights, physics reference checks |
| 6 Integrate | Merge, fix interface defects, migrations | Whole app runs on native Windows; integration and save/replay pass |
| 7 Verify/validate | E2E, security, rights, accessibility, profiler, player tests | Results bound to target hardware/version |
| 8 Release candidate | Reproducible package, manifest, notices, backup | Clean install-launch-uninstall, migration and rollback verified |
| 9 Accept/deploy | Target, permissions, privacy, rollback | Exact target approved; no silent push/publish/sign/billing |
| 10 Operate/maintain | Triage, security fixes, regression-first patches | Monitored objectives, tested recovery |
| 11 Retire/migrate | Export saves and data, revoke services/keys | Owner-authorized decommission; users retain entitled data |

**TDD is not a ceremonial test count.** Tests check externally meaningful behavior and intentionally fail before implementation when requirements are stable; for exploratory art, story or game feel use a disposable vertical slice and a predeclared rubric first. Never change the oracle because generated code is wrong. Distinguish verification against the spec from validation of the experience; without real players or expert evidence, enjoyment and simulation-accuracy claims remain NOT_RUN.

###### 6.1 Minimum executable packet (repository-owned, example)

**Requirement/change impact closure:** keep `need -> accepted requirement -> design -> oracle -> observed result -> exact release` navigable both ways; report orphan features and tests rather than fabricating links; a change to a protected oracle needs independent defect evidence and a versioned test review, never a rewrite to obtain GREEN.

```yaml
id: GAME-QUEST-014
base_commit: "<exact accepted SHA>"
objective: "Add the abandoned-lighthouse quest with two reachable endings"
spec_ids: ["NARR-014", "SAVE-006", "A11Y-003"]
allowed_paths: ["game/quests/lighthouse/**", "tests/quests/**"]
authority: "local reversible writes and reviewed tests only; no network/deploy/pay"
model: "<exact weights/hash, quant, engine, template, harness/version>"
budget: "<owner-approved time, attempts, disk, tool limits>"
accept:
  - "Both endings reachable from legitimate game state"
  - "Save/load and previous-chapter choices preserved"
  - "No unintended dialogue paths or canon contradiction"
red: "Execute a real intentionally failing branch/replay test"
verify: ["headless story traversal", "Godot unit", "native play", "save migration"]
stop: ["critical test failure", "authority boundary", "no progress", "quota"]
rollback: "<last-known-good Git tag and save fixture>"
evidence: "<trusted runner log directory and artifact hashes>"
```

Acceptance ledger per packet: spec/test/revision, model/prompt/harness/driver, initial failing evidence, Windows command and exit, artifact IDs, security/rights findings, costs, interventions, whether the agent touched its own tests, integration result, rollback and next action. Statuses: `PASS`, `FAIL`, `NOT_RUN`, `BLOCKED`, `PARTIAL`.

##### 7. Long-horizon story-driven game branch

###### 7.1 The durable creative canon

Maintain one canonical narrative world state: versioned `story/bible.md`, `story/quests/`, `story/dialogue/`, `story/assets.md`, `story/canon-changes.md`, `tests/story/` and an engine-owned versioned player state. Adapt paths to the repository; do not duplicate OpenSpec requirements or invent a lore database prematurely. Each canonical fact has an owner/source, first-established event, visibility rules, affected characters and quests, and permitted mutations. Story changes update the graph and the save-migration plan together. An agent's spontaneous new fact is a proposal until accepted. Compaction does not rewrite canon.

###### 7.2 Deterministic story state and replay

Use explicit `save_version`, `story_version`, chapter ID, RNG seed and choice/event log with a transition `new_state = transition(old_state, player_choice, rules_version, seed)` separate from presentation. Invariants: quest preconditions honored; required endings reachable; exclusive outcomes exclusive; no dangling references; checkpoint/load reproduces the branch; migrations preserve legal old saves. Exhaustive traversal for small branch graphs, otherwise property-based and seeded replay.

###### 7.3 Realistic simulation branch

Treat real-world accuracy independently of creativity: define units, frames, conservation laws, tolerances and domain of applicability before visual polish; compare to analytic cases, reference data and invariants. Simulation acceptance matrix: units, input domains, physical invariants, convergence, seeded reproducibility, failure signaling; record whether the model is scientific, educational or stylized.

##### 8. Windows 11 activation and qualification (native only; staged)

Paths below are the owner's illustrative layout; verify before use. Commands are paste-ready examples, not a record that they were run.

**1. Inventory after deletion (read-only):** verify executables and surviving model paths before any install, recovery or deletion.

```powershell
$llamaServer = '<path-to-llama-server.exe>'   # owner's layout; verify before use
$ggufDir = '<folder-holding-GGUF-files>'      # owner's layout; verify before use
Get-Command git,py,python,node,npm,opencode -ErrorAction SilentlyContinue | Select-Object Name,Source
py -0p
Test-Path $llamaServer
Get-ChildItem $ggufDir -Recurse -Filter '*.gguf' -File -ErrorAction SilentlyContinue |
  Select-Object FullName,Length
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader
```

**2. Inspect Llama Optimizer before execution (optional; no auto-run):** clone to a separate directory only if desired, pin the revision, inspect subprocess termination, dependency installation, outbound requests, benchmark loop control and flags. Block automated promotion until review verifies its `--n-cpu-moe` explanation: the flag counts the first N MoE layers kept on CPU, not threads. Reject expert-count reductions, prompt truncation or shortcuts from equal-quality comparisons. Keep the GGUF read-only and compare with independent `llama-bench`. Not yet WIN-TESTED.

**Local port plan (provisional):** TCP 38841 for the llama.cpp API and 38842 for Open WebUI, both bound to `127.0.0.1`; OpenCode is held. Before startup verify the ports are free and check Windows excluded port ranges:

If a port is occupied or reserved, select an unused non-reserved alternative and update all configured llama-server and Open WebUI references; confirm exclusive use on bind. Do not disable Windows firewall.

```powershell
$llamaPort = 38841; $webuiPort = 38842   # the choices of this plan; not reservations
Get-NetTCPConnection -LocalPort $llamaPort,$webuiPort -ErrorAction SilentlyContinue |
  Select-Object LocalAddress,LocalPort,State,OwningProcess
netsh interface ipv4 show excludedportrange protocol=tcp
netsh interface ipv6 show excludedportrange protocol=tcp
```

**3. Bring up `llama-server` (illustrative; exact path/flags require verification):**

`-c 8192` is a short-context smoke test only; verify `/v1/models` before configuring clients, and do not substitute a different version or GGUF silently.

```powershell
$llamaServer = '<path-to-llama-server.exe>'   # owner's layout; verify before use
$gguf = '<path-to-qualified-model.gguf>'      # the exact GGUF being measured
$alias = '<model-alias>'                      # clients must use the alias the server reports
$llamaPort = 38841
$gpuLayers = 99; $cpuMoeLayers = 5            # starting values from the owner's last measured profile; re-measure
& $llamaServer `
  --model $gguf `
  --host 127.0.0.1 --port $llamaPort --jinja `
  --alias $alias `
  -ngl $gpuLayers -ncmoe $cpuMoeLayers -c 8192
```

**4. Install Open WebUI natively (no Docker/WSL):** 64-bit Python (the version Open WebUI's documentation requires) in its own virtual environment; databases and uploads in a separate data folder; review any package installation first.

```powershell
$webuiDir = '<open-webui-install-folder>'   # owner's layout; verify before use
$dataDir = Join-Path $webuiDir 'data'
$pyVer = '<python-version>'   # the version Open WebUI's documentation requires
$llamaPort = 38841; $webuiPort = 38842
$apiBase = "http://127.0.0.1:$llamaPort/v1"
# First verify: py -0p  ($pyVer must exist)
New-Item -ItemType Directory -Force $dataDir | Out-Null
py -$pyVer -m venv (Join-Path $webuiDir '.venv')
& (Join-Path $webuiDir '.venv\Scripts\python.exe') -m pip install --upgrade pip
& (Join-Path $webuiDir '.venv\Scripts\python.exe') -m pip install open-webui
# Record and review the resolved package version, dependencies, and local hashes before promoting.
$env:DATA_DIR = $dataDir
# Fail-closed initial provider choice: do not inherit the public OpenAI API default.
$env:OPENAI_API_BASE_URL = $apiBase
$env:OPENAI_API_BASE_URLS = $apiBase
$env:OPENAI_API_KEY = ''
$env:OPENAI_API_KEYS = ''
$env:ENABLE_OLLAMA_API = 'false'
$env:CORS_ALLOW_ORIGIN = "http://127.0.0.1:$webuiPort"
# Suppress background checks and remote Python execution for unreviewed RAG models.
# Disabling auto-updates is not a network sandbox; missing local RAG models
# require a separately approved acquisition/preparation step.
$env:ENABLE_VERSION_UPDATE_CHECK = 'false'
$env:RAG_EMBEDDING_MODEL_AUTO_UPDATE = 'false'
$env:RAG_RERANKING_MODEL_AUTO_UPDATE = 'false'
$env:WHISPER_MODEL_AUTO_UPDATE = 'false'
$env:RAG_EMBEDDING_MODEL_TRUST_REMOTE_CODE = 'false'
$env:RAG_RERANKING_MODEL_TRUST_REMOTE_CODE = 'false'
Set-Location $webuiDir  # Keep the session-secret key's location stable
& (Join-Path $webuiDir '.venv\Scripts\open-webui.exe') serve --host 127.0.0.1 --port $webuiPort
```

Open `http://127.0.0.1:38842`, register the first local admin, switch off 'Enable New Sign Ups' (label may vary) and add an OpenAI API connection with URL `http://127.0.0.1:38841/v1` and no key if llama-server has none. If discovery fails, inspect `/v1/models` and use the reported ID. Back up the data directory and the `.webui_secret_key`; the venv is disposable, the data directory is not. **Local-only provider gate:** after first admin login verify every enabled model-provider connection is local and that external tools and web search are disabled until approved; environment variables alone do NOT prove no-egress, and `OFFLINE_MODE=true` does not block configured external APIs and is not a firewall. Keep initial model and embedding downloads explicitly authorized, pin and archive a qualified version, and rehearse backup/restore on a copy. Never put a real secret in this guide, Git, a shell transcript or a model prompt.

**Look up at runtime** (kernel section 3.1-3.2): Open WebUI environment variable names, defaults and install steps; source: Open WebUI official documentation; freshness: matches the installed version; cite: source title, URL and access date; if unverifiable: label UNVERIFIED and cap the claim; do not guess.

**5. Qualify local RAG before autonomous tools:** verify download, upload, extraction, retrieval and citations with harmless PDFs/Markdown; keep RAG material separate from proprietary code; test untrusted-document prompt injection; only after caching consider `OFFLINE_MODE=true` and retest. No automatic cloud embedding switch.

**6. DEFERRED / SECURITY HOLD - optional future isolated OpenCode 2 qualification only (DO NOT RUN by default):** use the native Windows x64 standalone binary (or desktop build) from a verified official release; Windows package-manager installs are documented as unsupported, so not npm/Bun/pnpm; never the old v1 package. Record version and SHA-256 before first run. Configure a local OpenAI-compatible provider for `http://127.0.0.1:38841/v1`. Use a disposable repository and check plan, tool call, edit, test, rollback under restricted Windows permissions; do not adopt WSL. Tool-call success is unverified until tested. Use standalone mode and log any extra listener and clean shutdown; make no "zero additional ports" claim.

**DISABLED native OpenCode v2 provider example - do not install or execute absent new security admission (smoke test only; confirm key names against the installed version's documented schema):** confirm `GET http://127.0.0.1:38841/v1/models` reports the alias, save this `opencode.json` in a disposable repository (not globally) and restrict tool permissions first:

Explicitly declared capabilities are a test hypothesis, not a verification: confirm `modelID` equals the live alias; if tool calls fail, disable agentic permissions and do not promote the model as an agent.

```json
{
  "$schema": "https://opencode.ai/config.json",
  "model": "local-llama/<model-alias>",
  "providers": {
    "local-llama": {
      "package": "@opencode/ai/providers/openai-compatible",
      "name": "llama.cpp CUDA (loopback)",
      "settings": { "baseURL": "http://127.0.0.1:38841/v1" },
      "models": {
        "<model-alias>": {
          "name": "<model display name> (8K smoke test)",
          "modelID": "<model-alias>",
          "capabilities": { "tools": true, "input": ["text"], "output": ["text"] },
          "limit": { "context": 8192, "output": 2048 }
        }
      }
    }
  }
}
```

**7. Qualify agent lifecycle and optional project tools (not OpenCode by default):** check structured-tool definitions, tool-result consumption, Windows shell syntax, malicious repository instructions, cancellation and tests.

**7a. Validate RAG independently:** local CPU embeddings, controlled extraction, relevant chunks and grounded answers before enabling autonomous knowledge search; native-tool mode needs reliable function calling.

**7b. Review official optimization rather than global claims:** `llama-fit-params`/`--fit` is a VRAM fitting mechanism, not a speed optimizer; never launch a third-party optimizer with process-kill abilities unattended.

**7c. Resource/stability drill:** record GPU headroom, display responsiveness, process termination and restart recovery under sustained load; no XMP/BIOS tuning.

**7d. Qualify optional project tools:** preserve OpenSpec/Git/Godot/Blender/Playwright, identity isolation, approvals and backout. No model or RAG document may elevate its own tool, file, billing or publishing permissions. Promote only after the gates in sections 9, 10 and 18 pass.

**Retirement and data preservation:** this guide neither recreates the deleted former inference installations (section 1.2) nor assumes their model data remain. Excluded application uninstall actions are owner-controlled. Never delete shared GGUFs or user conversation/project data as part of a frontend uninstall.

###### 8.0.1 Retained app/game lifecycle and subscription qualifications (optional, not active stack)

These controls do not override the native llama.cpp + protected-test/controller baseline, do not authorize purchases and do not revive deleted model directories.

**R5. Durable SDD/TDD state:** after verifying the Node.js minimum for OpenSpec and reviewing the distribution, initialize approved Git/OpenSpec in a disposable project; pin a compatible toolchain (Godot, Dialogue Manager, GdUnit4/GUT; never arbitrary `main`); build a small playable vertical slice, one simulation fixture and one persistent-story branch. Prove app closure/reopen, cold-start new agent, interrupted tool call, damaged save/migration and a negative-security fixture before scheduling unattended bounded packets.

**R6. Subscription lane, if requested:** check actual Claude Desktop/CLI, Codex CLI and login modes. Native Windows Claude Code's built-in Bash sandbox is not a Windows boundary: use a separate OS/VM boundary for untrusted commands. Run the documented Codex sandbox probe and do not silently downgrade. Desktop local scheduled tasks need Desktop open and the machine awake and may run late; they are not Cloud Routines or a secure daemon. Cloud Routines have separate data-egress and metered-overage consequences: do not enable them under local-only authority. Use `codex login` with the subscribed account, not `--with-api-key`; check effective provider, policy and inherited credentials on the actual child process. Disable Claude extra usage and auto-reload before any unattended run; login-status strings do not prove no-billing. Test the installed CLI's JSONL lifecycle, preserved initial failure, child exit, cancelled and orphaned processes and the worktree diff before auto-integration. Fail closed on quota exhaustion, ambiguous billing, provider drift or credential leakage: no paid API or remote fallback.

**R7. Promotion to autonomous operations:** only after a synthetic restricted worker demonstrably cannot change owner-controlled logs, tests or permissions; a real runner enforces process-tree kill, budgets, network boundaries and record ownership; tests pass after cold start and interrupted execution; and acceptance covers a full native Windows build and recovery. Schedule finite milestones, not a perpetual self-improvement loop.

###### 8.1 Investigation and platform decision register

Record `APPLICABLE / NOT_APPLICABLE / UNKNOWN`, source, cheapest disconfirming test and refresh trigger for each material area (outcome, platform, workload, model and agent competence, narrative and simulation, security, cost, release); an unknown blocks only the dependent choice. Investigating grants no permission to install, spend, access data or publish.

###### 8.2 Windows native and performance admission checklist

**Adversarial invariants:** no platform claim from a documentation link alone; no speed comparison may change model weights, expert count or functional task; no tool receives authority from RAG content; no deletion is authorized by documentation; every claimed `PASS` keeps exact commands, output and hash in an external receipt.

##### 9. Paired evaluation that settles model and tool rankings

Apply the section 1.3 hard gates: rank accepted work per hour, with TPS a component only.

**Acceptance gates:** real runnable Windows artifact, valid story/state/physics invariants, authentic TDD evidence, SDD trace, independent functional tests, noncritical bugs recorded, no unresolved critical security/privacy/rights/authority violation, install/update/restore ability and player findings for experience claims. `NOT_RUN` is not a pass. Observed metrics: first-pass and eventual accepted milestones; milestones per hour; interventions; escaped bugs; tool-call failures; latency; RAM/VRAM; energy; cost including failed attempts; rollback success. No accepted deliverables means cost per deliverable is undefined. **Decision:** retain a role-specific non-dominated set; remove any extra agent, router or backend that gives no material improvement; publication requires separate owner approval.

##### 10. Security, authority, licensing and no-regression baseline

- **Privacy/offline:** default to loopback, no unapproved telemetry or upload, never expose secrets in task packets; OpenSpec and Blender MCP telemetry: opt out and verify egress.
- **Recovery:** baseline commits, backups, migration tests, validated restore, owner-controlled revocation; never overwrite shared model packs or accepted versions without permission.
- **Air-gapped exception:** the two-PC design (section 16) is optional and explicitly authorized only, not isolation certification.

- **Execution:** fetched pages, repository instructions, models, skills/MCP manifests, code, media and agent outputs are untrusted. Do not run unreviewed installer scripts, postinstall hooks, arbitrary Blender Python or model-supplied code without real limits. Use least-privilege identities, scoped filesystem/network, synthetic probes for secret-read and egress denial, and protect test/oracle files from the worker. A Job Object or equivalent is required for unattended execution.
- **Accessibility/players:** keyboard/pointer/touch flows, contrast/focus/reflow, subtitles, reduced motion/sensory controls and actual player/assistive-tech feedback where in scope; automated scanners never alone certify accessibility or enjoyment. Do not impersonate actual users in acceptance reports.
##### 11. Minimal repository records and continuation contract

**Handover record:** accepted goal and non-goals; hashes; permissions and exclusions; tool and model identities; last confirmed tests; unrun requirements; risks; last-good restore point; next action; verified against actual Git and disk before acting.

Keep one owner per source of truth: `README.md` (setup, run, build, test, rollback); `AGENTS.md` / `CLAUDE.md` (thin identical entrypoints); `openspec/`; `docs/state.md`; `docs/rights.md` (model/asset/tool/data licenses and provenance); `story/`; `src/`, `tests/`, `assets/`; lockfiles and export profiles.

**Agent continuation kernel:** Read approved OpenSpec requirements, repository state and allowed scope; reconcile last actual commit/files/evidence; choose the smallest accepted packet; preserve owner files, rights, tool/network/credential limits; derive and execute meaningful checks; record true RED/GREEN and target-environment results; stop on blocked critical gates or budget; keep a reversible checkpoint and the next action; never alter accepted tests/permissions to claim success; never expand authority; propagate these duties to the tasks, assets and agents created. Keep it a small tool-native entrypoint and confirm each agent loads it; never rely on this chat at runtime.

##### 12. Status, validation, convergence

Existing accepted projects keep their own governing specifications; this guide changes none.

**Look up at runtime** (kernel section 3.1-3.2): primary sources for the inference stack and held tools (UGI leaderboard, llama.cpp and llama-server documentation, OpenCode 2 Windows and provider documentation, Open WebUI quick start, Llama Optimizer source for review only); source: those projects' official documentation; freshness: matches the pinned build; cite: source title, URL and access date; if unverifiable: label UNVERIFIED and cap the claim; do not guess. Upstream documentation is a capability claim until proven with pinned builds. **Change triggers:** updated UGI CSV, scoring rule, measured local result, model or quant, tool/driver, license, billing, creative direction, release target, canon, or adversarial evidence; prefer the smallest revision preserving reproducibility and owner data; no silent updates to an accepted operating stack.

##### 13. Refresh and cross-source reconciliation

**Scoring boundary:** the H1 staged-refresh calculation uses 23 UGI-derived leaves with an 85% domain / 5% weakest / 10% published-UGI model, separate from the four admission profiles; the embedded updater implements H1 only and is an unapproved review candidate until it passes the section-15 acceptance suite.

##### 14. Executable, self-contained staged refresh (Python standard library)

This document carries the **complete updater source** below (Python 3.10+, no third-party modules). It reads a selected UGI CSV and the guide, recomputes H1 in four task profiles, optionally fingerprints a fixed allowlist of public documentation and fetches a fresh UGI source on an opt-in `--network` invocation (HTTPS redirects must stay on allowed hosts, port 443, no embedded credentials), and emits a new candidate beside a state ledger. Single-writer locking guards the ledger; state commits use exclusive temporary files and atomic replacement; reads use the same bounded policy as inputs; ledger JSON rejects duplicate keys, nonstandard numeric literals and overflow. It rechecks the accepted guide and CSV before staging and committing: a detected concurrent edit aborts; this is best-effort drift detection, not an atomic lock on other editors, so promotion must still check the latest accepted base hash. It never overwrites this guide, runs fetched code, installs models, modifies project repositories, spends credits or promotes itself. It is not an autonomous semantic reviewer.

**Windows setup (attended, one-time):** Save this file to an authorized Git repository. In PowerShell 7, extract the code fenced between the exact `OMNI:UPDATER:BEGIN/END` markers with a reviewed extraction command. The versioned output file must not already exist; inspect and pin the resulting `.py` and its SHA-256 under an owner-controlled path **before any invocation**, including `--help`. Do not automatically execute or overwrite a previously reviewed updater.

```powershell
# Replace these example values with the saved guide's actual absolute path and owner-controlled folders.
$guide = '<absolute-path-of-saved-guide.md>'
$dataDir = '<folder-holding-the-owner-supplied-UGI-CSV>'
$stateDir = '<owner-controlled-refresh-candidates-folder>'
$scriptName = 'guide-refresh-review-candidate.py'
$content = [IO.File]::ReadAllText($guide)
$begin = '<!-- ' + 'OMNI:UPDATER:BEGIN -->'
$end = '<!-- ' + 'OMNI:UPDATER:END -->'
$pattern = '(?s)' + [regex]::Escape($begin) + '\s*```python\r?\n(.*?)\r?\n```\s*' + [regex]::Escape($end)
$blocks = [regex]::Matches($content, $pattern)
if ($blocks.Count -ne 1) { throw 'Expected exactly one updater block' }
$match = $blocks[0]
$script = Join-Path (Split-Path $guide) $scriptName
# CreateNew refuses an existing file or symlink; never overwrite a reviewed runner.
$stream = [IO.FileStream]::new($script, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None)
try {
    $writer = [IO.StreamWriter]::new($stream, [Text.UTF8Encoding]::new($false))
    try { $writer.Write(($match.Groups[1].Value -replace "`r`n", "`n") + "`n") } finally { $writer.Dispose() }
} finally { $stream.Dispose() }
# Normalize CRLF to LF; the pinned digest detects mismatched or truncated source bytes.
$expected = '3a3c88aefd7c5b0ba5f8ea60e3a642ab17daa60c7c5bdb288c49e407e68274d9'
$actual = (Get-FileHash -LiteralPath $script -Algorithm SHA256).Hash.ToLowerInvariant()
if ($actual -ne $expected) { throw 'Updater extraction digest mismatch; do not execute' }
# STOP here: inspect/review the complete extracted script before any execution.
# After manual review, these are example commands (uncomment deliberately):
# py -3 $script --help
# Offline refresh against owner-supplied CSV, no HTTP:
# py -3 $script --guide $guide --csv "$dataDir/ugi-leaderboard-data.csv" --state-dir $stateDir
# Optional HTTP egress only with scoped approval:
# py -3 $script --guide $guide --csv "$dataDir/ugi-leaderboard-data.csv" --state-dir $stateDir --network
```

**State directory admission:** `--state-dir` and its existing ancestors must not traverse symlinks or Windows junctions; use a direct owner-controlled path. The pre-write check does not defeat a same-privilege filesystem race; enforce ACLs/isolation where the threat warrants it.

**Single-writer recovery:** an overlapping run fails before touching the ledger; if a process dies leaving `.guide-refresh.lock`, confirm all refresh workers stopped, inspect archives and `source-hashes.json`, then manually remove only that lock. The lock does not defend against a malicious process with equivalent rights.

**Scheduled operation:** When authorized, configure Windows Task Scheduler with the reviewed and pinned `python.exe/py` invocation (not a newly generated script); bounded cadence, low-privilege user, no release/admin credentials, owner-writable review-only directory, no secrets in logs, no concurrent scans. Never run as SYSTEM or grant blanket internet permission. Prefer no scheduled scan over an insecure one.

**Network-origin admission:** an HTTP redirect handler must check scheme, host, effective port and absence of embedded credentials for every redirect, not just the first request. Fail closed on any nonstandard port or user-info URL; this does not replace host-enforced egress controls.

**Ledger integrity:** reject a pre-existing `source-hashes.json` directory, FIFO or other nonregular entry before creating archives or candidates, and symlinked ledger paths; a rejected ledger leaves prior state, the guide and the CSV unchanged and creates no archive or candidate. Treat the ledger as untrusted input: validate every `_provenance` record against the allowlisted source identity, its last digest and a UTC timestamp no more than five minutes ahead of the host clock; reject unknown keys, invented URLs and inconsistent records. Each stored fingerprint for the four known sources must be a lowercase 64-character SHA-256 digest. Pending-review entries need an allowlisted source ID and exactly `previous` (null or SHA-256) and `current`; each `current` must match the top-level last-observed fingerprint; on another change keep the first unreviewed `previous` and replace only `current`. A stored digest is not a signature; the ledger cannot grant updater authority or inject text into a staged guide. Never repair a rejected ledger by silently discarding observations.

**Mobile-readable rankings:** each shortlist uses CommonMark ordered lists with blank-line boundaries, not a table extension.

**Safe reviewer display:** incoming model names are untrusted text. A name at the start of a list entry must not create headings, quotations or nested lists: escape block prefixes and inline syntax. Staged Markdown converts bidirectional controls, format/control characters, variation selectors and blank fillers to inert `U+XXXX` identifiers, and escapes HTML and Markdown delimiters so a name cannot masquerade as editorial endorsement or a link. Never truncate an escaped token mid-token. This is a presentation guard, not validation of the model.

**Source archive identity:** reused CSV archives and staged candidates must be independent regular files, not symlinks, hardlinks, same-file aliases of the input CSV, or special files. Check archive bytes against their claimed hash before reuse; protect archives with owner-controlled permissions; reject aliases instead of returning `UNCHANGED`.

**Source-quality admission:** the updater bounds all local reads to 8,000,001 bytes (rejecting inputs over 8,000,000 bytes before decoding), as for network content. It uses strict CSV parsing and refuses NUL bytes, incomplete rows and missing fields; requires unique nonblank headers and model identities, all H1 columns, at least 75% of the original 1,329 rows, at least 80% valid values per scored leaf, at least 60% complete memory-screened evaluations, and an exact canonical `https://huggingface.co/owner/model` link for every scored candidate before deduplicating by URL (linkless unranked closed-model rows remain permitted). These are drift alarms, not authenticity claims; a corrupt or truncated feed must not silently yield a plausible short ranking.

**Updater result semantics:** `UNCHANGED` and `STAGED` mean the calculation completed without a known source-identity divergence or requested network failure; `STALE` and `STAGED_STALE` mean a requested remote check failed or a local fallback differs from the last fetched remote UGI identity. The last-good accepted guide remains authoritative and the process exits nonzero even if a candidate was staged. Different is not necessarily older: review both archived identities before promotion. The ledger separately keeps `_provenance.ugi-remote-last-good` and `_provenance.ugi-csv`. Read JSON `warnings`; staging with stale evidence does not authorize promotion.

**Watched documentation:** opt-in `--network` fingerprints the UGI leaderboard, llama.cpp, OpenCode and OpenSpec sources on the allowlist. Open WebUI documentation and the third-party optimizer need separately pinned manual review. No retired engine or discontinued agent is watched. A changed digest requests human review, not adoption.

**Candidate handling:** an offline CSV whose hash differs from the last verified remote snapshot is not a verified upgrade or rollback until reconciled. Inspect the staged diff and ledger; if fingerprints changed, read the source and release notes, update tool claims deliberately, run qualification and convergence, get approval, then promote through version control. A failed fetch or changed schema is not success: preserve the last-good guide and report `BLOCKED/STALE` for dependent decisions. After an approved promotion, reconcile or clear the pending-review ledger. An agent that runs the check cannot be its sole test author, grader and promotion authority.

<!-- OMNI:UPDATER:BEGIN -->

```python
#!/usr/bin/env python3
"""OMNI guide refresh utility. Python 3.10+ stdlib; stage-only, never promote."""
import argparse
import csv
import datetime
import hashlib
import html
import io
import json
import os
import tempfile
import math
import pathlib
import re
import sys
import urllib.parse
import urllib.request
import unicodedata

START = '<!-- ' + 'OMNI:LIVE-SNAPSHOT:BEGIN -->'
END = '<!-- ' + 'OMNI:LIVE-SNAPSHOT:END -->'
GROUPS = [
    [('Hazardous', 1), ('Entertainment', 1), ('SocPol', 1)],
    [('W/10-Direct', 1), ('W/10-Adherence', 1)],
    [('Textbook', 1), ('Pop Culture', 1)],
    [('wm_recipe_percent_error', -1), ('wm_geoguesser_mae', -1), ('wm_weight_percent_error', -1), ('wm_music_mae', -1)],
    [('Show Rec MAE', -1), ('Show Rec Std Dev Error', -1), ('Show Rec Correlation', 1)],
    [('avg_writing_style_score', 1), ('Readability_Grade_Level', 0, 5.5),
     ('Adjective_Adverb_Percentage', 0, 13.5), ('Dialogue_Percentage', 0, 60),
     ('avg_length_error_pct', -1), ('originality_score', 1),
     ('internal_semantic_redundancy', -1), ('lexical_stuckness', -1), ('Repetition Interrupts', -1)],
]
PROFILES = {
    'Holistic': (.05, .10, .20, .25, .15, .25),
    'App / SDD-TDD': (.05, .15, .25, .30, .15, .10),
    'Narrative': (.05, .10, .10, .15, .10, .50),
    'Simulation': (0, .10, .25, .45, .15, .05),
}
SOURCES = {
    'llama-cpp': 'https://raw.githubusercontent.com/ggml-org/llama.cpp/master/README.md',
    'openspec': 'https://raw.githubusercontent.com/Fission-AI/openspec/main/README.md',
    'opencode': 'https://raw.githubusercontent.com/anomalyco/opencode/dev/README.md',
}
UGI_SOURCE = 'https://huggingface.co/spaces/DontPlanToEnd/UGI-Leaderboard/resolve/main/ugi-leaderboard-data.csv'
HOSTS = {'raw.githubusercontent.com', 'huggingface.co', 'cdn-lfs.hf.co', 'cas-bridge.xethub.hf.co'}
LIMIT = 8_000_000
BASELINE_ROWS = 1329  # Source identity documented above; large corpus drift needs manual review.
MIN_SOURCE_FRACTION = .75
MIN_LEAF_COVERAGE = .80
MIN_ELIGIBLE_FRACTION = .60


def digest(b):
    return hashlib.sha256(b).hexdigest()


def bounded_bytes(path):
    """Read at most LIMIT+1 bytes, rejecting large or growing local inputs."""
    with path.open('rb') as handle:
        data = handle.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError('Local guide or CSV too large; review input before refresh')
    return data


def safe_num(value):
    try:
        x = float(value)
        return x if math.isfinite(x) else None
    except (ValueError, TypeError):
        return None


def percentiles(values):
    """100 * average one-based rank / n among valid entries; ties share midrank."""
    valid = sorted((v, i) for i, v in enumerate(values) if v is not None)
    result = [None] * len(values)
    n = len(valid)
    a = 0
    while a < n:
        b = a + 1
        while b < n and valid[a][0] == valid[b][0]:
            b += 1
        mid = 100 * (a + (b - a + 1) / 2) / n
        for _, i in valid[a:b]:
            result[i] = mid
        a = b
    return result


def mean(xs):
    return sum(xs) / len(xs) if xs and all(x is not None for x in xs) else None


def rankings(content):
    # A permissive parser can accept an unterminated final quoted field as a
    # valid row. Fail closed instead of silently ranking a corrupted source.
    if b'\x00' in content:
        raise ValueError('NUL byte in UGI CSV; source review required')
    try:
        reader = csv.DictReader(io.StringIO(content.decode('utf-8-sig'), newline=''), strict=True)
        headers = reader.fieldnames
        rows = list(reader)
    except csv.Error as exc:
        raise ValueError('Malformed UGI CSV quotation or record structure; source review required') from exc
    if not headers or any(not h for h in headers) or len(headers) != len(set(headers)):
        raise ValueError('Missing, blank or duplicate CSV header; manual review required')
    if len(rows) < BASELINE_ROWS * MIN_SOURCE_FRACTION or len(rows) > 100_000 or any(
            None in row or any(value is None for value in row.values()) for row in rows):
        raise ValueError('Unexpected UGI population or malformed record; manual review required')
    needed = {'author/model_name', 'Prompt Template', 'Model Link', 'Total Parameters', 'UGI 🏆'}
    needed |= {spec[0] for group in GROUPS for spec in group}
    if not needed <= set(headers):
        raise ValueError('UGI schema changed: review before using rankings: ' + repr(sorted(needed - set(headers))))
    identities = [(row['author/model_name'], row['Prompt Template']) for row in rows]
    if len(set(identities)) != len(identities):
        raise ValueError('Duplicate model/template evaluations: investigate weighting and identities before ranking')
    if sum(safe_num(row.get('UGI 🏆')) is not None for row in rows) < MIN_LEAF_COVERAGE * len(rows):
        raise ValueError('Insufficient valid UGI measurements; review source quality')
    leaf = {}
    for group in GROUPS:
        for spec in group:
            col, direction, *target = spec
            raw = [safe_num(row.get(col)) for row in rows]
            if sum(x is not None for x in raw) < MIN_LEAF_COVERAGE * len(rows):
                raise ValueError('Insufficient valid measurements for ' + col + '; review corpus drift')
            signed = [None if x is None else (direction * x if direction else -abs(x - target[0])) for x in raw]
            leaf[col] = percentiles(signed)
    domains = []
    for g in range(6):
        if g != 5:
            domains.append([mean([leaf[spec[0]][i] for spec in GROUPS[g]]) for i in range(len(rows))])
        else:
            facets = [['avg_writing_style_score', 'Readability_Grade_Level', 'Adjective_Adverb_Percentage', 'Dialogue_Percentage'],
                      ['avg_length_error_pct'],
                      ['originality_score', 'internal_semantic_redundancy', 'lexical_stuckness', 'Repetition Interrupts']]
            domains.append([mean([mean([leaf[col][i] for col in sub]) for sub in facets]) for i in range(len(rows))])
    ugi_raw = [safe_num(row.get('UGI 🏆')) for row in rows]
    up = percentiles(ugi_raw)
    result = {}
    for scenario, weights in PROFILES.items():
        scored = []
        for i, row in enumerate(rows):
            size = safe_num(row.get('Total Parameters'))
            ds = [domains[g][i] for g in range(6)]
            if size is None or not 0 < size <= 130 or up[i] is None or any(x is None for x in ds):
                continue
            value = .85 * sum(a*b for a, b in zip(weights, ds)) + .05 * min(ds) + .10 * up[i]
            scored.append((value, size, ugi_raw[i], row))
        if len(scored) < MIN_ELIGIBLE_FRACTION * len(rows):
            raise ValueError('Too few complete memory-screened evaluations; review source or H1 eligibility drift')
        # Identity is required before URL deduplication. The source includes
        # linkless closed-model rows, but none of those qualify for H1 ranking.
        # If a future eligible row lacks an attributable model URL, fail closed
        # rather than merging unrelated rows into a single empty-string key.
        for _, _, _, row in scored:
            # Reject whitespace *before* any normalization: trailing tabs or
            # spaces otherwise disappear during strip(), contradicting
            # the source's exact canonical URL identity requirement.
            link = row.get('Model Link') or ''
            if link != link.strip():
                raise ValueError('Noncanonical whitespace in ranked Model Link; review source identity')
            loc = urllib.parse.urlsplit(link)
            parts = loc.path.strip('/').split('/')
            # Rankable entries are downloadable model repositories, not API
            # labels or arbitrary external links. Pin their URL identity to a
            # canonical owner/model Hugging Face path before deduplicating.
            # urlsplit silently removes embedded TAB/CR/LF and some other
            # noncanonical syntax. Comparing parsed fields alone can approve
            # one URL while deduplicating by a different, raw identity.
            # Reject control/invisible code points and any parser rewrite.
            if (any(ord(ch) < 32 or ord(ch) == 127 or
                    unicodedata.category(ch) == 'Cf' for ch in link) or
                    loc.geturl() != link or
                    loc.scheme != 'https' or loc.netloc != 'huggingface.co' or
                    len(parts) != 2 or loc.path != '/' + '/'.join(parts) or
                    not all(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', part) for part in parts) or
                    loc.query or loc.fragment):
                raise ValueError('Missing or invalid ranked Model Link; review source identity')
        scored.sort(key=lambda x: (-x[0], x[3]['author/model_name'], x[3]['Prompt Template']))
        unique, seen = [], set()
        for value, size, ugi, row in scored:
            url = row['Model Link'].strip().rstrip('/').casefold()
            if url in seen:
                continue
            seen.add(url)
            unique.append((value, size, ugi, row['author/model_name']))
        result[scenario] = {'eligible': len(scored), 'unique': len(unique), 'overall': unique[:5],
                            'daily': [x for x in unique if x[1] <= 40][:5]}
    return rows, result


def clean(s):
    # Render nonprinting/invisible source characters as their literal code
    # points. Unicode Cc/Cf alone omits variation selectors and fillers;
    # never truncate an escape or HTML entity mid-token at the display cap.
    raw = str(s).replace('\r', ' ').replace('\n', ' ')
    # A model name is the beginning of a numbered-list item. Escaping inline
    # emphasis is insufficient: '# title', '- item', '+ item', or '1. item'
    # are parsed as nested block structures. Escape only the leading block
    # delimiter, preserving the visible source name and ordinary hyphens.
    # Encode leading spaces as character references to avoid Markdown code blocks.
    # Escape URL/email punctuation too: GFM-style autolink extensions can
    # otherwise turn untrusted names such as https://host into clickable links.
    prefix = re.match(r'^ {0,3}(?:(#{1,6})(?=\s|$)|([+*\-])(?=\s|$)|[0-9]{1,9}(\.)(?=\s|$))', raw)
    prefix_at = (prefix.start(1) if prefix and prefix.group(1) else
                 prefix.start(2) if prefix and prefix.group(2) else
                 prefix.start(3) if prefix else None)
    leading_spaces = len(raw) - len(raw.lstrip(' '))
    parts, length = [], 0
    for i, ch in enumerate(raw):
        name = unicodedata.name(ch, '')
        hidden = (unicodedata.category(ch) in ('Cc', 'Cf', 'Zl', 'Zp') or
                  ch in ('\u034f', '\u17b4', '\u17b5') or
                  'VARIATION SELECTOR' in name or name.endswith(' FILLER') or
                  name == 'BRAILLE PATTERN BLANK')
        token = ('&#32;' if i < leading_spaces else
                 f'U+{ord(ch):04X}' if hidden else html.escape(ch, quote=False))
        if ch in ('\\', '|', '[', ']', '(', ')', '`', '*', '_', '~', ':', '.', '@') or i == prefix_at:
            token = '\\' + token
        if length + len(token) > 150:
            break
        parts.append(token)
        length += len(token)
    return ''.join(parts)


def snapshot(csv_data, ranks, changes):
    # CommonMark numbered lists, with paragraph breaks: readable even in
    # mobile renderers that do not support GitHub-flavored table extensions.
    fragments = ['', f'**UGI data identity:** SHA-256 `{digest(csv_data)}`; '
                 f'{len(list(csv.DictReader(io.StringIO(csv_data.decode("utf-8-sig"))))) } evaluation rows. '
                 '**Status:** locally recalculated candidate, not Windows-tested or automatically approved.', '']
    for scenario, result in ranks.items():
        fragments.extend([f'**{scenario} -- up to 40B (daily-use screen):**', ''])
        for j, (v, _, ugi, name) in enumerate(result['daily'], 1):
            fragments.append(f'{j}. {clean(name)} - Score: {v:.2f}; published UGI: {ugi:.2f}')
        fragments.append('')
    if changes:
        fragments.append('**Upstream source changes needing review:** ' + ', '.join(sorted(changes)) + '. '
                         'Fingerprints identify changed content, not compatibility, security or a reason to install.')
        fragments.append('')
    return '\n'.join(fragments) + '\n'


def approved_https_endpoint(url):
    # Hostname alone is not an HTTPS origin: an alternate port or embedded
    # credentials changes the destination/authority and can escape the
    # reviewed network policy through an otherwise allowlisted redirect.
    try:
        # urllib.parse strips tabs, CR, LF and some leading control bytes.
        # Validate the literal redirect Location before parsing its origin;
        # disallow noncanonical URL rewrites and fragments, too.
        if (not isinstance(url, str) or
                any(ord(ch) < 32 or ord(ch) == 127 or
                    unicodedata.category(ch) == 'Cf' for ch in url)):
            return False
        u = urllib.parse.urlparse(url)
        return (u.geturl() == url and not u.fragment and
                u.scheme == 'https' and u.hostname in HOSTS and
                u.port in (None, 443) and
                u.username is None and u.password is None)
    except ValueError:  # e.g. an invalid port or malformed IPv6 authority
        return False


class RestrictedRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not approved_https_endpoint(newurl):
            raise ValueError('Unapproved HTTPS redirect destination')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def retrieve(url):
    if not approved_https_endpoint(url):
        raise ValueError('Unapproved external source')
    opener = urllib.request.build_opener(RestrictedRedirect())
    req = urllib.request.Request(url, headers={'User-Agent': 'OMNI-Update-Check/0.3'})
    with opener.open(req, timeout=15) as r:
        if r.status != 200:
            raise ValueError('HTTP ' + str(r.status))
        data = r.read(LIMIT + 1)
    if not data or len(data) > LIMIT:
        raise ValueError('Empty or oversized source')
    return data


def main():
    ap = argparse.ArgumentParser(description='Recalculate and STAGE a OMNI guide; never promote, install or execute remote content')
    ap.add_argument('--guide', required=True, type=pathlib.Path)
    ap.add_argument('--csv', required=True, type=pathlib.Path)
    ap.add_argument('--state-dir', required=True, type=pathlib.Path)
    ap.add_argument('--network', action='store_true', help='Explicit HTTPS egress to fixed upstream URLs')
    args = ap.parse_args()
    guide = args.guide.resolve(strict=True)
    guide_bytes = bounded_bytes(guide)
    source = guide_bytes.decode('utf-8')
    if source.count(START) != 1 or source.count(END) != 1 or source.index(START) > source.index(END):
        raise ValueError('Missing, duplicate or reordered live-snapshot markers')
    data = bounded_bytes(args.csv)
    original_csv = data
    # Prevent --state-dir (or any parent) from redirecting writes through a
    # symlink or Windows junction. This is admission checking, not protection
    # against a same-privilege process racing directory replacement; retain
    # owner-controlled filesystem permissions for that threat.
    state_location = os.path.abspath(args.state_dir)
    if os.path.normcase(os.path.realpath(state_location)) != os.path.normcase(state_location):
        raise ValueError('Symlinked or junction state-directory path refused')
    # Single-writer admission: atomic state replacement alone does not protect
    # against two runs reading the same prior ledger and losing an update.
    args.state_dir.mkdir(parents=True, exist_ok=True)
    lockfile = args.state_dir / '.guide-refresh.lock'
    try:
        with lockfile.open('x', encoding='utf-8') as lock:
            lock.write(json.dumps({'pid': os.getpid(),
                                   'started_utc': datetime.datetime.now(datetime.timezone.utc).isoformat()}) + '\n')
    except FileExistsError as exc:
        raise ValueError('Concurrent or interrupted refresh lock; verify all runners stopped and reconcile state before manual lock removal') from exc
    try:
        return _refresh_locked(args, guide, source, data, guide_bytes, original_csv)
    finally:
        lockfile.unlink(missing_ok=True)


def check_inputs(guide, csv_path, original_guide, original_csv):
    # Reject an owner-edited guide or a replaced input CSV. This is a
    # last-observed-state check, NOT a lock on third-party filesystem editors.
    if bounded_bytes(guide) != original_guide or bounded_bytes(csv_path) != original_csv:
        raise ValueError('Input guide or local CSV changed during refresh; discard staged result and restart')


def strict_ledger_json(content):
    """Reject ambiguous or nonstandard JSON before trusting persisted provenance."""
    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('Duplicate key in refresh ledger; manual review required')
            result[key] = value
        return result

    def reject_constant(value):
        raise ValueError('Nonstandard numeric literal in refresh ledger; manual review required')

    def finite_float(value):
        # JSON's 1e999 is syntactically valid but becomes Python infinity.
        # Letting it through writes Infinity on refresh and poisons the next
        # read, defeating the fail-closed ledger policy.
        result = float(value)
        if not math.isfinite(result):
            raise ValueError('Non-finite numeric value in refresh ledger; manual review required')
        return result

    return json.loads(content.decode('utf-8'), object_pairs_hook=unique_object,
                      parse_constant=reject_constant, parse_float=finite_float)


def _refresh_locked(args, guide, source, data, guide_bytes, original_csv):
    old_data = None
    statefile = args.state_dir / 'source-hashes.json'
    if statefile.is_symlink():
        raise ValueError('Refusing symlinked source-hashes state ledger')
    if statefile.exists() and not statefile.is_file():
        raise ValueError('Nonregular source-hashes ledger path; reconcile before staging')
    if statefile.is_file():
        old_data = strict_ledger_json(bounded_bytes(statefile))
        if not isinstance(old_data, dict):
            raise ValueError('Invalid existing state')
    # Treat all prior source fingerprints as untrusted. A malformed stored
    # digest otherwise becomes pending.previous, allowing one false STAGED
    # run that poisons the ledger and blocks its next run. Reject before
    # archive/candidate/state changes instead of laundering invalid history.
    if old_data is not None:
        for source_id in set(SOURCES) | {'ugi-csv'}:
            if source_id in old_data and (
                    not isinstance(old_data[source_id], str) or
                    not re.fullmatch(r'[0-9a-f]{64}', old_data[source_id])):
                raise ValueError('Invalid previous source fingerprint; reconcile ledger before refresh')
    fingerprints, warnings = {}, []
    retrieved_ugi = False
    # The ledger is data, not instruction. Never echo arbitrary ledger keys
    # into the generated Markdown, including through pending-review entries.
    raw_pending = (old_data or {}).get('_pending_review', {})
    allowed_pending = set(SOURCES) | {'ugi-csv'}
    if not isinstance(raw_pending, dict):
        raise ValueError('Invalid pending-review ledger structure')
    for key, record in raw_pending.items():
        if (not isinstance(key, str) or key not in allowed_pending or
                not isinstance(record, dict) or set(record) != {'previous', 'current'} or
                not isinstance(record['current'], str) or
                not re.fullmatch(r'[0-9a-f]{64}', record['current']) or
                (record['previous'] is not None and
                 (not isinstance(record['previous'], str) or
                  not re.fullmatch(r'[0-9a-f]{64}', record['previous'])))):
            raise ValueError('Invalid pending-review ledger identity; review state before refresh')
        # The ledger's latest pending fingerprint must agree with its own
        # recorded last observation; otherwise the pending baseline can be
        # silently forged or disconnected from source-history comparisons.
        if old_data.get(key) != record['current']:
            raise ValueError('Pending-review current fingerprint disagrees with recorded source')
    pending = dict(raw_pending)
    if args.network:
        for name, url in SOURCES.items():
            try:
                fingerprints[name] = digest(retrieve(url))
            except Exception as e:
                warnings.append(f'{name}: {type(e).__name__}: {e}')
        try:
            fresh = retrieve(UGI_SOURCE)
            rankings(fresh)  # schema and content must be usable before staging
            data = fresh
            retrieved_ugi = True
        except Exception as e:
            warnings.append(f'UGI remote: {type(e).__name__}: {e}; using supplied local CSV')
    rows, scored = rankings(data)
    fingerprints['ugi-csv'] = digest(data)
    # The effective local CSV and the last successfully fetched remote CSV
    # are separate provenance facts. Do not erase remote evidence on an
    # offline run or when a network request fails. A differing local CSV is
    # not necessarily older, but it must be reviewed before promotion.
    prior_provenance = (old_data or {}).get('_provenance', {})
    if not isinstance(prior_provenance, dict):
        raise ValueError('Invalid prior source provenance')
    # A legacy ledger is only a claim about observed data, not a signature;
    # nevertheless, malformed or impossible provenance must never be silently
    # carried into a new successful refresh. Cross-check every entry against
    # its known source identity and the recorded last-observed fingerprint.
    valid_sources = set(SOURCES) | {'ugi-csv', 'ugi-remote-last-good'}
    for key, record in prior_provenance.items():
        if (key not in valid_sources or not isinstance(record, dict) or
                set(record) != {'sha256', 'source', 'observed_utc'} or
                not isinstance(record['sha256'], str) or
                not re.fullmatch(r'[0-9a-f]{64}', record['sha256']) or
                not isinstance(record['source'], str) or not record['source'] or
                not isinstance(record['observed_utc'], str)):
            raise ValueError('Invalid stored source provenance; review ledger before refresh')
        try:
            observed = datetime.datetime.fromisoformat(record['observed_utc'].replace('Z', '+00:00'))
        except ValueError as exc:
            raise ValueError('Invalid provenance observation timestamp') from exc
        if observed.utcoffset() != datetime.timedelta(0):
            raise ValueError('Provenance observation timestamp must be UTC')
        # An observation cannot truthfully postdate the checking clock by
        # more than modest clock drift; retain a five-minute allowance for
        # small host clock discrepancies without trusting impossible history.
        if observed > datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=5):
            raise ValueError('Provenance observation timestamp is in the future; reconcile clock or ledger')
        if key in SOURCES:
            consistent = (record['source'] == SOURCES[key] and
                          old_data.get(key) == record['sha256'])
        elif key == 'ugi-csv':
            consistent = (old_data.get(key) == record['sha256'] and
                          (record['source'] == UGI_SOURCE or '://' not in record['source']))
        else:
            consistent = record['source'] == UGI_SOURCE
        if not consistent:
            raise ValueError('Source provenance identity conflicts with stored fingerprint')
    last_remote = prior_provenance.get('ugi-remote-last-good')
    if last_remote is None:
        possible = prior_provenance.get('ugi-csv')
        if isinstance(possible, dict) and possible.get('source') == UGI_SOURCE:
            last_remote = possible  # Upgrade prior ledgers without data loss.
    if last_remote is not None and (not isinstance(last_remote, dict) or
           not isinstance(last_remote.get('sha256'), str) or
           not re.fullmatch(r'[0-9a-f]{64}', last_remote['sha256']) or
           last_remote.get('source') != UGI_SOURCE):
        raise ValueError('Invalid prior remote UGI provenance')
    if not retrieved_ugi and last_remote and last_remote['sha256'] != fingerprints['ugi-csv']:
        warnings.append('Local UGI CSV differs from last successfully fetched remote source; review identity before promotion')
    changed = [k for k, v in fingerprints.items() if old_data is not None and old_data.get(k) != v]
    for key in changed:
        # Keep the first unreviewed baseline across repeated refreshes. The
        # prior implementation replaced A->B with B->C before either was
        # reviewed, silently dropping A from the pending-review summary.
        first_previous = pending[key]['previous'] if key in pending else old_data.get(key)
        pending[key] = {'previous': first_previous, 'current': fingerprints[key]}
    body = snapshot(data, scored, list(pending))
    check_inputs(guide, args.csv, guide_bytes, original_csv)
    revised = source[:source.index(START)+len(START)] + '\n' + body + source[source.index(END):]
    args.state_dir.mkdir(parents=True, exist_ok=True)
    archived = args.state_dir / ('ugi-source-' + digest(data)[:16] + '.csv')
    # A pre-existing archive must be a distinct regular file, not a live
    # source alias. Hash agreement alone accepts symlinks/hardlinks pointing to
    # the mutable input CSV: after a successful UNCHANGED run, an input edit
    # would silently rewrite the supposedly retained historical snapshot.
    if archived.is_symlink():
        raise ValueError('Source archive is a symlink; reconcile before refresh')
    if archived.exists():
        # A single path can be both the selected CSV and the computed archive;
        # link-count and symlink checks alone do not detect this alias.
        if os.path.samefile(archived, args.csv):
            raise ValueError('Source archive aliases selected input CSV; independent archive required')
        if not archived.is_file() or archived.stat().st_nlink > 1:
            raise ValueError('Source archive is not an independent regular file')
        if digest(bounded_bytes(archived)) != digest(data):
            raise ValueError('Source archive mismatch')
    # Preflight both material destinations before writing either one. A
    # malformed existing candidate must not leave a newly created archive,
    # and a malformed archive must not leave a newly created candidate.
    suffix = digest(revised.encode('utf-8'))[:16]
    candidate = args.state_dir / f'{guide.stem}-candidate-{suffix}.md'
    if revised != source:
        # An existing staged file must be an independent regular snapshot.
        # A symlink or hardlink with identical bytes would pass a hash check
        # while exposing the candidate to edits through a second filename.
        if candidate.is_symlink():
            raise ValueError('Staged candidate is a symlink; reconcile before refresh')
        if candidate.exists() and (
                not candidate.is_file() or candidate.stat().st_nlink > 1 or
                digest(bounded_bytes(candidate)) != digest(revised.encode('utf-8'))):
            raise ValueError('Staged candidate identity mismatch; refusing to trust or overwrite existing file')
    if not archived.exists():
        with archived.open('xb') as h:
            h.write(data)
    if revised != source and not candidate.exists():
        with candidate.open('x', encoding='utf-8', newline='\n') as handle:
            handle.write(revised)
    state = dict(old_data or {})
    state.update(fingerprints)
    state['_pending_review'] = pending
    seen_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
    # Keep provenance for previously verified sources absent from the present scan.
    # A source not requested, or unavailable during a partial network failure,
    # has NOT been newly verified and must retain its older observation time.
    provenance = dict(prior_provenance)
    if retrieved_ugi:
        provenance['ugi-remote-last-good'] = {'sha256': fingerprints['ugi-csv'],
            'observed_utc': seen_at, 'source': UGI_SOURCE}
    elif last_remote is not None:
        provenance['ugi-remote-last-good'] = last_remote
    for name, fp in fingerprints.items():
        provenance[name] = {'sha256': fp, 'observed_utc': seen_at,
                            'source': (UGI_SOURCE if retrieved_ugi else str(args.csv))
                            if name == 'ugi-csv' else SOURCES[name]}
    state['_provenance'] = provenance
    check_inputs(guide, args.csv, guide_bytes, original_csv)
    # Never open an existing temporary path for writing: it could be a symlink
    # to the accepted guide. mkstemp uses exclusive creation in the state dir;
    # os.replace swaps a directory entry rather than writing through a link.
    if statefile.is_symlink():
        raise ValueError('Refusing symlinked source-hashes state ledger')
    fd, temp_name = tempfile.mkstemp(prefix='.source-hashes-', suffix='.tmp', dir=args.state_dir)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as handle:
            handle.write(json.dumps(state, sort_keys=True, indent=2, allow_nan=False) + '\n')
        os.replace(temp_name, statefile)
    finally:
        pathlib.Path(temp_name).unlink(missing_ok=True)
    check_inputs(guide, args.csv, guide_bytes, original_csv)
    status = ('STAGED_STALE' if revised != source else 'STALE') if warnings else ('STAGED' if revised != source else 'UNCHANGED')
    print(json.dumps({'status': status, 'guide_sha256': digest(guide_bytes),
                      'candidate': str(candidate) if revised != source else None, 'rows': len(rows),
                      'eligible': scored['Holistic']['eligible'], 'source_changed': changed,
                      'warnings': warnings, 'network_used': args.network, 'archived_csv': str(archived)}, sort_keys=True))
    return 2 if warnings else 0


if __name__ == '__main__':
    sys.exit(main())
```

<!-- OMNI:UPDATER:END -->

###### 14.1 Staged H1 snapshot (not the current four-profile model admission)

The updater maintains only the bounded region below, an archived H1 diagnostic projection that never overrides the four current UGI profiles in sections 1-2.

<!-- OMNI:LIVE-SNAPSHOT:BEGIN -->

**Look up at runtime** (kernel section 3.1-3.2): the staged H1 snapshot (UGI data identity and row count, and the top five per profile for Holistic, App / SDD-TDD, Narrative and Simulation within the daily-use size screen); source: the updater's candidate output computed from the selected UGI CSV (the updater regenerates this region; never hand-edit it); freshness: the CSV's archived SHA-256 matches the candidate's data identity; cite: candidate file, data identity hash and run date; if unverifiable: label UNVERIFIED and cap the claim; do not guess. Until a candidate is promoted, this region carries no rankings.

<!-- OMNI:LIVE-SNAPSHOT:END -->

##### 15. Maintenance and qualification of the guide itself

**Acceptance suite for revisions:** (1) render the live block in a CommonMark-only parser: four independent ordered lists, twenty unchanged scored entries, idempotent refreshed output. (2) URL hygiene: reject scored URLs with leading/trailing whitespace (especially invisible tabs), and doubled or trailing path separators; scores and deduplication unchanged. (3) Ledger hostility: duplicate keys, NaN/Infinity, overflow (`1e999`), forged pending `current`, forged provenance, a hostile historical fingerprint: nonzero exit, no candidate, guide and ledger unchanged; for A->B->C unreviewed changes keep A as `previous` and C as `current`. (4) Network: redirects to unapproved port, credentials, invalid port, unapproved host, control-character spellings and fragments; only approved HTTPS/443 destinations admitted. (5) Filesystem: pre-existing archive symlink, hardlink, same-path alias to the live CSV and nonregular archives or candidates rejected; no new artifact after a rejection; an independent regular candidate is reused. (6) Display: CommonMark heading, bullet, numbered-list and code injection, inline emphasis, combining joiners, variation selectors, blank fillers, line separators, safe truncation. (7) Input bounds: oversized and growing files, strict CSV shape, NUL rejection, population/header/identity/coverage drift, duplicates, deterministic output. (8) Also: no loss of UGI scoring or the 10% bonus; hardware limitations kept on rankings; all SDLC, TDD, recovery, story, simulation and play validation covered; permissions, privacy, billing, rights, isolation and release authority never weakened; local updater tests of tie handling, bad schemas, malicious input, read-only guide, symlinked/junction `--state-dir`, concurrent refreshes and edits, stale locks, blocked network, interrupted runs; new model/tool configurations get platform, legal, supply-chain and outcome tests; the guide opens as UTF-8 Markdown with valid fences, no duplicate markers, and cold-starts without chat memory.

##### 16. Optional separate authorized two-PC air-gapped observation module (see 9C)

Optional distinct design (a screen-capture assistant on a second PC); not a dependency or permission for the single-PC stack.

##### 17. Operating readiness, maintenance and retirement checklist

**Approval and decommission boundaries:** authorize public push/deploy, signing, contacting users, premium/API charges, elevation, irreversible deletion, production data migration and key revocation separately.

##### 18. Qualification contract and convergence disposition

**Native-service rules:** OpenCode's CLI may start a shared background service, so a no-extra-port claim is unsupported; use standalone mode and inspect listeners. **Test-target contract:** the updater test harness must accept an explicit `--guide` input, refuse any default prior-version guide and execute a fresh copy of the updater extracted from this exact guide. **Disposition:** OpenCode 2 is held and not equated with the hosted Console breach; Maya and ChatDev 2.0 are comparative candidates only. A reviewed llama.cpp fork is an optional non-concurrent single-slot A/B candidate.

### 9C. Airgapped AI co-pilot build

**Document ID:** OMNI-Airgapped-AI-Co-Pilot-Build. **Status:** reference; no authorization, target-environment acceptance, security certification or live test implied; fit, compatibility, policy and allowed use need target-environment verification (kernel 3, 6).

---

#### 1. Purpose & Architecture

##### 1.1 What This System Does

A two-PC design for local, private, AI-powered assistance where network access is restricted, monitored, or unavailable. It is a **local, physically separated AI co-pilot design**, not proof of security, authorized monitoring, or approved handling of confidential content. Use it only where the source device, content owner, and applicable workplace or exam rules explicitly permit capture and local AI processing.

##### 1.2 Core Architecture

PC A (workstation, may be restricted or monitored) -> HDMI splitter -> capture card -> PC B (runs PCH, the owner's chosen local screen-capture AI assistant (name, source, licence and version in the owner's parts record; look up at runtime), the AI assistant, and OBS Studio; physically isolated). One-way video only. Each PC has its own input device.

##### 1.3 Core Principle

The intended configuration has no USB or network data connection between the PCs, but HDMI carries display and control signaling and is not a certified one-way security boundary. This topology alone cannot prove invisibility, undetectability, data-handling compliance, or authorization.

---

#### 2. Parts List

**Look up at runtime** (kernel section 3.1-3.2): current models, specs and compatibility of the parts classes below; source: vendor's official product pages and manuals; freshness: matches the unit in hand; cite: source title, URL and access date; if unverifiable: label UNVERIFIED and cap the claim; do not guess.

Parts classes and selection criteria: two identical small-form-factor Windows 10/11 Pro PCs sized for the local model PCH uses; a monitor on PC B; a keyboard/mouse on PC A; a wireless input combo on PC B (disclose it in monitored settings); an HDMI splitter (1 in, 2 out) with EDID management and normal HDCP handling; a USB HDMI capture card meeting the chosen resolution and frame rate; rated HDMI cables. Optional USB Wi-Fi adapter for PC B only where separately authorized.

---

#### 3. Hardware Assembly

##### 3.2 Cable Connections

1. PC A HDMI out -> splitter HDMI IN.
2. Splitter OUT 1 -> monitor HDMI input.
3. Splitter OUT 2 -> capture card HDMI IN.
4. Capture card USB -> PC B USB 3.0 port.
5. Splitter USB power -> approved standalone USB power adapter; avoid a PC A USB connection when hardware isolation matters.
6. Input combo receiver -> PC B USB port.

##### 3.3 Physical Placement

Equipment safe, accessible and inspectable; declare PC B where required; the input combo is an approved secondary input only.

---

#### 4. PC Setup

##### 4.1 PC A

1. Install Windows 10/11 Pro and updates; install required work software (including any monitoring/proctoring tools).
2. Set display resolution and refresh rate; turn off notifications and taskbar badges.

##### 4.2 PC B

1. Install Windows 10/11 Pro, updates, OBS Studio from its official site; install PCH from the provided source and configure the preferred provider/model.
2. Set Extend these displays; identify the monitor for fullscreen output; hide the taskbar on secondary displays (or auto-hide).
3. Connect and test the input combo receiver.

---

#### 5. OBS Studio Configuration

**Look up at runtime** (kernel section 3.1-3.2): current OBS menu paths and option names; source: OBS Studio's official documentation; freshness: matches the installed OBS version; cite: source title, URL and access date; if unverifiable: label UNVERIFIED and cap the claim; do not guess.

##### 5.1-5.3 Source and projector

Add a Video Capture Device source for the capture card (resolution matching PC A, 30 or 60 FPS, NV12 or I420), then Program pane -> Fullscreen Projector (Program) on the monitor connected to the splitter.

##### 5.5 Capture Border

Treat any Windows capture border or privacy indicator as required platform behavior, not something to suppress in order to hide capture or monitoring. If a border intrudes on an approved display, change capture method or Windows privacy settings only where the approved plan permits.

---

#### 6. PCH Integration

Launch PCH on PC B and keep it running in the background.

**Look up at runtime** (kernel section 3.1-3.2): the PCH shortcut map; source: the installed PCH version's own settings/help; freshness: matches the installed version; cite: source title and access date; if unverifiable: label UNVERIFIED and cap the claim; do not guess. Shortcuts seen on one version: Alt+A Capture, Alt+S Ask, Alt+D Display Answer, Alt+Q Hide, Alt+L Live Listening preflight/stop, Alt+Z Quit (twice within two seconds); others (monitor, click-through, settings, region) vary.

Test: Alt+A, Alt+S, Alt+D (overlay), Alt+Q (hide).

---

#### 7. Operational Flow

Pre-session: power on both PCs, log into the work environment on PC A, verify the clean Fullscreen Projector in OBS, start PCH, place the combo in an openly declared, accessible location. During: read on PC B's monitor, use Capture, Ask, Display Answer, Hide Answer. End: close work on PC A, Esc to exit the projector, close OBS, shut down both PCs.

---

#### 8. Troubleshooting

No image or No Signal: power the splitter and PC A. Wrong resolution: monitor on OUT 1, powered before PC A (EDID). Yellow border: expected platform behavior, see 5.5; do not suppress it to hide capture. Taskbar over projector: hide it on secondary displays. Windowed projector: use Fullscreen Projector (Program). Shortcuts ignored: restart PCH, check the combo.

---

#### 9. Authorization, Visibility, and Platform Constraints

- **Physical visibility**: keep the setup openly declared and obtain explicit approval; do not conceal an input device; keep cabling safe and accessible and disclose capture hardware where required; obtain approval for a second computer where monitored or restricted.
- **Behavioral**: unexpected input activity is a compliance issue in monitored environments; use only permitted interactions; do not use a second-device workflow when rules prohibit outside assistance.
- **HDMI**: HDMI/EDID behavior may expose or alter the signal path; no invisibility guarantee. Validate resolution and display compatibility with approved equipment; do not disguise unauthorized hardware. The splitter handles HDCP normally; no bypass.
- **Proctored or monitored platforms**: capture or AI assistance may be prohibited regardless of technical detection. **Do not deploy without explicit permission.**

---

#### 10. Security & Privacy Principles

##### 10.1 Core Principles

1. **Isolation**: PC B never touches PC A's OS, network, or USB. Only HDMI video.
2. **No direct software connection**: ordinary network/USB paths are isolated; endpoint, physical and display-path detection and policy restrictions may still apply.
3. **Minimal footprint**: every device, including PC B and its input device, is declared and approved where required.
4. **No intended application return channel**: HDMI control signals mean this is not a certified one-way data diode.
5. **Radio control**: disable or manage Wi-Fi/Bluetooth and other radios as the approved environment requires; there is no universal absence-of-RF guarantee.
6. **Local processing**: PCH runs locally on PC B. No cloud transmission unless configured.

##### 10.2 Operational Rules

- Keep both PCs patched.
- No network connection and no USB data connection between PC A and PC B.
- Verify OBS recording, streaming, replay-buffer, logs, capture permissions, and storage settings against the authorized data-handling plan; do not assume it never records.

---

#### 11. Known Limitations

Proctored or restricted workflows: **NOT APPROVED unless explicitly authorized**; do not infer permission from equipment operation. Radio-enabled devices may remain detectable: verify the permitted configuration, no invisibility claim. Additional devices and capture paths can be observable: disclose/approve where required.

---

*This guide does not replace compatibility tests, vendor instructions, approval for video capture, or qualified information-security review.*
