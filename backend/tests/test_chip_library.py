"""Snack and script chips compile and stay on a reviewed allowlist."""
from __future__ import annotations

import pytest

from app.services.chip_library import SCRIPT_CHIPS, chip_recipe, lookup_chip, recipe_lookup
from app.services.recipe_compiler import compile_recipe


def test_script_chip_compiles():
    text = chip_recipe("Shadow window check", "script.shadow_window_check")
    result = compile_recipe(text, skill_lookup=recipe_lookup)
    assert result["ok"] is True
    assert result["steps"][0]["skill_id"] == "script.shadow_window_check"


def test_unknown_script_is_refused():
    text = chip_recipe("Nope", "script.not_reviewed")
    result = compile_recipe(text, skill_lookup=recipe_lookup)
    assert result["ok"] is False
    assert any(item["code"] == "unknown_skill" for item in result["diagnostics"])


def test_script_allowlist_is_fixed():
    assert "shadow_window_check" in SCRIPT_CHIPS
    assert lookup_chip("script.shadow_window_check") is not None
    assert lookup_chip("script.rm") is None


@pytest.mark.asyncio
async def test_script_chip_runs_the_reviewed_check():
    from app.services.chip_library import run_chip

    result = await run_chip("script.shadow_window_check")
    assert "returncode" in result
    assert result["success"] in (True, False)
