# YapYard live provider verification (owner checklist)

YapYard (PromptPlayground) ships **preset definitions** in `sources/apps/APPS-TOOL-YapYard-v0.8.0.html` (`script#provider-content`). Built pages inline the same JSON. **No API keys** live in the repo.

## Preset list as shipped

| Field | Value (check in source) |
| --- | --- |
| `dataVersion` | 8 |
| `date` | 2026-07-04 (documentation URLs verified that day) |

Models and base URLs reflect that snapshot. Newer vendor models may exist; owners should confirm on each provider’s docs before relying on defaults.

## Before a live session

1. Serve or open the built YapYard page over **HTTPS** or **localhost** (keys and some browser APIs expect a secure context).
2. Add **your** API key per provider in Settings (nothing is prefilled).
3. Pick a preset, set model if needed, send a short **ping** message.
4. For compare mode, select **two** providers explicitly and retry separately on failure.
5. On **HTTP 429**, read the wait hint; switch to another keyed provider if offered.

## Providers to spot-check (no secrets in repo)

Use this list as a manual matrix; tick when each works with your key:

- OpenAI (`api.openai.com/v1`)
- Azure OpenAI v1 (replace `YOUR-RESOURCE` in base URL)
- OpenRouter / OpenRouter Free Router
- Groq, Gemini, Anthropic, Mistral, Cohere, DeepSeek, xAI, Perplexity, OpenAI-compatible local (LM Studio, Ollama OpenAI shim, etc.)

Exact preset IDs and `models` arrays are in `PROVIDER_PRESETS` inside the source HTML.

## When presets drift

1. Edit the **EDIT-HERE-PROVIDERS** block in the source app HTML only after checking vendor docs.
2. Bump `dataVersion` and `date` in `provider-content` JSON.
3. Rebuild (`builder/build.py`) so CSP script pins match.
4. Run `converge/tests/PromptPlayground/` tests.

## Out of scope here

- Storing or committing API keys
- Automated live calls in CI (network and secrets)