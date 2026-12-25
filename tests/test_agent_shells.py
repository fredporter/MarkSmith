import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.api.agent_shells_api import instructions, load_registry, mcp_config


def test_registry_roles_and_exclusions():
    reg = load_registry()
    by_id = {s["id"]: s for s in reg["shell"]}
    assert by_id["muse-code"]["role"] == "primary"
    assert by_id["gary"]["role"] == "excluded"
    assert by_id["mivia"]["role"] == "watchlist"
    assert by_id["claude-code"]["role"] == "reference"
    for shell in reg["shell"]:
        for ref in shell["secret_refs"]:
            assert ref.startswith("snackbar://")


def test_mcp_configs_no_secret_values():
    for shell_id in ("gemini", "codex", "grok", "wizolt", "copilot"):
        cfg = mcp_config(shell_id)
        assert "marksmith" in cfg
        assert "api-key" not in cfg.lower() or "snackbar://" in cfg


def test_instructions_one_source():
    files = instructions()
    assert set(files) == {"AGENTS.md", "GEMINI.md", "CLAUDE.md"}
    assert len(set(files.values())) == 1
    assert "Vault / Binder boundaries" in files["AGENTS.md"]
