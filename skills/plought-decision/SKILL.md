---
name: plought-decision
lane: udos
owner: MarkSmith
version: 0.0.0
description: "Run structured decisions (alternatives, weighted criteria, weighted-sum/TOPSIS scoring, sensitivity check) as a markdown binder file, recording outcome and rationale."
tier: any
task: score-decision
max_input: 8000
output: decision-binder
escalate_on: missing-criteria-or-weights
---

# Plought decision

Structured decisions as a markdown binder, Plought-style (Ross order
#3, adopted 2026-12-27). Method only — no Plought code (licence
unverified). For keep/merge/retire, venue, supplier and show calls.

## Set up the decision

- One decision = one markdown file in the relevant binder (template:
  `templates/decision.md`). Frontmatter carries alternatives,
  criteria, weights, method, status; body carries evidence and the
  recorded outcome. Sync, never duplicate: link, don't copy.
- Frame first: decision, deadline, who decides, what "good" means,
  constraints that eliminate alternatives outright (apply those
  before scoring — a vetoed option never wins on points).
- Alternatives: real options only, including do-nothing/status quo.
  Agent researches and suggests alternatives/criteria; Fred owns
  weights and scores that encode taste or money.
- Criteria: 3–7, each measurable or explicitly judgement-scored,
  direction stated (higher/lower better), weights summing to 1.

## Score it

- Default method: weighted sum on 0–10 scores. Use TOPSIS when
  alternatives cluster and distance-to-ideal matters; pairwise or
  point allocation when Fred can't weight criteria cold — convert
  the result back to weights and record them.
- Run `templates/score.py decision.md` (stdlib only): it reads the
  frontmatter tables, prints weighted-sum and TOPSIS rankings, and
  flags weight/score errors. Paste its output into the file; never
  hand-edit totals.
- Sensitivity check before recommending: vary the top weight ±20%
  and say whether the winner flips. A winner that flips on noise is
  a judgement call — present it as one, with the tradeoff summary.

## Decide and record

- Recommendation = winner + runner-up + the one tradeoff that could
  change it, in that order. Fred decides; record outcome, date,
  rationale and review trigger in the file, status `decided`.
- Keep/merge/retire decisions also follow the retire-or-keep audit
  skill: scope every removal to its surface, separate evidence from
  mentions, verify live state after the strip.
- Revisit only on the recorded trigger (date, price move, new
  alternative), not by re-scoring from memory.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Two-option, low-stakes calls: skip scoring, write pros/cons and
  decide in the same note. The template earns its keep when money,
  venues or retirements are on the table.
