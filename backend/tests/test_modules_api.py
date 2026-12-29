"""Settings > Modules: safe disable, core guard, audit, no data touched."""
from pathlib import Path

import pytest

from app.api import modules_api as api


@pytest.fixture
def fake_code(tmp_path, monkeypatch):
    code = tmp_path / "Code"
    sonic = code / "SonicScrewdriver"
    sonic.mkdir(parents=True)
    (sonic / ".git").mkdir()
    (sonic / "registry.toml").write_text(
        '[[product]]\nname = "MarkSmith"\nrepo = "fredporter/MarkSmith"\n'
        'role = "vault/binder companion"\n'
        '[[product]]\nname = "SnackMachine"\nrepo = "fredporter/Snackbar"\n'
        'role = "Apple sync, secrets"\n'
        '[[product]]\nname = "Ghost"\nrepo = "fredporter/Ghost"\n'
        'role = "not installed"\n')
    for name in ("MarkSmith", "SnackMachine", "wp-operations"):
        (code / name).mkdir()
        (code / name / ".git").mkdir()
    monkeypatch.setenv("MARKSMITH_CODE_ROOT", str(code))
    monkeypatch.setenv("MARKSMITH_MODULES_TOML",
                       str(tmp_path / "Vault" / "modules.toml"))
    return tmp_path


def test_lists_only_installed_repos_with_cards(fake_code):
    modules = {m["id"]: m for m in api.list_modules()}
    # Installed repos plus the platform virtual catalogue entries.
    # WordPress stays on everland; Macs do not list wp-operations.
    expected = {"marksmith", "snackbar"}
    if api.local_device() == "everland":
        expected |= {"wp-operations", "google-plugin", "cogsocial",
                     "usocial", "social-vault"}
    else:
        expected |= {"apple-snacks"}
    assert set(modules) == expected
    assert "ghost" not in modules
    assert modules["marksmith"]["kind"] == "core"
    assert not modules["marksmith"]["toggleable"]
    assert modules["snackbar"]["enabled"]
    assert "Secret broker" in modules["snackbar"]["warning"]


def test_toggle_round_trip_writes_toml_and_audit(fake_code):
    off = api.set_module_enabled("snackbar", False)
    assert not off["enabled"] and off["status"] == "disabled"
    assert not api.is_module_enabled("snackbar")
    assert "snackbar = false" in api.config_path().read_text()
    on = api.set_module_enabled("snackbar", True)
    assert on["enabled"] and on["status"] == "installed"
    audit = api.config_path().with_name("modules-audit.jsonl").read_text()
    assert audit.count("snackbar") == 2


def test_config_path_vault_root_is_platform_correct(monkeypatch):
    monkeypatch.delenv("MARKSMITH_MODULES_TOML", raising=False)
    monkeypatch.delenv("UDOS_VAULT_ROOT", raising=False)
    monkeypatch.delenv("UDOS_USER_VAULT_ROOT", raising=False)
    home = Path.home()
    assert api.vault_root("Linux") == home / "Vaults" / "User"
    assert api.vault_root("Darwin") == home / "Documents" / "Vault"
    monkeypatch.setattr(api._platform, "system", lambda: "Linux")
    assert api.config_path() == \
        home / "Vaults" / "User" / "SnackMachine" / "modules.toml"
    monkeypatch.setattr(api._platform, "system", lambda: "Darwin")
    assert api.config_path() == \
        home / "Documents" / "Vault" / "SnackMachine" / "modules.toml"


def test_config_path_env_overrides_win_over_platform(monkeypatch, tmp_path):
    monkeypatch.setattr(api._platform, "system", lambda: "Linux")
    monkeypatch.delenv("MARKSMITH_MODULES_TOML", raising=False)
    monkeypatch.setenv("UDOS_USER_VAULT_ROOT", str(tmp_path / "AliasVault"))
    assert api.config_path() == \
        tmp_path / "AliasVault" / "SnackMachine" / "modules.toml"
    monkeypatch.setenv("UDOS_VAULT_ROOT", str(tmp_path / "EnvVault"))
    assert api.config_path() == \
        tmp_path / "EnvVault" / "SnackMachine" / "modules.toml"
    monkeypatch.setenv("MARKSMITH_MODULES_TOML", str(tmp_path / "custom.toml"))
    assert api.config_path() == tmp_path / "custom.toml"


def test_core_cannot_be_turned_off_and_unknown_refused(fake_code):
    with pytest.raises(ValueError):
        api.set_module_enabled("marksmith", False)
    assert api.is_module_enabled("marksmith")
    with pytest.raises(KeyError):
        api.set_module_enabled("nope", False)
