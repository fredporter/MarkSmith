# Ollama Model Library

The local model library for this host: which models are curated, whether this
Mac can run them, whether they are installed and in the active slot, how
their bytes are managed by Depot, and how every installed model is
smoke-tested and benchmarked. Owners: uCore Engineering (library, Depot
packs, benchmarks) and uEngineering (routing recipes that consume the
inventory). This document is the reference; the live numbers are in the
model library UI (`/snackbar?tab=assistant&models=1`), the Applications
catalogue (`/snackbar?tab=apps`), and `GET /api/assistant/library`.

## Host baseline

| Fact | Value |
| --- | --- |
| Machine | MacBook Air, Apple M2, 8 cores, arm64 |
| Memory | 24 GB unified (`hw.memsize` 25,769,803,776) |
| Disk | 460 GB APFS, ~120 GB free at time of writing |
| Ollama | 0.40.19 (`/opt/homebrew/bin/ollama`), loopback `http://localhost:11434` |
| Depot | `~/Code/Depot` (`SONIC_DEPOT_ROOT`), manifest `depot_manifest.json` |

Capability rule (measured live, never guessed): a model is **capable** on
this host when its size plus the 512 MB context allowance fits host memory
*and* downloading it keeps free disk at or above the policy floor
(`min_free_disk_gb` in `config/model-policy.json`, currently 20 GB). Unknown
measurements report `capable: null`. Ollama pages when a model exceeds RAM,
so "exceeds host" is a label, never a refusal.

## Curated set

The Wizard-curated local set lives in `config/model-policy.json`
(`ollama.curated`) and as reviewed catalogue packs in
`config/app-catalogue.json` (`type: model`, `release.source: ollama`).
Sizes below are registry manifest totals (config + layers), verified
2026-12-14; digests are the compact-manifest SHA-256 that `/api/tags`
reports.

| Model | Role | Size | Licence | Pack status |
| --- | --- | --- | --- | --- |
| `gemma4:12b` | General knowledge (default chat/drafting) | 8.02 GB | Apache-2.0 | Reviewed pack |
| `qwen3.5:9b` | Balanced general + tool calling (Cline Act) | 6.55 GB | Apache-2.0 | Reviewed pack |
| `deepseek-r1:8b` | Reasoning: math and logic | 5.23 GB | MIT | Reviewed pack |
| `qwen3:14b` | Larger local general/reasoning slot | 9.28 GB | Apache-2.0 | Reviewed pack |
| `qwen2.5-coder:7b` | Coding + tools (Cline Act, uCode) | 4.68 GB | Apache-2.0 | Reviewed pack |
| `qwen2.5-coder:3b` | Small fast coding | 1.93 GB | Qwen Research Licence | Discovered-unqualified |
| `muse-glimmer:latest` | Muse Glimmer 30B local GGUF (27.9B Q4_K_M) | 18.16 GB | Apache-2.0 | Reviewed pack |
| `muse-glimmer:30b-mlx` | Muse Glimmer 30B MLX, Apple Silicon (tools/vision/thinking) | 19.05 GB | Apache-2.0 | Reviewed pack |

Notes:

- `qwen2.5-coder:7b` is installed locally as
  `qwen2.5-coder:7b-instruct-q4_K_M` — identical weights and digest
  (`dae161e2…`), different tag. The library reports the alias honestly.
- `qwen2.5-coder:3b` carries the Qwen Research Licence, outside uCore's
  reviewed-licence allow-list. It stays visible and capable but is never
  offered as a reviewed pack.
- Muse Glimmer carries no licence layer in its registry manifests, but the
  official Ollama library listing states Apache 2.0 for both tags
  (verified 2026-12-15), so both packs are reviewed. A third-party
  Q3_K_XL quant (`fauxpaslife/muse-glimmer-30b-ud-q3-k-xl`, 13.36 GB) also
  exists locally-runnable; it is not curated (unreviewed publisher, no
  licence layer).
- Muse Glimmer 30B also exists as a cloud model (OpenRouter
  `meta/muse-glimmer-30b`); the local builds above are the Ollama lane.
- Disk is the binding constraint for Glimmer: one build costs ~37 GB
  (Depot pack + Ollama store). The MLX build is the installed one on this
  host; the GGUF build stays a reviewed pack until space allows.

## Depot pack contract

