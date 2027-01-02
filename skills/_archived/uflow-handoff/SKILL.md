---
name: uflow-handoff
lane: udos
owner: MarkSmith
version: 0.0.0
description: "Hand uCore content work to uFlow as a task and a run — enhancing content, generating Teletext pages, formatting or normalising Markdown — instead of editing content inside a code round. Use when an engineering card turns out to be content work, or when content should be tracked and reviewed in uFlow."
tier: any
task: uflow-archive
max_input: 4000
output: handoff-task
escalate_on: uflow-superseded
---

# Handing content work to uFlow

**uFlow owns workflows, tasks and runs. uEngineering owns code.** When a card
turns out to be *content* — a Vault document, a knowledge dataset, a Teletext
page, a Markdown normalisation — do not write it in the code checkout. Hand it
over and keep the engineering card as the link and the evidence.

## What counts as content

| Work | Owner | Entry point |
| --- | --- | --- |
| Enhance or enrich a document or dataset | uFlow task, `knowledge-curation` skill | `~/Code/uEngineering/skills/knowledge-curation/SKILL.md` |
| Generate or revise Teletext pages | uFlow task, `teletext-generation` skill | `http://127.0.0.1:8484/ucode?tab=teletext` |
| Format or normalise Markdown intake | uFlow task | `python3 ~/Code/uCore/scripts/format_universal_markdown.py <doc>` |
| Move or re-index documents | uEngineering (`udos-document-organisation`, `udos-documentation-index`) | those skills |

If it changes *what a document says*, it is uFlow's. If it changes *where a
document lives or how a surface serves it*, it is uEngineering's.

## The handoff

1. **Create the task** with the content brief, not the code brief:

```sh
curl -s -X POST http://127.0.0.1:8484/api/workflow/tasks \
  -H 'Content-Type: application/json' \
  -d '{"title":"Enrich the Vault page on …","body":"Scope, sources, acceptance","tags":["content"]}'
```

`title` and `body` are the fields the task store uses (`tags` is optional); it
answers `201` with the created task.

2. **Name the runner or skill** in the notes so the run is reproducible:
   `knowledge-curation` for canon proposals, `teletext-grid` for the After Hours
   Teletext matrix, or the Markdown intake pipeline below.
3. **Track and run it** through the existing uFlow routes: `GET /api/workflow/tasks`
   to read it back, `PATCH /api/workflow/tasks/{id}` to move state,
   `POST /api/workflow/tasks/{id}/actions` then `/execute-action` to run a linked
   action, `/approve` or `/reject` to settle it.
4. **Record the handoff** on the engineering card as a review note bound to the
   round's commit — the uFlow task id and its receipt path. Link, never copy: in
   the Agent pane, **Record evidence** with kind `note`, then park the card. The
   note is the evidence: “Content handed to uFlow task `<id>`; run receipt
   `$UDOS_HOME/flow/archive/<run>/`”. The content work no longer belongs to that
   round.

## Recipe: format Markdown before intake

```sh
cd ~/Code
python3 uCore/scripts/format_universal_markdown.py ~/Documents/Vault/notes/page.md   # validates + normalises to stdout
```

It checks the intake metadata and prints the normalised document; it does not
write the file. Apply it in the content owner (the Vault), which is uFlow's run —
not from the uCore checkout.

## Recipe: Teletext

The After Hours matrix is a uFlow task (`after-hours-teletext`) whose runner is
`teletext-grid`. Open `http://127.0.0.1:5175/ucode?tab=teletext`, select the
page, generate header, scene and subject, review each layer, then export the
reviewed JSON. The full rules are in the `teletext-generation` skill.

## Recipe: content enhancement

Propose canon and knowledge changes through the Wizard review path described in
`knowledge-curation`; verify with the read-only checks:

```sh
cd ~/Code/uCore
python3 scripts/knowledge_lint.py
python3 scripts/knowledge_index_check.py
python3 scripts/check_content_contract.py
```

## What not to do

- Do not write into `~/Documents/Vault`, `~/Documents/Shared`, `~/Public` or the knowledge datasets
  from a uEngineering round: those layers are the user's and the Wizard's.
- Do not duplicate the content tooling in uEngineering; reference these entries.
- Do not park the engineering card until the uFlow task id and receipt are in the
  evidence note.
