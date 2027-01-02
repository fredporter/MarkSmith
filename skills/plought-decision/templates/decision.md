---
title: "DECISION TITLE"
status: open            # open | decided | superseded
decider: Fred
deadline: YYYY-MM-DD
method: weighted-sum    # weighted-sum | topsis | pairwise | points
criteria:
  - {name: cost,       weight: 0.4, direction: lower}
  - {name: quality,    weight: 0.4, direction: higher}
  - {name: effort,     weight: 0.2, direction: lower}
alternatives:
  - {name: "Option A", scores: {cost: 8, quality: 6, effort: 5}}
  - {name: "Option B", scores: {cost: 4, quality: 9, effort: 7}}
  - {name: "Do nothing", scores: {cost: 10, quality: 3, effort: 10}}
outcome: null           # winning alternative name, once decided
decided_on: null
review_trigger: null    # date or event that reopens this
---

# DECISION TITLE

## Frame
Decision, deadline, constraints/vetoes (applied before scoring).

## Evidence
Per alternative/criterion: source links, quotes, numbers. Agent
research lands here; Fred's taste/money scores stay his.

## Scores
Run `score.py` on this file and paste output verbatim.

## Tradeoffs
Winner vs runner-up; sensitivity: does ±20% on the top weight flip it?

## Outcome
Decided: … on … because … Review when …
