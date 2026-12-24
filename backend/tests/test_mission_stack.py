"""Mission stack declaration + preflight gate (docs/MISSION-STACK.md)."""
import pytest

from app.flow import mission_stack


def _mission(stack=None):
    mission = {"title": "T", "goal": "G"}
    if stack is not None:
        mission["stack"] = stack
    return {"id": "fst", "mission": mission}


def test_undeclared_mission_reports_not_broken(tmp_path):
    result = mission_stack.preflight(_mission(), tmp_path)
    assert result["status"] == "undeclared" and result["ready"] is False
    assert result["first_gap"]["layer"] == "stack"
    with pytest.raises(ValueError, match="stack layer"):
        mission_stack.require_ready(_mission(), tmp_path)


def test_collection_not_gated(tmp_path):
    meta = {"id": "x", "mission": None}
    assert mission_stack.preflight(meta, tmp_path)["ready"] is True
    mission_stack.require_ready(meta, tmp_path)


def test_default_stack_ready_on_declared_host(tmp_path):
    meta = _mission(mission_stack.default_stack("fst", host="dell-mint"))
    result = mission_stack.preflight(meta, tmp_path, hostname="dell-mint")
    assert result["ready"] is True
    assert result["layers"] == {k: "ok" for k in mission_stack.LAYERS}


def test_wrong_host_named(tmp_path):
    meta = _mission(mission_stack.default_stack("fst", host="dell-mint"))
    result = mission_stack.preflight(meta, tmp_path, hostname="imac")
    assert result["first_gap"]["layer"] == "terminal"
    assert "dell-mint" in result["first_gap"]["message"]


def test_missing_connectivity_secret_names_setup_story(tmp_path):
    stack = mission_stack.default_stack("fst", host="dell-mint")
    stack["connectivity"] = [{"id": "cogsend", "secret": "snackbar/x/y",
                              "client": "feedmachine"}]
    result = mission_stack.preflight(_mission(stack), tmp_path,
                                     hostname="dell-mint",
                                     secret_exists=lambda ns, c: False)
    assert result["first_gap"]["layer"] == "connectivity"
    assert "Setup Story" in result["first_gap"]["message"]


def test_skipped_foundation_skill_named(tmp_path):
    stack = mission_stack.default_stack("fst", host="dell-mint")
    stack["skills"] = [{"id": "publish", "gate": "fred", "requires": ["approval"]}]
    result = mission_stack.preflight(_mission(stack), tmp_path, hostname="dell-mint")
    assert result["first_gap"] == {
        "layer": "skills", "skill": "approval",
        "message": result["first_gap"]["message"]}
    assert "skipped" in result["first_gap"]["message"]


def test_normalise_rejects_non_declaration():
    assert mission_stack.normalise_stack(None) is None
    assert mission_stack.normalise_stack({"nope": 1}) is None
    stack = mission_stack.normalise_stack({"skills": ["draft"]}, "fst")
    assert stack["skills"] == [{"id": "draft", "gate": None}]
    assert stack["memory"]["binder"] == "fst"
