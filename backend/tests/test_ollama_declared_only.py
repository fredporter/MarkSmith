"""Ollama declared-only sweep (Fred, 2026-12-24): no enabled provider/
skill/module claims a dead localhost Ollama on any host."""
from app.api import modules_api as modules
from app.services import writing_assist
from app.services.provider_router import ProviderRouter, ollama_enabled
from app.skills import state


def test_provider_disabled_and_demoted_by_default(monkeypatch):
    monkeypatch.delenv("UCORE_OLLAMA_ENABLED", raising=False)
    assert ollama_enabled() is False
    router = ProviderRouter()
    ollama = router.providers["ollama"]
    assert ollama.enabled is False
    assert ollama.priority > router.providers["openrouter"].priority
    assert all(not m["provider"] == "ollama" for m in router.list_models())
    assert router.get_provider().name != "ollama"


def test_provider_opt_in_only(monkeypatch):
    monkeypatch.setenv("UCORE_OLLAMA_ENABLED", "1")
    assert ollama_enabled() is True


def test_ollama_models_skill_default_disabled(tmp_path, monkeypatch):
    from app.core.settings import settings
    monkeypatch.setattr(settings, "udos_home", tmp_path)
    assert state.is_skill_enabled("ollama_models") is False
    assert state.is_skill_enabled("summarise_excerpt") is True
    state.set_skill_enabled("ollama_models", True)
    assert state.is_skill_enabled("ollama_models") is True


def test_writing_preference_apple_first_no_ollama():
    for task in ("writing", "summarise", "code"):
        assert "ollama" not in writing_assist.preference_order(task)
    assert writing_assist.preference_order("writing")[0] == "apple-intelligence"


def test_module_registry_enabled_installed_consistent(tmp_path, monkeypatch):
    monkeypatch.setattr(modules, "_code_root", lambda: tmp_path)
    monkeypatch.setattr(modules, "local_device", lambda: "dell-mint")
    for row in modules.list_modules("dell-mint"):
        if row["enabled"]:
            assert row["installed"], row
        if not row["installed"]:
            assert row["status"] == "declared" and row["declared_only"], row


def test_ollama_addon_declared_only_on_imac(tmp_path, monkeypatch):
    (tmp_path / "OllamaAddon" / ".git").mkdir(parents=True)
    monkeypatch.setattr(modules, "_code_root", lambda: tmp_path)
    monkeypatch.setattr(modules, "local_device", lambda: "imac")
    monkeypatch.setattr(modules.shutil, "which", lambda _: None)
    rows = {m["id"]: m for m in modules.list_modules("imac")}
    addon = rows["ollama-addon"]
    assert addon["installed"] is True  # repo checkout, via path alias
    assert addon["enabled"] is False and addon["declared_only"] is True
    assert addon["status"] == "declared"
    assert modules.is_module_enabled("ollama-addon", "imac") is False
