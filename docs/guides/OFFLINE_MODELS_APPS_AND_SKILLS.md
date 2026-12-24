# Offline models, apps and skills

> **Currency banner (2026-12-24):** there is **no Ollama on the Dell**
> (removed at Fred's direction). Linux local AI uses Apple Intelligence
> on the iMac via the Snackbar bridge, fail-closed when the bridge/AI
> Shortcuts are unavailable — no cloud fallback. The Ollama material
> below describes the former host-provided model lane and is **not** a
> Dell install instruction; do not install Ollama on the Dell from this
> page. Product name below: MarkSmith (formerly uCore). Catalogue counts
> were not re-verified in this pass.

Audience: a beginner who wants local AI without a cloud account, and honest
answers about what uCore installs, what the host provides, and what is refused.
Status words are defined in [First-time setup and quickstart](QUICKSTART.md).

There are three different things on this page, and they behave differently:

| Thing | Who owns the bytes | Status |
| --- | --- | --- |
| Ollama and its models | The host — Ollama installed on your machine | **Installed / provided by host** |
| Applications (in the catalogue) | uCore stages a verified copy under `UDOS_HOME/apps/<id>` | **Installed** as a catalogue (62 entries); execution **Supported** for reviewed apps that declare it (A02, Docker); Offline Reading Pack shipped (A03) |
| Skills (43 in the catalogue) | Host-provided builtin skills | **Installed / provided by host**, enable/disable gated |

## Local models: Ollama is host-provided

- **Installed (host-provided).** Ollama is a host tool. uCore reports it and
  **never installs a second copy beside the host's**: asking the catalogue to
  install Ollama is refused (HTTP 409) with “provided by the host; installing a
  second copy beside 'ollama' is not offered”. Model bytes always stay
  Ollama-owned; the app installer will not stage them.
- **Live inventory.** What you can actually use is whatever Ollama currently
  reports. uCore reads one live inventory (installed tags, running models,
  usage, disk policy) — there is no separate uCore-side list to trust instead.
  If Ollama is not running, the inventory reports it offline rather than
  inventing models.
- **Continue without AI.** At first setup you may choose an installed model or
  continue without AI. Choosing none is a complete, supported way to use
  uCore locally; nothing else breaks.
- **Downloading another model is an explicit, durable job — Manual to start.**
  Pulling a named model tag happens through the durable model-download job
  (`POST /api/assistant/models/pull`), not through the app catalogue. The job
  record is durable and survives a restart (non-terminal jobs return to the
  queue and are retried, up to 3 attempts); partial model bytes are resumed
  server-side by Ollama. So the honest unit of durability is the **job
  record plus Ollama's own resume**, not a uCore copy of the bytes. Jobs appear
  in the unified Queue as `model-download` work with percentage progress. A
  minimum free-disk floor can refuse a pull before it starts.
- **Catalogue model entries are reviewed Ollama tags, not staged packs.**
  The catalogue now lists reviewed model entries (Gemma 4 12B, Qwen 3.5 9B,
  DeepSeek R1 Distill 8B, Qwen3 14B, Qwen2.5 Coder 7B, Muse Glimmer 30B and
  its MLX build, plus one discovered-unqualified small coder — see the count
  breakdown below). Those entries name Ollama tags uCore can report and pull
  through the durable job above; the model bytes themselves stay Ollama-owned
  on the host and are never staged by the app installer. A “recommended pack”
  still means a tag you explicitly pull yourself (or already have locally) —
  uCore does not download a bundled pack beside Ollama.

## Applications: a reviewed catalogue, most of it not installable

The catalogue (`config/app-catalogue.json`, checked by
`scripts/check_app_catalogue.py`) holds **62 entries**: 2 reviewed
applications (Ollama, host-provided as above, and Offline Reading Pack,
staged from the Depot with a runnable execution contract), **9 `discovered-unqualified`
applications** (uCode Studio, uCore Publish, HomeNook, uCode+ Studio,
Groovebox, Sonic Screwdriver, uCoreGoo Bridge, SnackMachine, uCode2), 8 model
entries (the reviewed Ollama tags named above, plus the
discovered-unqualified Qwen2.5 Coder 3B), and 43 reviewed
skills (below).

- **Discovered-unqualified means never installable.** Those 9 entries exist so
  their owner is visible. They have no reviewed licence/version/signature and
  the installer refuses them before writing a byte. Any guide, badge or memory
  that says they can be installed from here is wrong until a catalogue review
  promotes an entry — none has been promoted by the K07/K08 passes.
- **What an install means, where it is offered:** stage under
  `UDOS_HOME/apps/staging/<id>`, hash-verify the bytes, then atomically switch
  `UDOS_HOME/apps/<id>/active.json`, retaining the previous version for
  rollback. A failed attempt never touches the active pointer. **Verify**
  re-hashes the active payload; **rollback** restores the recorded previous
  version. Mutating catalogue actions require the `manage_applications`
  capability (administrator profile); reads do not.
- **Execution is Supported for reviewed apps that declare it (A02).** A reviewed
  application whose catalogue entry carries an `execution` block (a pinned
  container image) can be **Run** from the Snackbar Applications panel: uCore
  stages copies of the input files you name (they must live in your Vault,
  Shared folder, or run staging), runs the app in an isolated container with
  no network (unless the entry allows loopback), CPU/memory/time/output
  limits, and audited credentials, then shows the bounded log and the output
  list. Runs need Docker running; without it, runs are refused with a clear
  message and nothing else in uCore is affected. Installing alone does not
  make an app runnable — only a reviewed entry with an execution contract
  gets a Run button. **Preview** (`GET /api/catalogue/{id}/preview`) first:
  a read-only report naming the release artifact, whether its digest matches
  the catalogue, the install/staging roots, what an install or run would
  write, and the execution contract — nothing is written. The first runnable
  reviewed application is **Offline Reading Pack** (A03): it packages Vault
  Markdown notes into an index + manifest inside the container, and a
  completed run's output can be **Adopt into Binder** from the panel, copying
  the verified files into that Binder's documents with provenance recorded;
  repeating the adoption reports `already_adopted` instead of duplicating
  bytes.
- **Removal preserves your output (A03).** `DELETE /api/catalogue/{id}` on a
  staged depot application moves the install tree aside to a visible
  `<id>.uninstalled-<stamp>` folder with an `uninstall-receipt.json` — it is
  never deleted outright, and repeating it reports `already_removed`. Run
  outputs adopted into a Binder, the run store and the Depot artifact live
  outside the install tree and are **never touched**, so user output survives
  an uninstall byte for byte. Host-provided entries (Ollama, skills) stage no
  copy here and keep the honest **501** refusal. Do not delete
  `UDOS_HOME/apps/<id>` by hand to simulate an uninstall.

## Skills: host-provided, enable/disable gated

- **Installed (host-provided).** The 43 catalogue skills are builtin skills
  published through the skills registry, with version and provenance shown in
  Settings. They are not staged by the app installer, and externally packaged
  Python/shell skill bundles stay refused — the A02 executor runs reviewed
  applications only, never skill bundles.
- **Enable/disable is the organise control.** Each skill can be enabled or
  disabled; the choice persists in `$UDOS_HOME/skill-state.json` (default:
  enabled). Disabling a skill removes it from what runs; it does not delete
  the skill or its outputs.
- **Draft outputs are labelled honestly.** A skill whose output kind is
  `draft` is shown as “Draft only (validation: not-run)” (uCode drafts) —
  produced, but not validated. Treat a draft as a starting point to review,
  never as finished work.
- **Supported (A03):** the reading-pack demonstration shipped — preview,
  install, run, inspect output, adopt into a Binder, repeat safely, and
  data-preserving uninstall (§ Applications above). Externally packaged skill
  bundles stay refused even though reviewed applications can run (A02).
