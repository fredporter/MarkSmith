# uDOS Copilot Models

This VS Code extension contributes OpenRouter, direct DeepSeek, and direct
Gemini chat-model providers to Copilot Chat. It uses MarkSmith's product-owned
Python runtime and Snackbar Secret Store; provider keys are never written to
workspace settings or passed in process arguments.

OpenRouter free routes are loaded from the live catalog and labeled as free.
Gemini Flash/Pro choices through OpenRouter are also listed when available.
Direct DeepSeek and Gemini models are read from their own provider catalogs.
Direct Gemini requires `GEMINI_API_KEY` or `GOOGLE_API_KEY` in Snackbar;
Gemini through OpenRouter only needs the OpenRouter key.

## Package

From `~/Code/MarkSmith/vscode-provider`:

```bash
npm run package
```

Install the generated VSIX from VS Code's Extensions view. The extension
expects `~/Code/MarkSmith/backend/.venv` and `~/Code/Snackbar`; set `UDOS_ROOT`
if the ecosystem checkout lives elsewhere.
