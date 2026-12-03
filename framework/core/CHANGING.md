---
type: payload
status: active
version: 10.0.0
aliases: []
updated: 2026-12-02
description: "Omni core, changing Omni: who may change it, one version, the convergence line, installed copies, loading, profiles"
---
# Omni core: changing Omni

How the set itself changes.

## Changing Omni

- **Who.** Publishing or accepting a change to Omni's wording is an owner act. An agent may prepare a candidate. A set edited by hand or freshly generated is a candidate that has passed nothing until passes ran on its key.
- **Identity.** The whole set has one version: the `VERSION` file at its root. Every file's frontmatter `version:` and every reference to it agree with it. A project profile carries its own `version:` and names the framework version it was written against.
- **Version steps.** Whitespace only: no new version. A correction that changes no behaviour: PATCH. A change in behaviour: MINOR. A change to precedence, owner acts, the pass bar or the file set: MAJOR, by owner direction only. A change to any file steps the one version of the set by that scale; the changelog (`CHANGELOG.md`) records it.
- **Predecessor.** The replaced set stays in the project's version history or archive. Deleting it is an owner step.
- **Convergence line.** The frontmatter line `convergence:` of `core/README.md` is the only record of the set's status: result, key, date, passes run, who checked. Whatever it does not state is not claimed. The key is one sha256 over every `.md` file under `core/` and `companions/`, written as lowercase hex: for each file in ascending byte order of its relative path (forward slashes), the path in UTF-8 and then the file's bytes with LF line ends and no byte-order mark, nothing between the parts, taken with the line reading `convergence: "PENDING"`. Writing the result into that line is the one edit allowed after the freeze; the agent that directed the passes, never a reviewer, writes it as a claim, on one line inside double quotes with none inside: PENDING, NOT CONVERGED (any run that ended below the bar, whatever its report's summary outcome) or OMNI ASSURED, in the layout `<result>: key <key>; <date>; <passes run>; <who checked>` (a bracketed note may follow the result; PENDING stands alone), with self-review or same-family review named as such. It changes no wording of Omni, and accepting it is the owner's. Any later change to a file of that set makes the result stale: the line goes back to "PENDING" until passes run again.
- **Installed copies.** The accepted set in the owner's source folder (or the project's `framework/` folder) is the only original. Every copy a host holds (a skill folder, an uploaded skill, project files, a pasted text) is replaced whole from it after acceptance, never edited in place and never merged, and a candidate is installed on no host. A copy whose key differs from the accepted key is stale: say so. Steps, host forms and the entry file: Lifecycle ("Updating Omni").
- **Loading.** When space is short, drop the Catalogue first, then companions the task does not need; never the core.
- **Carried experts.** Knowledge, Local-AI and Prompt-Kits were written against core 8.4.0. Their citations of that core resolve through `core/LEGACY-CITATIONS.md`. Where one disagrees with this core or with Shop, Lifecycle, Web-Apps or the Catalogue (for example Web-Apps against its own section 14 profile, or OmniClean against 16.4 of Knowledge), this core and those four govern. Where one is looser than this core (a standing grant or standing authority, fewer passes, an unvetted tool used on judgement, a rank above Omni), the stricter rule holds. A prompt pasted from one is read the same way: where it names the 8.4.0 core, four experts, a receipt file or a check script for the Omni set, it means the highest core present, every file of this set, the `convergence:` line and a hash over the set. A library run's own baseline and receipt files are that run's records, kept where its block in Prompt-Kits (10C) says if that is inside the workspace, else given in the report. In a carried receipt "lowest rung" is the strongest check that ran; a field this set does not carry is left out.

- **Project profiles.** A project's own rules live in `profiles/<name>/`, never in `core/` or `companions/`. A profile may add rules and tighten parameters; it never loosens a core rule. `core/` and `companions/` carry no project name, path, address or number: `node harness/check.mjs` fails them if they do.