**Nothing large lands outside Depot.** Every model download follows the
same path:

1. Fetch the registry manifest and blobs into a staging directory under
   the Depot root (`app/services/depot_models.py`).
2. Re-hash every blob against its registry digest; any mismatch refuses.
3. Tar the verified blobs + manifest + `pack.json` metadata
   (`udos.ollama-pack/1`) as `ollama-<repo>-<tag>.tar.gz` in Depot.
4. Register the pack in `depot_manifest.json` (id, SHA-256, bytes,
   upstream URL) and write a receipt under `Depot/receipts/`.
5. Install into the Ollama store by hardlinking the verified blobs
   (same APFS volume: one inode, two visible paths) and writing the
   compact-JSON manifest Ollama reads. The pack stays in Depot as the
   offline-restorable copy.

Consequences:

- `ollama rm` removes the store link, never the Depot pack. Reinstalling
  from Depot needs no network.
- Models pulled before this lane existed are adopted with
  `pack_from_installed` (hardlinked blobs, no second copy, no re-download).
- The durable download queue (`model_download_jobs`) is Depot-first:
  a pack already in Depot installs from there; an unreviewed by-tag pull
  goes through Ollama and is then adopted into Depot automatically.
- Depot retention (`sonic depot gc`) owns pack removal, with receipts,
  like every other artifact. This lane never deletes a pack.
- The Ollama binary itself is a Depot artifact too
  (`ollama-0.40.19-darwin-arm64`, Homebrew bottle); model weights stay in
  the owner-managed Ollama store, linked from their packs.

## Capability, installation, active slot

The single read model is `local_assistant.inventory()`, served by
`/api/assistant/library`, `/api/ollama/status` and `/api/server/models`.
Per installed model it reports:

- `capable` / `fits_memory` / `fits_disk` — measured against this host.
- `active_slot` — resident in Ollama right now (`/api/ps`). There is one
  active slot in practice: loading a second model evicts the first.
- `depot_managed` — a verified Depot pack exists and is registered.
- `supports_tools` — from `/api/show` capabilities (Cline Act needs this).

The `capability` summary answers "how many local models can this system
run?": `capable_installed_count` (of everything installed),
`capable_curated_count` (of the curated set), `active_slot`, and
`depot_managed_count`. On this 24 GB host every curated model fits
individually; the binding constraint is disk (20 GB floor) and the single
resident slot, not RAM.

uEngineering consumes the same truth through uCore's central inventory
(`GET /api/models/inventory?provider=ollama`, refreshed daily): rows carry
`size_bytes`, `digest`, `context` and `tools`. Routing recipes
(`local-first`, `private-review`) prefer qualified loopback routes;
qualification evidence comes from the benchmark sweep below.

## Smoke test + benchmark sweep

Every installed model is smoke-tested and benchmarked at the same depth as
the uEngineering daily ranking (`model_rankings.py`): two probes per model
through the local Ollama API —

1. **Plain answer**: a factual question with a known short answer
   (the 7-blue-cups canary). Checks: correct fact, no rambling, no
   repetition loop, no jargon stuffing.
2. **Tool call**: forced `record_colour` function call. Checks: correct
   tool and arguments, no extra text.

Plus latency (median ms) and a quality score (50 points per passed probe).
Results land in `$UDOS_HOME/runtime/ollama/benchmarks.json` and surface in
the library UI as benchmark ratings; the roundtable ranking
(`ranking.json`) remains the writing-quality evidence. Embedding models
(`nomic-embed-text`) are probed through `/api/embed` instead of chat.

**Dead models die.** A model that fails both probes (empty output,
passthrough echo, or no tool call where the tag claims tools) is removed
with a receipt (`scripts/ollama_models.py remove`), unless policy pins it
(`keep`, `prefer`, `writing_model`, specialist preference, or currently
resident). Pinned-but-dead models are reported, never silently deleted.
Depot packs are never deleted by the sweep.

