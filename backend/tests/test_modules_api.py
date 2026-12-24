"""Settings > Modules: safe disable, core guard, audit, no data touched."""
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
        '[[product]]\nname = "Snackbar"\nrepo = "fredporter/Snackbar"\n'
        'role = "Apple sync, secrets"\n'
        '[[product]]\nname = "Ghost"\nrepo = "fredporter/Ghost"\n'
        'role = "not installed"\n')
    for name in ("MarkSmith", "Snackbar", "wp-operations"):
        (code / name).mkdir()
        (code / name / ".git").mkdir()
    monkeypatch.setenv("MARKSMITH_CODE_ROOT", str(code))
    monkeypatch.setenv("MARKSMITH_MODULES_TOML",
                       str(tmp_path / "Vault" / "modules.toml"))
    return tmp_path


def test_lists_only_installed_repos_with_cards(fake_code):
    modules = {m["id"]: m for m in api.list_modules()}
    # Installed repos plus the Linux virtual catalogue entries.
    assert set(modules) == {"marksmith", "snackbar", "wp-operations",
                            "google-plugin", "cogsocial", "usocial",
                            "social-vault"}
    assert "ghost" not in modules
    assert modules["marksmith"]["kind"] == "core"
    assert not modules["marksmith"]["toggleable"]
    assert modules["snackbar"]["enabled"]
    assert "Secret broker" in modules["snackbar"]["warning"]


def test_toggle_round_trip_writes_toml_and_audit(fake_code):
    off = api.set_module_enabled("wp-operations", False)
    assert not off["enabled"] and off["status"] == "disabled"
    assert not api.is_module_enabled("wp-operations")
    assert "wp-operations = false" in api.config_path().read_text()
    on = api.set_module_enabled("wp-operations", True)
    assert on["enabled"] and on["status"] == "installed"
    audit = api.config_path().with_name("modules-audit.jsonl").read_text()
    assert audit.count("wp-operations") == 2


def test_core_cannot_be_turned_off_and_unknown_refused(fake_code):
    with pytest.raises(ValueError):
        api.set_module_enabled("marksmith", False)
    assert api.is_module_enabled("marksmith")
    with pytest.raises(KeyError):
        api.set_module_enabled("nope", False)
