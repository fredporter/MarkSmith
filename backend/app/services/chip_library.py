"""Chips the scheduler can place: recipe workflows, snacks, and reviewed scripts.

A chip is a saved text block. Snacks and scripts use the same RECIPE shape as
the Workflow Block Builder, and the runner dispatches by the USE prefix.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Any

from app.skills.base import SkillMeta

REPO_ROOT = Path(__file__).resolve().parents[3]

#: Reviewed scripts with a fixed argv. The schedule cannot add arguments.
SCRIPT_CHIPS: dict[str, dict[str, str]] = {
    "shadow_window_check": {
        "title": "Shadow window check",
        "script": "scripts/shadow_window_check.py",
    },
    "ollama_health": {
        "title": "Ollama health",
        "script": "scripts/ollama_health.py",
    },
    "device_observe": {
        "title": "Device observe",
        "script": "scripts/device_observe.py",
    },
}


def chip_recipe(title: str, use: str) -> str:
    return (
        f'RECIPE "{title}"\n'
        "VERSION 1\n\n"
        f'STEP "{title}"\n'
        f"  USE {use}\n"
    )


def _snack_rows() -> list[dict[str, Any]]:
    try:
        from snackbar.popcorn.system_snacks import list_system_snacks
    except ImportError:
        return []
    rows = []
    for snack in list_system_snacks() or ():
        snack_id = str(snack.get("id") or "").strip()
        if not snack_id:
            continue
        title = str(snack.get("name") or snack_id)
        use = f"snack.{snack_id}"
        rows.append(
            {
                "id": use,
                "title": title,
                "kind": "snack",
                "use": use,
                "source": chip_recipe(title, use),
            }
        )
    return rows


def list_chips() -> list[dict[str, Any]]:
    """Snack and script chips. Recipe workflows stay on the workflow list."""
    chips = _snack_rows()
    for script_id, meta in SCRIPT_CHIPS.items():
        use = f"script.{script_id}"
        chips.append(
            {
                "id": use,
                "title": meta["title"],
                "kind": "script",
                "use": use,
                "source": chip_recipe(meta["title"], use),
            }
        )
    return chips


def lookup_chip(use: str) -> SkillMeta | None:
    """SkillMeta stand-in so the recipe compiler can accept snack and script chips."""
    if use.startswith("snack."):
        snack_id = use.split(".", 1)[1]
        for row in _snack_rows():
            if row["use"] == use or row["id"] == snack_id:
                return SkillMeta(id=use, name=row["title"], description="System snack", params=[])
        return None
    if use.startswith("script."):
        script_id = use.split(".", 1)[1]
        meta = SCRIPT_CHIPS.get(script_id)
        if meta is None:
            return None
        return SkillMeta(id=use, name=meta["title"], description="Reviewed script", params=[])
    return None


def recipe_lookup(skill_id: str):
    from app.skills.registry import get_skill

    skill = get_skill(skill_id)
    if skill is not None:
        return skill.meta
    return lookup_chip(skill_id)


async def run_chip(use: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    """Run one snack or script chip. Skills stay on the skill runner."""
    params = params or {}
    if use.startswith("snack."):
        from app.services.executable_registry import run_executable

        snack_id = use.split(".", 1)[1]
        action = params.get("action")
        text = params.get("text")
        result = await run_executable(snack_id, action if isinstance(action, str) else None, text=text)
        if not result.get("success") and result.get("error") == f"Executable '{snack_id}' not found":
            # System snacks are listed by snack id, while the executable registry
            # uses the same id. A missing snack is a failed chip, not a crash.
            return {"success": False, "error": f"Snack '{snack_id}' is not available"}
        return result
    if use.startswith("script."):
        script_id = use.split(".", 1)[1]
        meta = SCRIPT_CHIPS.get(script_id)
        if meta is None:
            return {"success": False, "error": f"Script '{script_id}' is not a reviewed chip"}
        script = REPO_ROOT / meta["script"]
        if not script.is_file():
            return {"success": False, "error": f"Script '{script_id}' is missing"}
        completed = subprocess.run(
            [sys.executable, str(script)],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
        return {
            "success": completed.returncode == 0,
            "returncode": completed.returncode,
            "stdout": (completed.stdout or "")[-4000:],
            "stderr": (completed.stderr or "")[-2000:],
        }
    return {"success": False, "error": f"Chip '{use}' is not a snack or script"}
