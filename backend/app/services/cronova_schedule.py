"""Install the host-local Cronova timing wakeup from the device schedule.

Cronova supplies the clock only. The DAG posts a fixed loopback tick, and uCore
decides what is due. Maintenance dispatch stays with the in-process scheduler
until the shadow window is clean.
"""
from __future__ import annotations

from pathlib import Path

from app.core.settings import settings
from app.services.cronova_dags import TIMING_DAG_ID, as_yaml, timing_wakeup_dag


def dags_dir() -> Path:
    return settings.udos_home / "cronova" / "dags"


def sync_timing_wakeup(base_url: str = "http://127.0.0.1:8484") -> dict:
    """Write the minute wakeup DAG when this host already has a Cronova DAG directory."""
    directory = dags_dir()
    if not directory.is_dir():
        return {"written": False, "reason": "Cronova DAG directory is absent", "dag_id": TIMING_DAG_ID}
    path = directory / f"{TIMING_DAG_ID}.yaml"
    text = as_yaml(timing_wakeup_dag(base_url))
    previous = path.read_text(encoding="utf-8") if path.exists() else ""
    if previous == text:
        return {"written": False, "path": str(path), "dag_id": TIMING_DAG_ID, "unchanged": True}
    path.write_text(text, encoding="utf-8")
    return {"written": True, "path": str(path), "dag_id": TIMING_DAG_ID}
