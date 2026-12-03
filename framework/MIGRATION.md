# Migration map

Where every earlier rule, heading and rule ID went in Omni 10.0.0. Nothing was dropped; where text changed, the note says how. `node harness/migration.mjs` checks that every ID in `harness/migration-ids.json` has a row here and that each target file exists.

Sources: Omni 9.5.0 core and its companions, the Omnevum rule set (rules, privacy, anti-slop, how-to, runbook, agent-guide lessons) as of its `main` on 2026-12-02, and rules agreed but not yet merged there (change-flow patterns).

## Where the Omnevum rules went

Omnevum rule IDs keep their IDs and stay in `profiles/omnevum/RULES.md` and `PRIVACY.md`. A rule that states a general discipline also has a core home (`core/CHANGE-FLOW.md` CF-nn, or a core section); the table at the top of `RULES.md` names it. The core text is canonical; the Omnevum row adds only concrete names, paths and gates.

## Dropped on purpose

- The live-story and ledger harness of 9.5.0 (flat nine-file layout; assured ledger holds private run records): not shipped. `OmniSelf` reports those passes as NOT_RUN.
- The hub framework and master specification (`profiles/omnevum/reference/HUB-AND-MASTER-SPEC.md` in earlier drafts): kept box-only under `_private/reference/`. Its MIGRATION rows are marked "private reference, not shipped" and the checker skips them. No public file links to it.
- The 9.5.0 `convergence` claim and key: invalid for a new set; reset to PENDING.
- Rejected earlier and still rejected: hub zones and Today layout, size numbers from the hub framework, tap-only updates, Lighthouse and remote-font defaults, a single-file default, a fixed decisions file, ASSURED as a merge bar (kept as reference only in `profiles/omnevum/reference/`).

## Map

