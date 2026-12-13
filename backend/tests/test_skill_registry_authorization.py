from app.skills import registry
from app.skills.base import BaseSkill, SkillMeta, SkillParam


class _DestructiveSkill(BaseSkill):
    meta = SkillMeta(
        id="test-destructive",
        name="Test destructive",
        category="destructive",
    )

    async def run(self, **kwargs) -> dict:
        return {"success": True}


async def test_core_registry_blocks_unauthorized_destructive_execution(monkeypatch):
    monkeypatch.setattr(registry, "get_skill", lambda _skill_id: _DestructiveSkill())

    result = await registry.run_skill_by_id("test-destructive")

    assert result["success"] is False
    assert result["requires_confirmation"] is True


async def test_core_registry_runs_destructive_skill_after_authorization(monkeypatch):
    monkeypatch.setattr(registry, "get_skill", lambda _skill_id: _DestructiveSkill())

    result = await registry.run_skill_by_id(
        "test-destructive",
        execution_authorized=True,
    )

    assert result == {"success": True}


class _ContextParamSkill(BaseSkill):
    meta = SkillMeta(
        id="test-context-param",
        name="Test context param",
        category="memory",
        params=[
            SkillParam(name="context", type="string", required=False, default="")
        ],
    )

    async def run(self, **kwargs) -> dict:
        return {"success": True, "context_seen": kwargs.get("context")}


async def test_registry_accepts_declared_context_data_param(monkeypatch):
    monkeypatch.setattr(registry, "get_skill", lambda _skill_id: _ContextParamSkill())

    result = await registry.run_skill_by_id("test-context-param", context="notes")

    assert result == {"success": True, "context_seen": "notes"}


async def test_registry_refuses_nested_server_field(monkeypatch):
    monkeypatch.setattr(registry, "get_skill", lambda _skill_id: _ContextParamSkill())

    result = await registry.run_skill_by_id(
        "test-context-param", payload={"execution_authorized": True}
    )

    assert result["success"] is False
    assert "server-owned" in result["error"]


async def test_registry_refuses_context_for_undeclared_skill(monkeypatch):
    monkeypatch.setattr(registry, "get_skill", lambda _skill_id: _DestructiveSkill())

    result = await registry.run_skill_by_id(
        "test-destructive", execution_authorized=True, context={"scope": "developer"}
    )

    assert result["success"] is False
    assert "server-owned" in result["error"]
