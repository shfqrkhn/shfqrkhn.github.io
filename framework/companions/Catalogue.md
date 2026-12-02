---
type: payload
status: active
version: 10.0.0
aliases: []
updated: 2026-12-02
description: "Omni Catalogue: named leads by lifecycle stage and for games. Leads, never approvals; it names projects, so it ages"
---

# Omni: Catalogue

Starting names for shopping a stage (Shop, "Where to look"; Lifecycle, "Stage map").

## Rules for leads

- A lead is a name to look up, nothing more. It is not an endorsement, an approval or a statement that the project is still alive, safe or open source.
- The leads were read at their homes in November 2026. Licences, upkeep and ownership change: every lead still passes every gate of Shop ("Gates") at the time of use.
- A lead that is gone, stale, relicensed or worse than a new find is dropped without ceremony; the new find is used.
- Look first at what the host already has and at the owner's own sources; this file comes after them. Where a local discovery catalogue in HTML (highest version) can be reached, it is an owner source and ranks above this file; it is indexed, not certified as operational.
- Names are given as owner and repository, or as a plain product name. Look each up at its home; resolve it to the canonical upstream.

## Leads by stage

- **Frame and ideas.** The brainstorming skill in `obra/superpowers`; the analyst flow in `bmad-code-org/BMAD-METHOD` (heavier).
- **Specify and plan.** `github/spec-kit` (vendor-run, widely used); `Fission-AI/OpenSpec` (lighter, change-proposal style); `bmad-code-org/BMAD-METHOD` (full agile flow); the plan-writing skills in `obra/superpowers`.
- **Build and debug.** The test-driven development, systematic debugging and verification-before-completion skills in `obra/superpowers`. For library documentation at run time: `upstash/context7` (its server calls a hosted service; check terms and limits).
- **Loops and orchestration.** The host's own subagents and work trees first. Then a simple outer loop such as `frankbria/ralph-claude-code`, or the agent vendor's own software development kit to build one. Large multi-agent harnesses make large claims: trial before trusting.
- **Review and security.** The review skills in `obra/superpowers`; the security skills in `trailofbits/skills` (share-alike licence: check before redistributing). Scanners: `semgrep/semgrep`, `gitleaks/gitleaks`, `google/osv-scanner`, `aquasecurity/trivy`.
- **Interface, accessibility, performance.** A browser driver: `microsoft/playwright-mcp` or `ChromeDevTools/chrome-devtools-mcp` (the second also carries accessibility and performance skills). Checkers: `dequelabs/axe-core`, `GoogleChrome/lighthouse`. A visual design skill from the agent vendor's own skill repository, where one exists.
- **Static web and installable web apps.** `lycheeverse/lychee` for links; the html-validate project for markup; `vite-pwa/vite-plugin-pwa` or `GoogleChrome/workbox` for offline support; the installability and offline audits in the performance tools above. Craft and acceptance floor: Web-Apps.
- **Release.** The code host's own command-line tool; `googleapis/release-please`; `changesets/changesets`. Free hosting tiers are services with terms, not open-source tools: signing up and each deploy are owner acts.
- **Operate.** `renovatebot/renovate` (self-hostable; copyleft licence), `ossf/scorecard`, `anchore/syft` for a bill of materials.

## Where to find more

Indexes for the sweep (Shop, "Where to look"). They find names only; a listing grants nothing.

- **Agent skills and tool servers.** The agent vendor's official plugin marketplace and skill repository (`anthropics/skills`); the open specification at agentskills.io; the official registry of tool servers at registry.modelcontextprotocol.io; the skills.sh directory; community lists such as `VoltAgent/awesome-agent-skills`.
- **Code forges.** GitHub search, topics and each project's fork network; GitLab's project explorer; OSSInsight for activity figures.
- **Packages.** Libraries.io and deps.dev across registries; Repology across operating-system repositories; then the language's own registry.
- **Whole products to use or fork.** OpenAlternative; `awesome-selfhosted/awesome-selfhosted`; `sindresorhus/awesome` for the list of lists; F-Droid and Flathub for apps.
- **Foundation projects.** The CNCF Landscape; the Apache and Eclipse project directories.
- **Models and data.** The Hugging Face hub: each model and dataset carries its own licence, many not open.
- **Assets.** Poly Haven, ambientCG, Kenney and Quaternius for models and textures; OpenGameArt; Freesound for sound; Openverse across open media; Google Fonts; Tabler Icons. The licence is per asset: check it on each asset page, since some forbid commercial use or require credit, and a repository's licence is not its assets' licence.
- **Asset-making applications.** Blender (3D); Krita and Inkscape (2D); `Orama-Interactive/Pixelorama` (pixel art); `mapeditor/tiled` (maps); `RodZill4/material-maker` (textures); Audacity and LMMS (sound and music); `chr15m/jsfxr` (sound effects); `comfyanonymous/ComfyUI` (generated media: the code is open, each model's weights carry their own licence, often not open). Prefer one the agent can drive without a screen.

## Games

How to shop a game: Lifecycle ("Games"). Names:

- **Bridges between agent and engine.** `CoplayDev/unity-mcp`; `hi-godot/godot-ai`; `Coding-Solo/godot-mcp`. Prefer the engine vendor's own agent plugin where one exists.
- **Modelling.** `ahujasid/blender-mcp`, or the modelling tool's own server.
- **Studio templates.** `Donchitos/Claude-Code-Game-Studios`: a large agent roster that takes over the agent's instruction file (Lifecycle, "Games").

## Leads that are not what they seem

Patterns to watch for: a popular task manager under an open licence with a no-selling clause added; a well-starred project whose notes say it is shutting down; a vendor action that needs a paid interface key; a repository whose parts carry different licences.

## Upkeep

- Prepare a change to this file whenever a lead is dropped or a better find is trialled: one line, with the date. Accepting it is an owner act ("Changing Omni"); it needs no change to the core's rules or to another file's wording, but it changes the set's key, so the core's `convergence:` line goes back to "PENDING".
- Add a lead only after it was read at its home, with the month it was read. Listing here grants nothing.
- Keep the list short: a long list is a directory, and directories only find names.