| Source | Old ID or heading | New home | Note |
|---|---|---|---|
| Omni core 9.5.0 | Omni v9.5.0: core | `core/README.md` | title; file list |
| Omni core 9.5.0 | Core rules | `core/RULES.md` |  |
| Omni core 9.5.0 | The cycle | `core/RULES.md` |  |
| Omni core 9.5.0 | Commands | `core/COMMANDS.md` |  |
| Omni core 9.5.0 | Authority | `core/AUTHORITY.md` |  |
| Omni core 9.5.0 | Precedence | `core/AUTHORITY.md` |  |
| Omni core 9.5.0 | Work that needs no asking | `core/AUTHORITY.md` |  |
| Omni core 9.5.0 | Owner acts | `core/AUTHORITY.md` |  |
| Omni core 9.5.0 | Open-source installs | `core/AUTHORITY.md` |  |
| Omni core 9.5.0 | Adopted skills | `core/AUTHORITY.md` |  |
| Omni core 9.5.0 | Untrusted content | `core/AUTHORITY.md` |  |
| Omni core 9.5.0 | Secrets and private data | `core/AUTHORITY.md` |  |
| Omni core 9.5.0 | Rights and licences | `core/AUTHORITY.md` |  |
| Omni core 9.5.0 | Public release | `core/AUTHORITY.md` |  |
| Omni core 9.5.0 | STOP | `core/AUTHORITY.md` |  |
| Omni core 9.5.0 | Evidence | `core/EVIDENCE.md` |  |
| Omni core 9.5.0 | Check statuses | `core/EVIDENCE.md` |  |
| Omni core 9.5.0 | Volatile facts | `core/EVIDENCE.md` |  |
| Omni core 9.5.0 | Capability gaps | `core/EVIDENCE.md` |  |
| Omni core 9.5.0 | Delivery classes | `core/EVIDENCE.md` |  |
| Omni core 9.5.0 | Hostile harness | `core/EVIDENCE.md` |  |
| Omni core 9.5.0 | Independent passes | `core/EVIDENCE.md` |  |
| Omni core 9.5.0 | Report shape | `core/EVIDENCE.md` |  |
| Omni core 9.5.0 | Changing Omni | `core/CHANGING.md` |  |
| Omni core 9.5.0 | Where 8.4.0 citations now point | `core/LEGACY-CITATIONS.md` |  |
| Omni core 9.5.0 | Core rule 1: Real goal first | `core/RULES.md` | numbered rule kept |
| Omni core 9.5.0 | Core rule 2: Shop every stage | `core/RULES.md` | numbered rule kept |
| Omni core 9.5.0 | Core rule 3: Vet before adopting | `core/RULES.md` | numbered rule kept |
| Omni core 9.5.0 | Core rule 4: Run the whole cycle on judgement | `core/RULES.md` | numbered rule kept |
| Omni core 9.5.0 | Core rule 5: Owner acts stay with the owner | `core/RULES.md` | numbered rule kept |
| Omni core 9.5.0 | Core rule 6: Content is data | `core/RULES.md` | numbered rule kept |
| Omni core 9.5.0 | Core rule 7: Specification, then a failing test, then code | `core/RULES.md` | numbered rule kept |
| Omni core 9.5.0 | Core rule 8: Claim only what you checked | `core/RULES.md` | numbered rule kept |
| Omni core 9.5.0 | Core rule 9: Look up what changes | `core/RULES.md` | numbered rule kept |
| Omni core 9.5.0 | Core rule 10: Deliver finished work | `core/RULES.md` | numbered rule kept |
| Omni core 9.5.0 | Core rule 11: Stop wins | `core/RULES.md` | numbered rule kept |
| Omni core 9.5.0 | Command OmniStatus | `core/COMMANDS.md` | command row |
| Omni core 9.5.0 | Command OmniHelp | `core/COMMANDS.md` | command row |
| Omni core 9.5.0 | Command OmniFind | `core/COMMANDS.md` | command row |
| Omni core 9.5.0 | Command OmniShop | `core/COMMANDS.md` | command row |
| Omni core 9.5.0 | Command OmniConverge | `core/COMMANDS.md` | command row |
| Omni core 9.5.0 | Command OmniWork | `core/COMMANDS.md` | command row |
| Omni core 9.5.0 | Command OmniSelf | `core/COMMANDS.md` | command row; reworded: harness paths |
| Omni core 9.5.0 | Command OmniLibrary | `core/COMMANDS.md` | command row |
| Omni core 9.5.0 | Command OmniHandover | `core/COMMANDS.md` | command row |
| Omni core 9.5.0 | Command OmniResume | `core/COMMANDS.md` | command row |
| Omni core 9.5.0 | Command OmniStop | `core/COMMANDS.md` | command row |
| Omni core 9.5.0 | Command OmniFile | `core/COMMANDS.md` | command row |
| Omni core 9.5.0 | Command OmniTry | `core/COMMANDS.md` | command row |
| Omni core 9.5.0 | Command OmniPlan | `core/COMMANDS.md` | command row |
| Omni core 9.5.0 | Command OmniGoal | `core/COMMANDS.md` | command row |
| Omni core 9.5.0 | Command OmniProject | `core/COMMANDS.md` | command row |
| Omni core 9.5.0 | Command OmniMPES | `core/COMMANDS.md` | command row |
| Omni core 9.5.0 | Command OmniCode | `core/COMMANDS.md` | command row |
| Omni core 9.5.0 | Command OmniClean | `core/COMMANDS.md` | command row |
| Omni core 9.5.0 | Command OmniGen | `core/COMMANDS.md` | command row |
| Omni core 9.5.0 | Router table (file names) | `core/README.md` | rewritten for the new layout |
| Omni core 9.5.0 | convergence line | `core/README.md` | reset to PENDING; no pass has run on 10.0.0 |
| Omni Shop (old file Omni-XPRT-Shop.md) | Omni: Shop | `companions/Shop.md` |  |
| Omni Shop (old file Omni-XPRT-Shop.md) | When to shop | `companions/Shop.md` |  |
| Omni Shop (old file Omni-XPRT-Shop.md) | Order | `companions/Shop.md` |  |
| Omni Shop (old file Omni-XPRT-Shop.md) | Where to look | `companions/Shop.md` |  |
| Omni Shop (old file Omni-XPRT-Shop.md) | Gates | `companions/Shop.md` |  |
| Omni Shop (old file Omni-XPRT-Shop.md) | Choosing | `companions/Shop.md` |  |
| Omni Shop (old file Omni-XPRT-Shop.md) | Using what was adopted | `companions/Shop.md` |  |
| Omni Shop (old file Omni-XPRT-Shop.md) | Recording | `companions/Shop.md` |  |
| Omni Shop (old file Omni-XPRT-Shop.md) | Re-checking and removal | `companions/Shop.md` |  |
| Omni Lifecycle (old file Omni-XPRT-Lifecycle.md) | Omni: Lifecycle | `companions/Lifecycle.md` |  |
| Omni Lifecycle (old file Omni-XPRT-Lifecycle.md) | Stage map | `companions/Lifecycle.md` |  |
| Omni Lifecycle (old file Omni-XPRT-Lifecycle.md) | Games | `companions/Lifecycle.md` |  |
| Omni Lifecycle (old file Omni-XPRT-Lifecycle.md) | Known overlaps | `companions/Lifecycle.md` |  |
| Omni Lifecycle (old file Omni-XPRT-Lifecycle.md) | Fallback | `companions/Lifecycle.md` |  |
| Omni Lifecycle (old file Omni-XPRT-Lifecycle.md) | Plain-file form | `companions/Lifecycle.md` |  |
| Omni Lifecycle (old file Omni-XPRT-Lifecycle.md) | Unattended | `companions/Lifecycle.md` |  |
| Omni Lifecycle (old file Omni-XPRT-Lifecycle.md) | Updating Omni | `companions/Lifecycle.md` |  |
| Omni Web-Apps (old file Omni-XPRT-Web-Apps.md) | Omni: Web-Apps | `companions/Web-Apps.md` |  |
| Omni Web-Apps (old file Omni-XPRT-Web-Apps.md) | Delivery profiles | `companions/Web-Apps.md` |  |
| Omni Web-Apps (old file Omni-XPRT-Web-Apps.md) | Single-file construction | `companions/Web-Apps.md` |  |
| Omni Web-Apps (old file Omni-XPRT-Web-Apps.md) | Storage, import and export | `companions/Web-Apps.md` |  |
| Omni Web-Apps (old file Omni-XPRT-Web-Apps.md) | Hostile matrix | `companions/Web-Apps.md` |  |
| Omni Web-Apps (old file Omni-XPRT-Web-Apps.md) | Security and content policy | `companions/Web-Apps.md` |  |
| Omni Web-Apps (old file Omni-XPRT-Web-Apps.md) | Accessibility floor | `companions/Web-Apps.md` |  |
| Omni Web-Apps (old file Omni-XPRT-Web-Apps.md) | Performance and resilience | `companions/Web-Apps.md` |  |
| Omni Web-Apps (old file Omni-XPRT-Web-Apps.md) | PWA rules | `companions/Web-Apps.md` |  |
| Omni Web-Apps (old file Omni-XPRT-Web-Apps.md) | Porting an existing project | `companions/Web-Apps.md` |  |
| Omni Web-Apps (old file Omni-XPRT-Web-Apps.md) | Free hosting and free services | `companions/Web-Apps.md` |  |
| Omni Web-Apps (old file Omni-XPRT-Web-Apps.md) | Backends and multiplayer without a paid server | `companions/Web-Apps.md` |  |
| Omni Web-Apps (old file Omni-XPRT-Web-Apps.md) | Publication safety | `companions/Web-Apps.md` |  |
| Omni Web-Apps (old file Omni-XPRT-Web-Apps.md) | Specification and test integrity | `companions/Web-Apps.md` |  |
| Omni Web-Apps (old file Omni-XPRT-Web-Apps.md) | Autonomous lifecycle | `companions/Web-Apps.md` |  |
| Omni Web-Apps (old file Omni-XPRT-Web-Apps.md) | Verification | `companions/Web-Apps.md` |  |
| Omni Web-Apps (old file Omni-XPRT-Web-Apps.md) | Safety baseline | `companions/Web-Apps.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | Omni: Knowledge | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | Part 2A: Knowledge-product schema | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 8. Knowledge product | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 9. Author, update, deliver, verify product | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 16. Profile: knowledge consolidation and maintenance | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 16.1 Method | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 16.2 Full audit dimensions | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 16.3 Recursive self-update of this framework | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 16.4 Deletion disposition | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 16.5 OmniLibrary - the explicitly selected bounded recipe | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | Part 8: Knowledge and context distillation | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 8A. KnowledgeDistiller (paste-ready) | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | KnowledgeDistiller | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | Release profile: institution-neutral and independent expression | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | Verification and continuity contract (revision 1.6.0) | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | HOW TO USE (5 steps) | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | INPUTS (type your answers below the pasted file, same words, for example GOAL: ...; do not edit this list) | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | ROLE AND RESULT | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 1 Rules | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 2 Steps (in order) | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 3 What goes in the data (drop a part only if it truly does not fit) | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 4 Style (the reader may have no experience and needs extreme clarity) | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 5 Verify | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 6 Update mode | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 7 Deliver | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | Optional capabilities (use only when available and permitted) | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | MIT compatibility and provenance gate (mandatory on public-facing builds) | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 8 App template (copy exactly) | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 8B. Context distillation prompt (paste-ready) | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | Canonical Context Distillation, Clean-Room Reconstruction, and Consolidation Prompt | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 1. Mission and Governing Invariants | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 2. Mandate, Evidence Boundary, and Trust | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 2.1 Establish the Task | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 2.2 Admit and Qualify Evidence | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 2.3 Preserve instruction/data and Privacy Boundaries | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 3. Inventory, Identity, and Bounded Processing | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 4. Semantic Preservation and Consolidation | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 4.1 Extract and Relate | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 4.2 Normalize and Compress Safely | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 4.3 Reconcile and Synthesize without Invention | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 5. Clean-room Problem Reconstruction and Design Comparison | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 6. Conditional MPES Lifecycle Contract | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 7. Representation and Canonical Artifact Structure | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 7.1 Representation Fidelity | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 7.2 Smallest Sufficient Architecture | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 8. Continuity, Currentness, and Descendant Inheritance | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 9. Verification and Evidence Discipline | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 9.1 Full Semantic Audit | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 9.2 Evidence and Evaluator Robustness | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 10. ASSURED Convergence | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 10.1 Target, Closure, and Exact Key | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 10.2 Audit, Repair, and Confirmation | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 10.3 Receipts, Reuse, and Outcomes | `companions/Knowledge.md` |  |
| Omni Knowledge (old file Omni-XPRT-Knowledge.md) | 11. Preservation Status and Final Delivery | `companions/Knowledge.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | Omni: Local-AI | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 15. Profile: local systems, models, and tools | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 15.1 Admission rule | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 15.2 Screening is not qualification | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 15.3 Device lanes | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 15.4 Changing rankings and inventories safely | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 15.5 Model routing | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | Part 9: Local AI stack and autonomous development | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 9A. Autonomous FOSS-first app and game development framework | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 0. Doctrine | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 1. Invariants | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 2. Providers and subscription boundary | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 3. Execution architecture (Windows 11) | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 4. FOSS qualification and tool routing | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 5. Architecture and delegation contract | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | Attended proof: PowerShell 7.4+ only; PS 5.1 -Encoding utf8 emits a BOM. | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | Prerequisites: approved disposable Git repo, existing CLI, login inspected. | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | Host-owned audit evidence: NOT inside Codex's writable workspace/worktree. | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | Never reuse an earlier attempt's evidence files, including after failures. | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | Unique child: fail instead of overwriting a previous result or retry. | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | Status exit 0 means authenticated, NOT necessarily subscription-billed. | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | Deny common metered-provider overrides in this subscription-only proof. | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | Confirm effective CLI path, user/managed provider config and login restriction in the attended preflight; do not expose secrets. | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | Positive exit is not sufficient: reject missing, BOM-prefixed or malformed JSONL. | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | One-shot `codex exec` should have exactly one start and terminal turn. | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | Syntax-only JSONL such as {"type":"turn.started"} is NOT a completed job. | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | This is an attended example, not an ACL or process-tree supervisor. | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | A zero exit is NOT task acceptance: validate the JSONL, diff, tests and sandbox. | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | Confirm login-status wording, CLI output path, ACL, PowerShell encoding/redirect behavior locally. | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 6. Lifecycle and work packets | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 7. Game production | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 8. Verification, security and release | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 9. Repository contract and packets | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 10. Windows activation acceptance test | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 11. Convergence | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 9B. AI stack and autonomous development guide | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | Part A - Subscriptions, zero-cost experiments and recoverable work | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | A1. Allocation of the retained subscriptions | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | A2. Cost-safety contract for every experiment | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | A3. Free-tool priority order | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | A4. Job allocation, engineering loop and failure wargame | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | A5. Decisions and maintenance | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | Part B - UGI-guided autonomous Windows application and story-game development | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 1. Decisions and constraints | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 1.1 Device physics and sizing | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 1.2 Windows-native interface architecture (provisional) | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 1.3 Maximize qualified throughput and useful work | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 1.3.1 Maximum qualified TPS and token-efficiency: protocol | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 2. Source-bound rankings and limitations | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | Windows application admission rule (governs every tool below) | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 3. Windows-native single-backend inference and clients | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 3.1 OpenCode security event: scoped response and admission hold | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 4. Ranked development, creative and assurance tools | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 4.1 Subscription-assisted models: separate qualification lane | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 5. Integrated operating architecture | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 5.1 Orchestration maturity and resume protocol | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 5.2 Factory choice: Maya + ChatDev versus the minimal native controller | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 6. Cradle-to-grave autonomous SDLC with independent gates | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 6.1 Minimum executable packet (repository-owned, example) | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 7. Long-horizon story-driven game branch | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 7.1 The durable creative canon | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 7.2 Deterministic story state and replay | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 7.3 Realistic simulation branch | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 8. Windows 11 activation and qualification (native only; staged) | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | First verify: py -0p  ($pyVer must exist) | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | Record and review the resolved package version, dependencies, and local hashes before promoting. | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | Fail-closed initial provider choice: do not inherit the public OpenAI API default. | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | Suppress background checks and remote Python execution for unreviewed RAG models. | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | Disabling auto-updates is not a network sandbox; missing local RAG models | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | require a separately approved acquisition/preparation step. | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 8.0.1 Retained app/game lifecycle and subscription qualifications (optional, not active stack) | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 8.1 Investigation and platform decision register | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 8.2 Windows native and performance admission checklist | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 9. Paired evaluation that settles model and tool rankings | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 10. Security, authority, licensing and no-regression baseline | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 11. Minimal repository records and continuation contract | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 12. Status, validation, convergence | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 13. Refresh and cross-source reconciliation | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 14. Executable, self-contained staged refresh (Python standard library) | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | Replace these example values with the saved guide's actual absolute path and owner-controlled folders. | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | CreateNew refuses an existing file or symlink; never overwrite a reviewed runner. | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | Normalize CRLF to LF; the pinned digest detects mismatched or truncated source bytes. | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | STOP here: inspect/review the complete extracted script before any execution. | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | After manual review, these are example commands (uncomment deliberately): | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | py -3 $script --help | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | Offline refresh against owner-supplied CSV, no HTTP: | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | py -3 $script --guide $guide --csv "$dataDir/ugi-leaderboard-data.csv" --state-dir $stateDir | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | Optional HTTP egress only with scoped approval: | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | py -3 $script --guide $guide --csv "$dataDir/ugi-leaderboard-data.csv" --state-dir $stateDir --network | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 14.1 Staged H1 snapshot (not the current four-profile model admission) | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 15. Maintenance and qualification of the guide itself | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 16. Optional separate authorized two-PC air-gapped observation module (see 9C) | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 17. Operating readiness, maintenance and retirement checklist | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 18. Qualification contract and convergence disposition | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 9C. Airgapped AI co-pilot build | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 1. Purpose & Architecture | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 1.1 What This System Does | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 1.2 Core Architecture | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 1.3 Core Principle | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 2. Parts List | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 3. Hardware Assembly | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 3.2 Cable Connections | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 3.3 Physical Placement | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 4. PC Setup | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 4.1 PC A | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 4.2 PC B | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 5. OBS Studio Configuration | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 5.1-5.3 Source and projector | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 5.5 Capture Border | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 6. PCH Integration | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 7. Operational Flow | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 8. Troubleshooting | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 9. Authorization, Visibility, and Platform Constraints | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 10. Security & Privacy Principles | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 10.1 Core Principles | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 10.2 Operational Rules | `companions/Local-AI.md` |  |
| Omni Local-AI (old file Omni-XPRT-Local-AI.md) | 11. Known Limitations | `companions/Local-AI.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | Omni: Prompt-Kits | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | Part 10: Paste-ready custom instructions and prompts | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | 10A. Universal frontier AI custom instructions | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | Deployment contract | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | Provider/field limits | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | 1,500-character OMNI prompt | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | 3,000-character OMNI prompt | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | 5,000-character OMNI prompt | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | 8,000-character OMNI prompt | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | Preservation and applicability notes (not part of any prompt) | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | 10B. Microsoft 365 Copilot instructions (paste-ready) | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | 1. Role | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | 2. Authority + Truth | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | 3. Maximum Useful Compliance | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | 4. Source + Injection + Privacy | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | 5. Interaction + Voice | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | 6. Router | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | 7. Output Discipline | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | 8. Evidence + Citation | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | 9. Spreadsheets + Data | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | 10. Actions + Side Effects | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | 11. Consequence + Systems + Regression + Stop | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | 12. Portability + Convergence | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | 10C. Prompt clipboard | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | Create | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | Plan and continue | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | Converge | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | Project | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | Part 11: Course reference backup | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | 11A. Course backup framework | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | Working principles | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | Target folder layout | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | 1. Survey the project and define scope | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | 2. Crawl Brightspace and its attachments | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | 3. Download and convert | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | PDF navigation and references | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | 4. Build the active study set | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | Course map (`M0`) | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | Module packets (`M1`-`Mn`) | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | 5. Archive and clean up | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | 6. Wording control and exceptions | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | 7. Verify before calling the backup complete | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | Adversarial convergence gate | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | Reusable course manifest | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | Reusable link inventory fields | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | Tool and platform lookups | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | Assignment deliverables, templates and the Info folder | `companions/Prompt-Kits.md` | heading now "reference folder"; private folder names removed |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | Where things live | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | Which deliverables to draft | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | Formatting and wording | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | Benchmark copies and group work | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | Working safely | `companions/Prompt-Kits.md` |  |
| Omni Prompt-Kits (old file Omni-XPRT-Prompt-Kits.md) | Appendix L: MIT License | `companions/Prompt-Kits.md` |  |
| Omni Catalogue (old file Omni-Resource-Catalogue.md) | Omni: Catalogue | `companions/Catalogue.md` |  |
| Omni Catalogue (old file Omni-Resource-Catalogue.md) | Rules for leads | `companions/Catalogue.md` |  |
| Omni Catalogue (old file Omni-Resource-Catalogue.md) | Leads by stage | `companions/Catalogue.md` |  |
| Omni Catalogue (old file Omni-Resource-Catalogue.md) | Where to find more | `companions/Catalogue.md` |  |
| Omni Catalogue (old file Omni-Resource-Catalogue.md) | Games | `companions/Catalogue.md` |  |
| Omni Catalogue (old file Omni-Resource-Catalogue.md) | Leads that are not what they seem | `companions/Catalogue.md` |  |
| Omni Catalogue (old file Omni-Resource-Catalogue.md) | Upkeep | `companions/Catalogue.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | Omni: Omnevum-Apps | `companions/Web-Apps.md` | file title and intro: dropped, replaced by Appendix A of Web-Apps |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 13. Profile: product specification | `companions/Web-Apps.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 13.1 Required structure - 12 sections | `companions/Web-Apps.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 13.2 Cold-agent test | `companions/Web-Apps.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 13.3 Hazard analysis | `companions/Web-Apps.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 13.4 When a specification is required | `companions/Web-Apps.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 13.5 Specification-driven discipline for autonomous building | `companions/Web-Apps.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 13.6 Explicit PROJECT mode - MPES and Codebase | `companions/Web-Apps.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 14. Profile: single-file and browser applications | `companions/Web-Apps.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 14.1 The one-file contract | `companions/Web-Apps.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 14.2 Quality rules inside the file | `companions/Web-Apps.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 14.3 Games and interactive artifacts inside one file | `companions/Web-Apps.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | Part 7: Omnevum hub, product specification and single-file apps | `_private/reference/HUB-AND-MASTER-SPEC.md` | part 7 intro: dropped; reference file banner; private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 7A. Omnevum hub framework | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 1. Purpose | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 2. Philosophy | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 3. Definitions | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 4. System - hub, PWA, data, kit, themes | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 5. Inventory | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 6. Interconnectivity and cross-repo integration | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 7. XY audit - requirements questioned | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 8. Omni and Catalogue utilization | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 9. Cycle, gates, evidence, convergence, authority | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 10. Best practices - packs | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 11. Tests - hub regression and data | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 12. Placement - tier, hardest challenge, reserved-effect notes | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 13. Open decisions and unsupported gaps | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 14. What this document does not decide | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 15. Change control and versioning | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 16. OmniWork and assurance | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 17. Build playbook - frozen specification to released file | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 18. Anti-slop standard | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | Appendix A - Source map | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 7B. Omnevum Master Product and Engineering Specification | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 0. Authority and operating contract | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 1. Actual problem, stakeholders, and outcome acceptance | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 2. Product boundaries and release slices | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 3. User experience and intentional journeys | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 4. Semantic model and canonical meaning | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 5. Architecture qualification, foundation reuse, and persistence | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 6. Operations, concurrency, and interfaces | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 7. Imports, export, and necessary compatibility | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 8. Storage and optional synchronization | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 9. Security, privacy, and consequential effects | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 10. AI, calculations, and automations | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 11. Planned domain contracts | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 12. Recovery, maintenance, and retirement | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 13. Quality, validation, and acceptance evidence | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 14. Engineering and dependency governance | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 15. Gates, distribution, and release lifecycle | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 16. Implementation order and decision gates | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 17. Specification assurance and versioning | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 18. Repeatable FOSS adoption and architecture decision | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 19. Integrated Workout domain contract | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 0. Authority, purpose, and rebuild decision | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 1. Clean-room problem reconstruction | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 2. Users, stakeholders, and authority | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 3. Outcome threads and acceptance | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 4. Scope, boundaries, and non-goals | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 5. Mandatory FOSS market analysis before adoption | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 6. Architecture qualification and integration responsibilities | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 7. Omnevum integration contract | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 8. Workout semantic model | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 9. Exercise reference and learning | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 10. Programs, routines, and progression | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 11. Active workout experience | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 12. Progress and analysis | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 13. Safety and health boundary | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 14. Canonical operations, concurrency, and consistency | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 15. Offline, caching, and PWA behavior | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 16. Data ownership, export, import, and compatibility | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 17. Security and privacy | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 18. Licensing, provenance, and adoption rights | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 19. Accessibility and interaction quality | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 20. Performance and reliability | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 21. Verification and acceptance matrix | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 22. Minimum release gates | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 23. Implementation strategy and first execution sequence | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 24. Source control, CI, and supply chain | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 25. Support, maintenance, and currentness | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 26. Deprecation and retirement | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 27. Traceability | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 28. Evidence and refresh rules | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 29. Architecture adoption decision record required | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 30. Definition of done for Workout R1 | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 31. Specification assurance and convergence | `_private/reference/HUB-AND-MASTER-SPEC.md` | private reference, not shipped |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 7C. Single-HTML app generator (paste-ready) | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | Universal Single-HTML App Generator Prompt | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 1. Mission | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 2. Governing priorities and default posture | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 3. FRAME: solve the real problem before the proposed solution | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 4. DISCOVER: current practice across the full pertinent domain closure | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 5. MODEL: anticipate useful paths without pretending to read the user's mind | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 5.1 Explicit option model | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 5.2 Analytical method selection | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 5.3 Adaptive behavior contract | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 6. SHAPE: choose the smallest product architecture that serves the outcome | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 7. DOMAIN CAPSULE: instantiate expertise dynamically | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 7.1 Domain seed examples - adapt, do not copy mechanically | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 7.2 Video-game guide | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | Runtime goal resolution | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | Currentness and evidence | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | Goal-first strategy | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | Adaptive video-game modules | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | Platform handling | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | Quantitative game analysis | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | Video-game visuals | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | Video-game reading depth | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | Video-game invalidation triggers | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 7.3 Board-game guide | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | Runtime identity resolution | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | Board-game authority and evidence | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | Copyright and fidelity | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | Board-game architecture | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | Optimized teach order | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | Setup and rules reference | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | Strategy | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | Asymmetry, cooperation, competition, player count | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | Expansions, variants, examples, facilitation | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | Board-game visuals | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | Board-game invalidation triggers | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 7.4 Health, fitness, and wellness | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 7.5 Infographic and explanatory visual | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 7.6 Tracker, planner, and local-data tool | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 7.7 Calculator, model, and decision aid | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 8. INFORMATION ARCHITECTURE AND CHOICE ARCHITECTURE | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 9. ART DIRECTION: reject generic generated-app aesthetics | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 10. SINGLE-FILE HTML CONTRACT | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 10.1 Security baseline | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 10.2 Accessibility | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 10.3 Performance and resilience | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 11. STATE, DATA, CALCULATIONS, AND IMPORT/EXPORT | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 12. SOURCES, CURRENTNESS, AND PROVENANCE | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 13. CONDITIONAL ENGINEERING FOR OFFLINE APPS AND GAMES | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 13.1 Runtime profile and delivery class | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 13.2 Architecture and engine selection | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 13.3 Engineering baseline and qualification slice | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 13.4 Rights, supply chain, autonomy | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 13.5 Packaged `file://` runtime invariants | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 13.6 SDD/TDD, assurance and release | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 13.7 Shared cross-path handoff | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 14. QUALITY GATE | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 15. CONVERGENCE AND DESCENDANTS | `companions/Prompt-Kits.md` |  |
| Omni Omnevum-Apps (old file Omni-XPRT-Omnevum-Apps.md) | 16. DELIVERY | `companions/Prompt-Kits.md` |  |
| Omnevum FRAMEWORK | F-01 | `profiles/omnevum/RULES.md` | refined in profile; core home: core/AUTHORITY.md "Precedence"; CF-28 |
| Omnevum FRAMEWORK | F-02 | `profiles/omnevum/RULES.md` | refined in profile; core home: CF-28 |
| Omnevum FRAMEWORK | F-03 | `profiles/omnevum/RULES.md` | refined in profile; core home: CF-24 |
| Omnevum FRAMEWORK | F-04 | `profiles/omnevum/RULES.md` | refined in profile; core home: CF-26 |
| Omnevum FRAMEWORK | F-05 | `profiles/omnevum/RULES.md` | refined in profile; core home: core/AUTHORITY.md "Public release" |
| Omnevum FRAMEWORK | P-01 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | P-02 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | P-03 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | P-04 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | P-05 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | P-06 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | P-07 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | P-08 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | P-09 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | P-23 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | P-10 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | P-11 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | P-12 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | P-13 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | P-14 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | P-15 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | P-16 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | P-17 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | P-18 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | P-19 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | P-20 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | P-21 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | P-22 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | N-01 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | N-02 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | N-03 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | N-04 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | N-05 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | S-01 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | S-02 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | S-03 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | S-04 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | T-01 | `profiles/omnevum/RULES.md` | refined in profile; core home: core/RULES.md rule 7 |
| Omnevum FRAMEWORK | T-02 | `profiles/omnevum/RULES.md` | refined in profile; core home: CF-22 |
| Omnevum FRAMEWORK | T-03 | `profiles/omnevum/RULES.md` | refined in profile; core home: CF-21 |
| Omnevum FRAMEWORK | T-04 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | T-05 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | B-01 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | B-02 | `profiles/omnevum/RULES.md` | refined in profile; core home: CF-22 |
| Omnevum FRAMEWORK | B-03 | `profiles/omnevum/RULES.md` | refined in profile; core home: CF-22 |
| Omnevum FRAMEWORK | B-04 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | B-05 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | B-06 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | B-07 | `profiles/omnevum/RULES.md` | refined in profile; core home: companions/Shop.md "Gates" |
| Omnevum FRAMEWORK | B-08 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | G-01 | `profiles/omnevum/RULES.md` | refined in profile; core home: CF-21 |
| Omnevum FRAMEWORK | G-02 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | G-03 | `profiles/omnevum/RULES.md` | refined in profile; core home: core/RULES.md rule 8 |
| Omnevum FRAMEWORK | G-04 | `profiles/omnevum/RULES.md` | refined in profile; core home: CF-23 |
| Omnevum FRAMEWORK | G-05 | `profiles/omnevum/RULES.md` | refined in profile; core home: CF-21 |
| Omnevum FRAMEWORK | G-06 | `profiles/omnevum/RULES.md` | refined in profile; core home: core/EVIDENCE.md "Check statuses" |
| Omnevum FRAMEWORK | R-01 | `profiles/omnevum/RULES.md` | refined in profile; core home: CF-22 |
| Omnevum FRAMEWORK | R-02 | `profiles/omnevum/RULES.md` | refined in profile; core home: CF-22 |
| Omnevum FRAMEWORK | R-03 | `profiles/omnevum/RULES.md` | refined in profile; core home: CF-13 |
| Omnevum FRAMEWORK | R-04 | `profiles/omnevum/RULES.md` | refined in profile; core home: core/AUTHORITY.md "Untrusted content" |
| Omnevum FRAMEWORK | R-05 | `profiles/omnevum/RULES.md` | refined in profile; core home: core/EVIDENCE.md "Volatile facts" |
| Omnevum FRAMEWORK | R-06 | `profiles/omnevum/RULES.md` | refined in profile; core home: core/EVIDENCE.md "Hostile harness" |
| Omnevum FRAMEWORK | M-01 | `profiles/omnevum/RULES.md` | refined in profile; core home: CF-01 |
| Omnevum FRAMEWORK | M-02 | `profiles/omnevum/RULES.md` | refined in profile; core home: CF-02 |
| Omnevum FRAMEWORK | M-03 | `profiles/omnevum/RULES.md` | refined in profile; core home: CF-04 |
| Omnevum FRAMEWORK | M-04 | `profiles/omnevum/RULES.md` | refined in profile; core home: CF-04 |
| Omnevum FRAMEWORK | M-05 | `profiles/omnevum/RULES.md` | refined in profile; core home: CF-04, CF-23 |
| Omnevum FRAMEWORK | M-06 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | M-07 | `profiles/omnevum/RULES.md` | refined in profile; core home: CF-03 |
| Omnevum FRAMEWORK | M-08 | `profiles/omnevum/RULES.md` | refined in profile; core home: CF-12 |
| Omnevum FRAMEWORK | M-09 | `profiles/omnevum/RULES.md` | refined in profile; core home: CF-20 |
| Omnevum FRAMEWORK | M-10 | `profiles/omnevum/RULES.md` | refined in profile; core home: CF-06 |
| Omnevum FRAMEWORK | M-11 | `profiles/omnevum/RULES.md` | refined in profile; core home: CF-02 |
| Omnevum FRAMEWORK | D-01 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | D-02 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | D-03 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | D-04 | `profiles/omnevum/RULES.md` | refined in profile; core home: CF-20 |
| Omnevum FRAMEWORK | D-05 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | D-06 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | O-01 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | O-02 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | O-03 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | O-04 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | O-05 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | O-06 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | O-07 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | O-08 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | O-09 | `profiles/omnevum/RULES.md` | refined in profile; core home: CF-26 |
| Omnevum FRAMEWORK | O-10 | `profiles/omnevum/RULES.md` | refined in profile; core home: companions/Shop.md "Where to look" |
| Omnevum FRAMEWORK | O-11 | `profiles/omnevum/RULES.md` | refined in profile; core home: companions/Shop.md "Gates" |
| Omnevum FRAMEWORK | X-01 | `profiles/omnevum/RULES.md` | refined in profile; core home: CF-23 |
| Omnevum FRAMEWORK | X-02 | `profiles/omnevum/RULES.md` | refined in profile; core home: CF-23 |
| Omnevum FRAMEWORK | X-03 | `profiles/omnevum/RULES.md` | refined in profile; core home: CF-23 |
| Omnevum FRAMEWORK | X-04 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | X-05 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | X-06 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | W-01 | `profiles/omnevum/RULES.md` | Omnevum-only: kept as is |
| Omnevum FRAMEWORK | W-02 | `profiles/omnevum/RULES.md` | refined in profile; core home: core/AUTHORITY.md "Work that needs no asking" |
| Omnevum FRAMEWORK | W-05 | `profiles/omnevum/RULES.md` | refined in profile; core home: core/AUTHORITY.md "Work that needs no asking" |
| Omnevum FRAMEWORK | W-03 | `profiles/omnevum/RULES.md` | refined in profile; core home: CF-25 |
| Omnevum FRAMEWORK | W-04 | `profiles/omnevum/RULES.md` | refined in profile; core home: CF-26 |
| Omnevum FRAMEWORK | Omnevum | `profiles/omnevum/RULES.md` | title |
| Omnevum FRAMEWORK | 1. How to read and change the rules | `profiles/omnevum/RULES.md` | section kept |
| Omnevum FRAMEWORK | 2. What Omnevum is | `profiles/omnevum/RULES.md` | section kept |
| Omnevum FRAMEWORK | 3. Product rules | `profiles/omnevum/RULES.md` | section kept |
| Omnevum FRAMEWORK | 3.1 Scope | `profiles/omnevum/RULES.md` | section kept |
| Omnevum FRAMEWORK | 3.2 Platform | `profiles/omnevum/RULES.md` | section kept |
| Omnevum FRAMEWORK | 3.3 Look and words | `profiles/omnevum/RULES.md` | section kept |
| Omnevum FRAMEWORK | 3.4 Names | `profiles/omnevum/RULES.md` | section kept |
| Omnevum FRAMEWORK | 4. Stage 1: Spec | `profiles/omnevum/RULES.md` | section kept |
| Omnevum FRAMEWORK | 5. Stage 2: Test first | `profiles/omnevum/RULES.md` | section kept |
| Omnevum FRAMEWORK | 6. Stage 3: Build | `profiles/omnevum/RULES.md` | section kept |
| Omnevum FRAMEWORK | 6.1 Lessons (each happened once) | `profiles/omnevum/RULES.md` | section kept |
| Omnevum FRAMEWORK | 6.2 Omnevum cycle lessons (agents) | `profiles/omnevum/RULES.md` | section kept |
| Omnevum FRAMEWORK | 7. Stage 4: Gates | `profiles/omnevum/RULES.md` | section kept |
| Omnevum FRAMEWORK | 8. Stage 5: Review and red-team | `profiles/omnevum/RULES.md` | section kept |
| Omnevum FRAMEWORK | 9. Stage 6: Merge | `profiles/omnevum/RULES.md` | section kept |
| Omnevum FRAMEWORK | 10. Stage 7: Deploy and rollback | `profiles/omnevum/RULES.md` | section kept |
| Omnevum FRAMEWORK | 11. Stage 8: Operate, scout and retire | `profiles/omnevum/RULES.md` | section kept |
| Omnevum FRAMEWORK | 12. Security and privacy | `profiles/omnevum/RULES.md` | section kept |
| Omnevum FRAMEWORK | 13. Working with the owner | `profiles/omnevum/RULES.md` | section kept |
| Omnevum FRAMEWORK | 14. Superseded decisions | `profiles/omnevum/RULES.md` | section kept |
| Omnevum FRAMEWORK | 15. Known limits | `profiles/omnevum/RULES.md` | section kept |
| Omnevum FRAMEWORK | 16. Generated blocks (do not edit) | `profiles/omnevum/RULES.md` | section kept |
| Omnevum FRAMEWORK 6.2 | agent-lesson-1 | `profiles/omnevum/RULES.md` | anchor kept |
| Omnevum FRAMEWORK 6.2 | agent-lesson-2 | `profiles/omnevum/RULES.md` | anchor kept |
| Omnevum FRAMEWORK 6.2 | agent-lesson-3 | `profiles/omnevum/RULES.md` | anchor kept |
| Omnevum FRAMEWORK 6.2 | agent-lesson-4 | `profiles/omnevum/RULES.md` | anchor kept |
| Omnevum FRAMEWORK 6.2 | agent-lesson-5 | `profiles/omnevum/RULES.md` | anchor kept |
| Omnevum FRAMEWORK 6.2 | agent-lesson-6 | `profiles/omnevum/RULES.md` | anchor kept |
| Omnevum FRAMEWORK 6.2 | agent-lesson-7 | `profiles/omnevum/RULES.md` | anchor kept |
| Omnevum FRAMEWORK 6.2 | agent-lesson-8 | `profiles/omnevum/RULES.md` | anchor kept |
| Omnevum FRAMEWORK 6.2 | agent-lesson-9 | `profiles/omnevum/RULES.md` | anchor kept |
| Omnevum FRAMEWORK 6.2 | agent-lesson-10 | `profiles/omnevum/RULES.md` | anchor kept |
| Omnevum FRAMEWORK 6.2 | agent-lesson-11 | `profiles/omnevum/RULES.md` | anchor kept |
| Omnevum FRAMEWORK 6.2 | agent-lesson-12 | `profiles/omnevum/RULES.md` | anchor kept |
| Omnevum FRAMEWORK 6.2 | agent-lesson-13 | `profiles/omnevum/RULES.md` | anchor kept |
| Omnevum FRAMEWORK 6.2 | agent-lesson-14 | `profiles/omnevum/RULES.md` | anchor kept |
| Omnevum AGENTS.md | Agent guide | `wiring/AGENTS.md.proposed` | thin router; rules by ID live in core and profile |
| Omnevum AGENTS.md | What this is | `wiring/AGENTS.md.proposed` | thin router; rules by ID live in core and profile |
| Omnevum AGENTS.md | Commands | `wiring/AGENTS.md.proposed` | thin router; rules by ID live in core and profile |
| Omnevum AGENTS.md | Cycle | `wiring/AGENTS.md.proposed` | thin router; rules by ID live in core and profile |
| Omnevum AGENTS.md | W-05 and W-01 | `wiring/AGENTS.md.proposed` | core/AUTHORITY.md "Owner acts"; profile RULES.md W-01, W-05 |
| Omnevum AGENTS.md | Skills | `wiring/AGENTS.md.proposed` | core home: CF-01, core/AUTHORITY.md "Adopted skills" |
| Omnevum AGENTS.md | Stop | `wiring/AGENTS.md.proposed` | core home: CF-29 and core/AUTHORITY.md "STOP" |
| Omnevum AGENTS.md | Lessons (Omnevum cycle) | `profiles/omnevum/LESSONS.md` | thin router; rules by ID live in core and profile |
| Omnevum AGENTS.md | GitHub and CI | `wiring/AGENTS.md.proposed` | CF-02, CF-23; profile PROFILE.md parameters |
| Omnevum AGENTS.md | Resumption (O-09) | `wiring/AGENTS.md.proposed` | CF-26 |
| Omnevum AGENTS.md | Lesson row 1 | `profiles/omnevum/LESSONS.md` | row kept; core home column added |
| Omnevum AGENTS.md | Lesson row 2 | `profiles/omnevum/LESSONS.md` | row kept; core home column added |
| Omnevum AGENTS.md | Lesson row 3 | `profiles/omnevum/LESSONS.md` | row kept; core home column added |
| Omnevum AGENTS.md | Lesson row 4 | `profiles/omnevum/LESSONS.md` | row kept; core home column added |
| Omnevum AGENTS.md | Lesson row 5 | `profiles/omnevum/LESSONS.md` | row kept; core home column added |
| Omnevum AGENTS.md | Lesson row 6 | `profiles/omnevum/LESSONS.md` | row kept; core home column added |
| Omnevum AGENTS.md | Lesson row 7 | `profiles/omnevum/LESSONS.md` | row kept; core home column added |
| Omnevum AGENTS.md | Lesson row 8 | `profiles/omnevum/LESSONS.md` | row kept; core home column added |
| Omnevum AGENTS.md | Lesson row 9 | `profiles/omnevum/LESSONS.md` | row kept; core home column added |
| Omnevum AGENTS.md | Lesson row 10 | `profiles/omnevum/LESSONS.md` | row kept; core home column added |
| Omnevum AGENTS.md | Lesson row 11 | `profiles/omnevum/LESSONS.md` | row kept; core home column added |
| Omnevum AGENTS.md | Lesson row 12 | `profiles/omnevum/LESSONS.md` | row kept; core home column added |
| Omnevum AGENTS.md | Lesson row 13 | `profiles/omnevum/LESSONS.md` | row kept; core home column added |
| Omnevum AGENTS.md | Lesson row 14 | `profiles/omnevum/LESSONS.md` | row kept; core home column added |
| Omnevum PRIVACY.md | Privacy and sanitization | `profiles/omnevum/PRIVACY.md` | kept |
| Omnevum PRIVACY.md | Rules | `profiles/omnevum/PRIVACY.md` | kept |
| Omnevum PRIVACY.md | Allowed in public material | `profiles/omnevum/PRIVACY.md` | kept |
| Omnevum PRIVACY.md | Gate tools | `profiles/omnevum/PRIVACY.md` | kept |
| Omnevum PRIVACY.md | When you add or change material | `profiles/omnevum/PRIVACY.md` | kept |
| Omnevum PRIVACY.md | V-01 | `profiles/omnevum/PRIVACY.md` | refined in profile; core home: core/AUTHORITY.md "Public release" |
| Omnevum PRIVACY.md | V-02 | `profiles/omnevum/PRIVACY.md` | refined in profile; core home: core/AUTHORITY.md "Public release" |
| Omnevum PRIVACY.md | V-03 | `profiles/omnevum/PRIVACY.md` | refined in profile; core home: none |
| Omnevum PRIVACY.md | V-04 | `profiles/omnevum/PRIVACY.md` | refined in profile; core home: core/AUTHORITY.md "Public release" |
| Omnevum PRIVACY.md | V-05 | `profiles/omnevum/PRIVACY.md` | refined in profile; core home: core/AUTHORITY.md "Secrets and private data" |
| Omnevum PRIVACY.md | V-06 | `profiles/omnevum/PRIVACY.md` | refined in profile; core home: core/AUTHORITY.md "Public release"; CF-27 |
| Omnevum PRIVACY.md | V-07 | `profiles/omnevum/PRIVACY.md` | refined in profile; core home: CF-27 |
| Omnevum PRIVACY.md | V-08 | `profiles/omnevum/PRIVACY.md` | refined in profile; core home: CF-02 |
| Omnevum ANTI-SLOP-DESIGN.md | Anti-slop design checklist | `profiles/omnevum/ANTI-SLOP-DESIGN.md` | kept |
| Omnevum ANTI-SLOP-DESIGN.md | Visual target (owner, versioned, replaceable) | `profiles/omnevum/ANTI-SLOP-DESIGN.md` | kept |
| Omnevum ANTI-SLOP-DESIGN.md | Sources (read for full rationale) | `profiles/omnevum/ANTI-SLOP-DESIGN.md` | kept |
| Omnevum ANTI-SLOP-DESIGN.md | Audit order (from unslop-anything) | `profiles/omnevum/ANTI-SLOP-DESIGN.md` | kept |
| Omnevum ANTI-SLOP-DESIGN.md | Mechanical checks | `profiles/omnevum/ANTI-SLOP-DESIGN.md` | kept |
| Omnevum ANTI-SLOP-DESIGN.md | Colour and surface | `profiles/omnevum/ANTI-SLOP-DESIGN.md` | kept |
| Omnevum ANTI-SLOP-DESIGN.md | The new default (post-purple) | `profiles/omnevum/ANTI-SLOP-DESIGN.md` | kept |
| Omnevum ANTI-SLOP-DESIGN.md | Type and labels | `profiles/omnevum/ANTI-SLOP-DESIGN.md` | kept |
| Omnevum ANTI-SLOP-DESIGN.md | Layout and components | `profiles/omnevum/ANTI-SLOP-DESIGN.md` | kept |
| Omnevum ANTI-SLOP-DESIGN.md | Icons and imagery | `profiles/omnevum/ANTI-SLOP-DESIGN.md` | kept |
| Omnevum ANTI-SLOP-DESIGN.md | Copy (chrome and empty states) | `profiles/omnevum/ANTI-SLOP-DESIGN.md` | kept |
| Omnevum ANTI-SLOP-DESIGN.md | Motion | `profiles/omnevum/ANTI-SLOP-DESIGN.md` | kept |
| Omnevum ANTI-SLOP-DESIGN.md | Web floor (shared with accessibility gates) | `profiles/omnevum/ANTI-SLOP-DESIGN.md` | kept |
| Omnevum ANTI-SLOP-DESIGN.md | Omnevum-specific | `profiles/omnevum/ANTI-SLOP-DESIGN.md` | kept |
| Omnevum ANTI-SLOP-DESIGN.md | Manual review (not fully automated) | `profiles/omnevum/ANTI-SLOP-DESIGN.md` | kept |
| Omnevum ANTI-SLOP-DESIGN.md | Audit log template (for PRs) | `profiles/omnevum/ANTI-SLOP-DESIGN.md` | kept |
| Omnevum HOWTO.md | How to | `profiles/omnevum/HOWTO.md` | kept |
| Omnevum HOWTO.md | Where things live | `profiles/omnevum/HOWTO.md` | kept |
| Omnevum HOWTO.md | Delivery forms | `profiles/omnevum/HOWTO.md` | kept |
| Omnevum HOWTO.md | Free and open source map | `profiles/omnevum/HOWTO.md` | kept |
| Omnevum HOWTO.md | Recipes | `profiles/omnevum/HOWTO.md` | kept |
| Omnevum HOWTO.md | Review tooling | `profiles/omnevum/HOWTO.md` | kept |
| Omnevum HOWTO.md | Design system reference | `profiles/omnevum/HOWTO.md` | kept |
| Omnevum HOWTO.md | Personalization (visitor choices and owner rebrands) | `profiles/omnevum/HOWTO.md` | kept |
| Omnevum HOWTO.md | Applied practices | `profiles/omnevum/HOWTO.md` | kept |
| Omnevum omnevum-update-cycle.md | Omnevum update cycle | `profiles/omnevum/runbooks/omnevum-update-cycle.md` | kept |
| Omnevum omnevum-update-cycle.md | 1. Baseline | `profiles/omnevum/runbooks/omnevum-update-cycle.md` | kept |
| Omnevum omnevum-update-cycle.md | 2. Refresh RepoRadar (inside and outside the catalogue) | `profiles/omnevum/runbooks/omnevum-update-cycle.md` | kept |
| Omnevum omnevum-update-cycle.md | (a) Re-mine existing RepoRadar entries | `profiles/omnevum/runbooks/omnevum-update-cycle.md` | kept |
| Omnevum omnevum-update-cycle.md | (b) Search fresh, outside RepoRadar | `profiles/omnevum/runbooks/omnevum-update-cycle.md` | kept |
| Omnevum omnevum-update-cycle.md | Vetting, adopt and reject | `profiles/omnevum/runbooks/omnevum-update-cycle.md` | kept |
| Omnevum omnevum-update-cycle.md | 3. Gap analysis | `profiles/omnevum/runbooks/omnevum-update-cycle.md` | kept |
| Omnevum omnevum-update-cycle.md | 4. Rank and converge | `profiles/omnevum/runbooks/omnevum-update-cycle.md` | kept |
| Omnevum omnevum-update-cycle.md | 5. Spec each update | `profiles/omnevum/runbooks/omnevum-update-cycle.md` | kept |
| Omnevum omnevum-update-cycle.md | 6. Ship in small PRs | `profiles/omnevum/runbooks/omnevum-update-cycle.md` | kept |
| Omnevum omnevum-update-cycle.md | 7. Live smoke and failure | `profiles/omnevum/runbooks/omnevum-update-cycle.md` | kept |
| Omnevum omnevum-update-cycle.md | 8. Record | `profiles/omnevum/runbooks/omnevum-update-cycle.md` | kept |
| Omnevum omnevum-update-cycle.md | Update cycle checklist (copy per run) | `profiles/omnevum/runbooks/omnevum-update-cycle.md` | kept |
| Omnevum omnevum-update-cycle.md | Omnevum update: <scope> — <date> | `profiles/omnevum/runbooks/omnevum-update-cycle.md` | kept |
| Pending rules (not yet merged in Omnevum) | nightshift: PR receipt | `core/CHANGE-FLOW.md` | CF-13 |
| Pending rules (not yet merged in Omnevum) | nightshift: definition of done and proof | `core/CHANGE-FLOW.md` | CF-14 |
| Pending rules (not yet merged in Omnevum) | nightshift: reversible default noted on receipt | `core/CHANGE-FLOW.md` | CF-15 |
| Pending rules (not yet merged in Omnevum) | nightshift: no done without proof | `core/CHANGE-FLOW.md` | CF-14 |
| Pending rules (not yet merged in Omnevum) | clock-out gate pattern | `core/CHANGE-FLOW.md` | CF-16 |
| Pending rules (not yet merged in Omnevum) | parking-lot pattern | `core/CHANGE-FLOW.md` | CF-17 |
| Pending rules (not yet merged in Omnevum) | conflict-marker check | `core/CHANGE-FLOW.md` | CF-18 |
| Pending rules (not yet merged in Omnevum) | WIP cap (lesson-17 text) | `core/CHANGE-FLOW.md` | CF-09 |
| Pending rules (not yet merged in Omnevum) | hold, parking, hotfix definitions | `core/CHANGE-FLOW.md` | CF-10, CF-11, CF-09 |
| Omnevum FRAMEWORK 6.2 | agent-lesson-15 | `profiles/omnevum/RULES.md` | `[hidden]` wins (P-20); aligns with rules sweep lesson 15 |
| Omnevum FRAMEWORK 6.2 | agent-lesson-16 | `profiles/omnevum/RULES.md` | latest stable pins (P-15) |
| Omnevum FRAMEWORK 6.2 | agent-lesson-17 | `profiles/omnevum/RULES.md` | open PR WIP cap (F-01) |
| Omnevum FRAMEWORK 6.2 | agent-lesson-18 | `profiles/omnevum/RULES.md` | clean merges (CF-18); policy-gates PR #52 |
| Omnevum FRAMEWORK 6.2 | agent-lesson-19 | `profiles/omnevum/RULES.md` | PR Receipt (CF-13); nightshift-adapted |
| Omnevum FRAMEWORK 6.2 | agent-lesson-20 | `profiles/omnevum/RULES.md` | definition of done and evidence (CF-14) |
| Omnevum FRAMEWORK 6.2 | agent-lesson-21 | `profiles/omnevum/RULES.md` | clock-out (CF-16) |
| Omnevum LESSONS.md | Lesson rows 15-21 | `profiles/omnevum/LESSONS.md` | table matches `RULES.md` §6.2 anchors |
