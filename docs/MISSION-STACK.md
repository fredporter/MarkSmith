# Mission stack — the 4 layers, explicit

One system, four layers. A skill with no stack has nothing to run on.
This is the canonical spec; templates, seed and preflight all point here.

| Layer | What it is here | Muse mapping |
|---|---|---|
| 1. Terminal | Dell-Mint (Linux host, canonical for Feedmachine), iMac (Apple host), MacBook (workstation) | Muse Code on the hosts; Agent Digital (personal agent) orchestrates |
| 2. Memory | Binders + Vault (markdown, source of truth), MEMORY.md | The briefing file + database, markdown-native and Fred's |
| 3. Connectivity | Connectors (Gmail, Drive, Meta, Xero…), MarkSmith MCP gateway, Snackbar bridge, CogSend; secrets only in the Snackbar Secret Store (Keychain on Mac, age store on Linux) | Connectivity inside the platforms Fred already runs |
| 4. Skills | MarkSmith skills, Setup Stories, USX audit gate, Wizard batches | The operating system that runs on the stack |

Definitions:

- **Binder** = memory + connectivity, scoped. One show/client/project: its
  docs, feeds, contacts and accounts, in one place.
- **Mission** = a skill chain with gates, configured in its binder
  (`binder.json` → `mission`). Mission Control lists Mission binders only.
  Dev tasks never belong to a Muse goal list.

## Declaration

Every Mission declares its stack in `mission.stack`. A new mission is born
with the default declaration; existing binders without one report
`undeclared` (never broken) until their mission config is next saved.

```json
"mission": {
  "title": "Fitzroy St Theatre shows",
  "goal": "Sell the season",
  "stack": {
    "terminal": {"host": "dell-mint", "agent": "muse"},
    "memory": {"binder": "fst", "vault": []},
    "connectivity": [
      {"id": "gmail", "account": "fred@dvlive.co"},
      {"id": "cogsend", "account": "fitzroysttheatre",
       "secret": "snackbar/feedmachine/fitzroysttheatre/api-token",
       "client": "feedmachine"}
    ],
    "skills": [
      {"id": "binder-librarian", "gate": null},
      {"id": "connectivity-check", "gate": null, "requires": ["binder-librarian"]},
      {"id": "draft", "gate": null, "requires": ["connectivity-check"]},
      {"id": "approval", "gate": "fred", "requires": ["draft"]},
      {"id": "publish", "gate": "fred", "requires": ["approval"]}
    ]
  }
}
```

Rules:

- **Foundation order is the contract.** Skills run in declared order; a
  skill's `requires` must appear earlier in the chain. Intake before
  drafting, approval before publishing.
- **`gate`** names the human approval that must pass before the next
  skill runs (`"fred"`), or `null` for autonomous steps.
- **Connectivity secrets are references, never values.** `secret` is a
  Snackbar namespace; preflight checks presence only.
- **Terminal is a host, not a hope.** A mission declared for `dell-mint`
  advances on Dell-Mint; elsewhere preflight says so.

Seed example: `seeds/mission-stack.fst.example.json` (truthful FST config).

## Preflight

`GET /api/binder/{binder_id}/preflight` returns per-layer status
(`ok` / `missing` / `declared-elsewhere` / `undeclared`), `ready`, and
`first_gap` — the first missing foundation layer/skill in layer order.

Mission advance paths (`authorise`, `run`/assemble) consult preflight and
refuse, naming the gap: *"Mission preflight blocked at connectivity
layer: Connectivity 'cogsend' not set up … complete its Setup Story
first."* Collections are not gated. This is the Setup Stories pattern
applied to missions: a step stops and tells you which foundation you
skipped, instead of failing downstream.

Implementation: `backend/app/flow/mission_stack.py`
(`default_stack`, `normalise_stack`, `preflight`, `require_ready`).
