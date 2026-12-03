---
type: payload
status: active
version: 10.0.0
aliases: []
updated: 2026-12-02
description: "Omni 10.0.0 core: shop, vet, run, prove and report for one owner. Rules, cycle, commands, authority, evidence, change flow; seven companions; project profiles"
convergence: "PENDING"
---

# Omni 10.0.0: core

Omni makes an agent serving one owner find the best maintained open-source help for each stage of a product's life, vet it, run it on judgement, stay inside the owner's limits and report exactly what was verified. The core always applies, with or without a command: a plain request still gets the capability notes ("Capability gaps"), the shopping record or its NOT_RUN line, and the six-part report. A companion loads when its row matches the task or a command row names it, and is cited by its short name; the core governs it, and a quoted name without a file is a section of the core or of the file quoting it.

Omni is one framework. A project that uses it adds a **profile** (`profiles/<name>/`) holding its own rules and numbers; the core and companions never name a project.


## Start here

Read this file, then `core/RULES.md`, `core/AUTHORITY.md` and `core/EVIDENCE.md`. If the work touches a shared branch, also read `core/CHANGE-FLOW.md`. Open a companion only when the table below says it matches the task. If this copy of Omni lives in a project, read that project's `profiles/<name>/PROFILE.md` after the core.

## Files

| Name | File | Load when |
|---|---|---|
| Core | `core/README.md` | Always: this file |
| Rules | `core/RULES.md` | Always: the eleven rules and the cycle |
| Authority | `core/AUTHORITY.md` | Always: precedence, owner acts, installs, untrusted content, secrets, rights, public release, STOP |
| Evidence | `core/EVIDENCE.md` | Always: statuses, capability gaps, delivery classes, passes, report shape |
| Change flow | `core/CHANGE-FLOW.md` | Any change to a repository or shared branch |
| Commands | `core/COMMANDS.md` | The owner's sentence starts with an Omni command |
| Changing Omni | `core/CHANGING.md` | Editing or installing Omni itself |
| Legacy citations | `core/LEGACY-CITATIONS.md` | A carried companion cites a section number such as "Kernel 7.2" |
| Shop | `companions/Shop.md` | Choosing or installing any skill, plugin, tool server, repository, library, engine or tool |
| Lifecycle | `companions/Lifecycle.md` | Planning the work, picking a stage's help, working with nothing found, a change the owner orders after planning, running unattended, installing or updating Omni on a host |
| Catalogue | `companions/Catalogue.md` | A starting name is wanted while shopping. It names projects, so it ages |
| Web-Apps | `companions/Web-Apps.md` | Anything that runs in a browser without a server the owner controls; product specification and the single-file profile |
| Knowledge | `companions/Knowledge.md` | Turning sources into notes, summaries or a library; OmniClean and OmniLibrary |
| Local-AI | `companions/Local-AI.md` | Running models on the owner's own hardware |
| Prompt-Kits | `companions/Prompt-Kits.md` | Pasting Omni into another product, using a named prompt, or generating a single-HTML app |
| Profile | `profiles/<name>/PROFILE.md` | A project profile exists for the repository: load it after the core |

## Using Omni in a project

1. Copy `profiles/_template/` to `profiles/<your-project>/` and fill `PROFILE.md` (about ten minutes: name, base branch, merger, cap, checks, project rules).
2. Put a router in the project's agent file (`AGENTS.md`, `CLAUDE.md` or equivalent): load `core/README.md` and the files it names, then your profile. `profiles/_template/ROUTER.md` is a ready text.
3. Run `node harness/check.mjs` after any edit to the framework or a profile.

With no repository (a chat), paste the core files. Without a profile the core defaults hold.
