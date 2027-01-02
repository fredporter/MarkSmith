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
    for shell_id in ("gemini", "codex", "grok", "wizolt", "copilot", "cursor"):
        cfg = mcp_config(shell_id)
        assert "marksmith" in cfg
        assert "api-key" not in cfg.lower() or "snackbar://" in cfg


def test_instructions_one_source():
    files = instructions()
    assert {"AGENTS.md", "GEMINI.md", "CLAUDE.md"} <= set(files)
    assert files["AGENTS.md"] == files["GEMINI.md"] == files["CLAUDE.md"]
    assert "Vault / Binder boundaries" in files["AGENTS.md"]


def test_every_shell_instructions_incl_cursor():
    files = instructions()
    assert set(files) == {"AGENTS.md", "GEMINI.md", "CLAUDE.md",
                          ".cursor/rules/universal.mdc",
                          ".github/muse-instructions.md"}
    assert files[".cursor/rules/universal.mdc"].startswith(
        "---\ndescription:")
    assert "alwaysApply: true" in files[".cursor/rules/universal.mdc"]
    bodies = {v.split("# MarkSmith — Universal agent contract", 1)[1] for v in files.values()}
    assert len(bodies) == 1


def test_skills_registry_and_ecosystem_map():
    from app.api.agent_shells_api import (
        discover_skills,
        ecosystem_map,
        skill_install_status,
    )
    skills = discover_skills()
    assert len(skills) == 15
    assert all(s["valid"] and len(s["sha256"]) == 64 for s in skills)
    status = skill_install_status()
    assert status["shells"]["cursor"]["discovery"][0] == ".cursor/skills"
    assert status["shells"]["claude-code"]["state"] in ("installed", "partial")
    eco = ecosystem_map()
    assert {h["id"] for h in eco["hosts"]} == {
        "everland", "agentdigital", "wonderland"}
    assert {l["id"] for l in eco["lanes"]} == {
        "user-workflow", "engineering", "echo"}
    assert any(r["id"] == "MarkSmith" for r in eco["repos"])
    assert "cursor" in {s["id"] for s in eco["shells"]}


def test_generate_idempotent_and_no_clobber(tmp_path):
    import shutil
    from pathlib import Path

    from app.api.agent_shells_api import generate
    root = Path(__file__).resolve().parents[1]
    for rel in ("config/agent-shells.toml", "config/product-roles.toml",
                "docs/agent-shells/UNIVERSAL.md"):
        dest = tmp_path / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(root / rel, dest)
    (tmp_path / "skills/demo").mkdir(parents=True)
    (tmp_path / "skills/demo/SKILL.md").write_text(
        "---\nname: demo\ndescription: Demo skill.\n---\n# Demo\n")
    first = generate(tmp_path)
    assert first["ok"] and first["changed"]
    assert (tmp_path / ".cursor/rules/universal.mdc").is_file()
    link = tmp_path / ".claude/skills/demo"
    assert link.is_symlink() and (link / "SKILL.md").is_file()
    assert generate(tmp_path)["changed"] == []
    assert generate(tmp_path, write=False)["ok"]
    # A real directory where a symlink belongs is a conflict, not clobbered.
    link.unlink(); link.mkdir(); (link / "keep.txt").write_text("keep")
    result = generate(tmp_path)
    assert ".claude/skills/demo" in result["conflicts"]
    assert (link / "keep.txt").read_text() == "keep"


def test_guardrails_in_every_instruction_file():
    for name, body in instructions().items():
        assert "guardrails:v1" in body, name
        assert "Never commit or push directly to `main`" in body, name
        assert "Never touch SSH keys" in body, name
        assert "No Setup Story bloat" in body, name
        assert "Work on `main`, one checkout" not in body, name
