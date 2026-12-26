# Skills library

MarkSmith keeps two skill inventories, plus the chips the scheduler can place.

| Inventory | Where | What it is |
| --- | --- | --- |
| Repo skills | `skills/*/SKILL.md` | Agent procedures. Each install loads the shared list plus its product-role list from `config/product-roles.toml`. |
| Runtime skills | `GET /api/skills` | Builtin skills the host can run. The live MacBook listed 45. |
| Catalogue | `backend/app/skills/catalogue.json` | Reviewed module records. 29 modules. |
| Recipe chips | Saved workflows with `recipe_text` | Block Builder chips. |
| Snack chips | `snack.<id>` | System snacks, listed as chips. |
| Script chips | `script.<id>` | Reviewed scripts with a fixed command. |

The older guide still says 41 catalogue skills. The live counts above are the ones to use until that guide is rechecked.

## What a chip can call

A Block Builder `STEP` can `USE` a skill, a snack chip, or a script chip. The schedule block can also `USE workflow.<id>` for a saved workflow.

Script chips are limited to `shadow_window_check`, `ollama_health`, and `device_observe`. The schedule cannot add arguments or name another script.

## Later work

Snack and script chips now sit in the same library as recipe chips. The next library step is a reviewed path for more scripts, still with fixed commands. Branching inside a recipe stays outside the Block Builder. A Mac schedule stays on that Mac unless CMMint is present to read it.
