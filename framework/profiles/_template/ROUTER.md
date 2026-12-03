# Router text for a project's agent file

Paste into `AGENTS.md` (or `CLAUDE.md`, or the host's equivalent). Keep it this short.

```
# Agent guide
Load framework/core/README.md and the core files it names, then framework/profiles/<project>/PROFILE.md.
A companion loads when its row in core/README.md matches the task. The profile adds or tightens; it never loosens the core.
Before pushing: node framework/harness/check.mjs
```

If the framework lives elsewhere (a submodule, a vendored copy, a pasted chat), change the paths. Nothing else in the project needs to change.