**Thinking models need `think: false` — where they honour it.** Reasoning
models (`qwen3.5:9b`, `qwen3:14b`) otherwise spend the whole `num_predict`
budget in `thinking` and return empty content. The writing path
(`writing_assist._ollama_generate`, via `/api/chat`) sends `think: false`;
non-reasoning models ignore it harmlessly. Verified 2026-12-15: qwen3.5
plain-answer went from empty-at-512-tokens to a correct answer in 16 tokens.
`deepseek-r1:8b` is the exception: it ignores `think: false` and inlines
`<think>...</think>` in `content`, so the uEngineering benchmark and local
chat probes omit the flag and give thinking models a larger budget
(512/1,024 tokens, 180 s) instead — deepseek-r1 now passes the arithmetic
check (453 tokens, reasoning included) where it previously failed at the
128-token cap inside its own reasoning.

**Cline Act verification (2026-12-15).** `qwen3.5:9b` completed a real
Act task end-to-end (created and read back a file, 3 iterations).
`qwen2.5-coder:7b-instruct-q4_K_M` failed the same task (47 iterations,
tool-call JSON emitted as plain text, no file created) — it stays a
Plan/chat model, not an Act route. uEngineering routes therefore qualify
`qwen3.5:9b` for plan+act and the other curated models for plan only,
with the benchmark file as evidence.

Run it:

```sh
cd ~/Code/uCore/backend
.venv/bin/python ../scripts/ollama_benchmark.py            # dry run: report only
.venv/bin/python ../scripts/ollama_benchmark.py --apply    # remove dead models (receipted)
```

## Local landscape (reference)

Ollama's official library carries local builds for all of these families.
Sizes are the default-tag registry totals where verified; treat the rest
as orientation and verify in the registry before downloading (Depot-first
rule applies to every pull).

### General / chat

Gemma 3 (1B/4B/12B/27B), Gemma 4 (e2b/e4b/12b/31b) · Llama 3.1 (8B/70B/405B),
3.2 (1B/3B), 3.3 (70B), 4 Scout/Maverick · Qwen3 (1.7B/8B/14B/30B-A3B),
Qwen3.5 (9B/122B-A10B), Qwen4 (35B-A3B) · Mistral 7B · Phi 4 (14B),
Phi 4 Mini (3.8B) · GLM-4.7-Flash · Nemotron 3.5 Bolt 74B-A9B ·
GPT-OSS (20B/120B) · Granite 3.3 (8B), 4.2 (8B) · LFM2.5 8B-A1B ·
Muse Glimmer 30B (GGUF 18.2 GB, MLX 19.1 GB — see curated set).

### Coding

Qwen2.5-Coder (0.5B/1.5B/3B/7B/14B/32B) · DeepSeek-Coder (1.3B/6.7B) ·
Code Llama (7B/13B/34B/70B) · CodeGemma (2B/7B) · Devstral (24B).

### Reasoning

DeepSeek-R1 (1.5B/7B/8B/14B/32B/70B/671B — 671B is 404 GB, cloud-scale
only in practice) · QwQ (32B) · Qwen3 thinking tags.

### Vision / multimodal

Llama 3.2 Vision (11B/90B) · LLaVA (7B/13B/34B) · Moondream 2 (1.4B) ·
Gemma 3 vision tags · Qwen3.5 projector builds · Muse Glimmer MLX.

### Embedding

Nomic-embed-text (274 MB, installed) · other embed tags via `/api/embed`.

### Cloud-only (never local)

Tags ending `:cloud` / `-cloud` (e.g. `deepseek-v4-pro:cloud`,
`deepseek-v4.1-flash:cloud`) call Ollama's cloud service. uCore refuses
them in the local library (`validate_model_reference`) and uEngineering
refuses them as local routes. DeepSeek's hosted API models likewise stay
on the cloud lanes (OpenRouter/ClinePass), not in this library.

## Commands

```sh
# Live capability picture (one read model)
curl -s http://localhost:11434/api/tags | head -c 200   # raw Ollama
cd ~/Code/uCore/backend && .venv/bin/python -c \
  "import asyncio; from app.services.local_assistant import inventory; print(asyncio.run(inventory())['capability'])"

# Depot packs
cd ~/Code/SonicScrewdriver/cli && python3 -m sonic.cli depot list --depot ~/Code/Depot

# Library housekeeping (plan / prune / pull / remove, receipted)
cd ~/Code/uCore && python3 scripts/ollama_models.py --plan
cd ~/Code/uCore && python3 scripts/ollama_models.py --inventory

# Smoke + benchmark sweep
cd ~/Code/uCore && python3 scripts/ollama_benchmark.py --apply
```
