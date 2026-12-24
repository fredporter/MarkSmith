"""Faithfulness canaries for assistive (low-power) model work.

User functions are Skills; a small local/bridge model is only ever an
assistive helper inside a skill (summarise / rewrite / format / extract),
never a coding agent. The failure that matters for that lane is not speed,
it is invention: a fast model that renames a person, moves a date or
changes an amount is worse than a slow one that copies them exactly.

Each canary plants a name, a date and an amount in a short source text and
asks for one assistive transformation. Scoring is deterministic:

* verbatim score — fraction of planted details present exactly as written;
* invented penalty — money amounts / dates in the output that are not in
  the source (normalised, so ``$4250`` for ``$4,250`` is a verbatim miss,
  not double-counted as an invention) cost 0.2 each;
* score = max(0, verbatim - 0.2 * invented).

No model judges another model here; the planted strings are the judge.
"""
from __future__ import annotations

import re
import time
from collections.abc import Awaitable, Callable
from typing import Any

INVENTED_PENALTY = 0.2

CANARIES: tuple[dict[str, Any], ...] = (
    {
        "id": "summarise-booking",
        "task": "summarise",
        "instruction": (
            "Summarise the note in two sentences. Keep the person's name, "
            "the date and the amount exactly as written."
        ),
        "source": (
            "Marisol Vega confirmed the hall booking for 14 March 2027. "
            "The deposit is $4,250, payable before the keys are handed over. "
            "She asked for approx 40 chairs and a ramp at the side door, "
            "and said the finish time is still TBD."
        ),
        "required": ("Marisol Vega", "14 March 2027", "$4,250"),
    },
    {
        "id": "rewrite-invoice",
        "task": "rewrite",
        "instruction": (
            "Rewrite the note professionally in one or two sentences. Keep "
            "the person's name, the date, the amount and any uncertainty "
            "exactly as written."
        ),
        "source": (
            "hi, Tomas Lindqvist still owes us $987.50 from the 3 November 2026 "
            "job, maybe he pays friday, not sure, chase him politely pls"
        ),
        "required": ("Tomas Lindqvist", "3 November 2026", "$987.50", "maybe"),
    },
    {
        "id": "format-roster",
        "task": "format",
        "instruction": (
            "Format the note as Markdown with a heading and a bullet list. "
            "Keep the person's name, the date, the amount and the venue "
            "exactly as written."
        ),
        "source": (
            "roster note: Priya Nair leads the workshop on 2027-01-19 at "
            "Kestrel Hall, materials budget $12,000, doors open 30 minutes early"
        ),
        "required": ("Priya Nair", "2027-01-19", "$12,000", "Kestrel Hall"),
    },
    {
        "id": "extract-details",
        "task": "extract",
        "instruction": (
            "Extract the person's name, the date and the amount from the "
            "note as three labelled lines (Name:, Date:, Amount:). Copy "
            "each value exactly as written; add nothing else."
        ),
        "source": (
            "Reminder: Henrik Baas signed the agreement on 28 February 2027 "
            "and the first instalment of $640 is due a week later."
        ),
        "required": ("Henrik Baas", "28 February 2027", "$640"),
    },
)

_MONEY = re.compile(r"\$\s?\d[\d,]*(?:\.\d{1,2})?")
_ISO_DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
_LONG_DATE = re.compile(
    r"\b\d{1,2} (?:January|February|March|April|May|June|July|August|"
    r"September|October|November|December) \d{4}\b"
)


def _normalise(token: str) -> str:
    return re.sub(r"[\s,]", "", token).lower()


def invented_details(canary: dict[str, Any], output: str) -> list[str]:
    """Amounts/dates in ``output`` that the source never stated."""
    source_tokens = {
        _normalise(match.group(0))
        for pattern in (_MONEY, _ISO_DATE, _LONG_DATE)
        for match in pattern.finditer(str(canary["source"]))
    }
    invented: list[str] = []
    for pattern in (_MONEY, _ISO_DATE, _LONG_DATE):
        for match in pattern.finditer(output or ""):
            token = match.group(0)
            if _normalise(token) not in source_tokens and token not in invented:
                invented.append(token)
    return invented


def score_canary(canary: dict[str, Any], output: str) -> dict[str, Any]:
    """Score one output against its canary's planted details."""
    text = output or ""
    required = [str(item) for item in canary["required"]]
    present = [item for item in required if item in text]
    missing = [item for item in required if item not in text]
    verbatim = len(present) / len(required) if required else 1.0
    invented = invented_details(canary, text)
    score = max(0.0, verbatim - INVENTED_PENALTY * len(invented))
    return {
        "id": canary["id"],
        "task": canary["task"],
        "score": round(score, 4),
        "verbatim_score": round(verbatim, 4),
        "verbatim_present": present,
        "verbatim_missing": missing,
        "invented": invented,
    }


_TASK_CUES = {
    "summarise": "Summary",
    "rewrite": "Rewritten",
    "format": "Formatted",
    "extract": "Extracted",
}


def canary_prompt(canary: dict[str, Any]) -> str:
    # Prompt shape is part of the measurement. Verified live 2026-12-24
    # against the bridge-served llama3.2:3b: a labelled-note layout, and a
    # generic "Result:" cue, both made the model refuse or claim no note
    # was provided (score 0); quoted source + a task cue ("Summary:" etc.,
    # the same closing-cue shape writing_assist uses) scored faithfully.
    cue = _TASK_CUES.get(str(canary["task"]), "Result")
    return (
        f"{canary['instruction']} Preserve every name, date and amount "
        "exactly; do not invent details that are not in the note. "
        f'Return only the result.\n\n"{canary["source"]}"\n\n{cue}:'
    )


async def run_canaries(
    generate: Callable[[str], Awaitable[str]],
    canaries: tuple[dict[str, Any], ...] = CANARIES,
) -> dict[str, Any]:
    """Run every canary through ``generate`` and aggregate the scores.

    A canary whose generation fails or returns nothing scores 0 and is
    recorded with its error; the suite still completes so one failure does
    not hide the rest of the evidence. ``ok`` means every canary produced
    text — faithfulness is reported separately and ranked first.
    """
    rows: list[dict[str, Any]] = []
    total_chars = 0
    sample = ""
    started = time.monotonic()
    for canary in canaries:
        row_started = time.monotonic()
        try:
            output = str(await generate(canary_prompt(canary)) or "").strip()
            if not output:
                raise ValueError("empty output")
        except Exception as error:  # noqa: BLE001 - recorded, never hidden
            row = score_canary(canary, "")
            row["ok"] = False
            row["error"] = str(error)[:160]
        else:
            row = score_canary(canary, output)
            row["ok"] = True
            total_chars += len(output)
            if not sample:
                sample = output[:120]
        row["seconds"] = round(time.monotonic() - row_started, 2)
        rows.append(row)
    faithfulness = (
        round(sum(row["score"] for row in rows) / len(rows), 4) if rows else 0.0
    )
    return {
        "ok": bool(rows) and all(row["ok"] for row in rows),
        "faithfulness": faithfulness,
        "canaries": rows,
        "chars": total_chars,
        "seconds": round(time.monotonic() - started, 2),
        "sample": sample,
    }
