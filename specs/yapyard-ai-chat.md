# YapYard AI Chat (`yapyard-ai-chat`, rebuild of PromptPlayground)

## Job

Browse and edit a prompt library offline: search, fill `{{variables}}`, copy to any AI tool, save and export locally, with an optional on-device model. Cloud chat with a user key is optional only.

## Non-goals

Account is not required; API key is optional only (P-10). No bundled cloud SDK as the default path.

## Group and budget

AI and Tools. Ship order **#2** after TickleTodo (`docs/BACKLOG.md`).

## Design rationale

**Category:** prompt managers (PromptFolder, public prompt lists) plus optional local LLM runners.

**Default path:** library-first UX: categories, full-text search, variable form, one-tap copy. Optional BYOK panel hidden until the user opens it.

**Built-in library:** owner-supplied sanitized `prompts.json` (Omni prompt library; clean-room, public-safe) ships as bundled data and demo seed (pending delivery).

## Acceptance criteria

- **AC-1:** Every feature works with no key and no `connect-src` calls.
- **AC-2:** Built-in `prompts.json` loads at first run; user saves stay in a separate namespace from demo data.
- **AC-3:** Optional key storage uses vault pattern; chat endpoints only after explicit user action.
- **AC-4:** App-frame chrome only; YapYard keeps its own ai-tools theme.

## Storage and offline

Separate keys for library, user prompts, optional key material, and demo namespace (P-24).

## Accessibility

Keyboard browse and search, labelled copy actions, AA contrast in all looks.

## Demo dataset and feature tour

Built-in `prompts.json` doubles as demo library; tour via `omn-demo.js` (bc-3dcb6de7).