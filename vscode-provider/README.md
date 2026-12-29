# uDOS Copilot Models

This VS Code extension contributes OpenRouter, direct DeepSeek, direct Gemini,
OpenAI, Claude, and Grok chat-model providers to the Copilot model picker. The
providers support Copilot Agent tool calls. It uses MarkSmith's product-owned
Python runtime and SnackMachine Secret Store; provider keys are never written to
workspace settings or passed in process arguments.

OpenRouter free routes are loaded from the live catalog and labeled as free.
Gemini Flash/Pro choices through OpenRouter are also listed when available.
Direct DeepSeek, Gemini, OpenAI, Claude, and Grok models are read from their
provider catalogs. OpenAI and Grok catalogs are limited to chat-capable model
families, and Claude uses Anthropic's native Messages API.
Direct Gemini requires `GEMINI_API_KEY` or `GOOGLE_API_KEY` in SnackMachine;
Gemini through OpenRouter only needs the OpenRouter key.
OpenAI, Claude, and Grok require `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, and
`XAI_API_KEY`, respectively, in SnackMachine.

## Package

From `~/Code/MarkSmith/vscode-provider`:

```bash
npm run package
```

Install the generated VSIX from VS Code's Extensions view. The extension
expects `~/Code/MarkSmith/backend/.venv` and `~/Code/Snackbar`; set `UDOS_ROOT`
if the ecosystem checkout lives elsewhere.
