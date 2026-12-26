"""Admit due snack and script chips from the device schedule block.

Maintenance skills stay with the maintenance scheduler. Workflow chips stay
with timing admission. This path only runs reviewed snack and script chips,
once per local day.
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from app.core.logging import log
from app.core.settings import settings
from app.services.chip_library import run_chip
from app.services.schedule_block import load_schedule, resolve_timezone


def _state_path() -> Path:
    return settings.data_dir / "schedule_chip_runs.json"


def _load_state() -> dict:
    path = _state_path()
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return payload if isinstance(payload, dict) else {}


def _save_state(state: dict) -> None:
    path = _state_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")


async def admit_due_chips(*, now: datetime | None = None) -> list[dict]:
    compiled = load_schedule(create=False)
    if not compiled.get("present") or not compiled.get("ok"):
        return []
    zone_name = resolve_timezone(str(compiled.get("timezone") or "host"))
    try:
        from zoneinfo import ZoneInfo

        moment = (now or datetime.now().astimezone()).astimezone(ZoneInfo(zone_name))
    except Exception:
        moment = now or datetime.now().astimezone()
    day = moment.date().isoformat()
    clock = moment.strftime("%H:%M")
    state = _load_state()
    ran = state.setdefault(day, {})
    results: list[dict] = []
    for step in compiled.get("steps") or []:
        kind = step.get("kind")
        if kind not in {"snack", "script"}:
            continue
        use = str(step.get("use") or "")
        at = str(step.get("at") or "")
        if not use or not at or clock < at or ran.get(use) == day:
            continue
        try:
            outcome = await run_chip(use, step.get("params") or {})
        except Exception as exc:  # noqa: BLE001 - a chip failure is a receipt, not a crash
            outcome = {"success": False, "error": str(exc)}
        ran[use] = day
        results.append({"use": use, "at": at, "day": day, "result": outcome})
        log.info("Schedule chip %s -> %s", use, outcome.get("success"))
    if results:
        # Drop older days so the receipt file stays small.
        state = {day: ran}
        _save_state(state)
    return results
