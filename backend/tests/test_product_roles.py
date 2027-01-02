from pathlib import Path

from app import product_roles as roles

ROOT = Path(__file__).resolve().parents[2]


def test_linux_role_loads_shared_core(monkeypatch):
    monkeypatch.delenv("MARKSMITH_PRODUCT_ROLE", raising=False)
    monkeypatch.setattr(roles.platform, "system", lambda: "Linux")
    snap = roles.snapshot()
    assert snap["role"] == "linux-server"
    ids = {row["id"] for row in snap["skills"]}
    assert "ecosystem" in ids
    assert "usx-recipe" in ids
    assert "apple-snacks" not in ids
    assert "popcorn-launchd-recovery" not in ids
    assert "google-lane" not in ids
    assert snap["missingSkills"] == []


def test_mac_role_loads_shared_core(monkeypatch):
    monkeypatch.delenv("MARKSMITH_PRODUCT_ROLE", raising=False)
    monkeypatch.setattr(roles.platform, "system", lambda: "Darwin")
    snap = roles.snapshot()
    assert snap["role"] == "mac"
    ids = {row["id"] for row in snap["skills"]}
    assert "ecosystem" in ids
    assert "marksmith-documentation-index" in ids
    assert "apple-snacks" not in ids
    assert "popcorn-launchd-recovery" not in ids
    assert "google-lane" not in ids
    assert snap["missingSkills"] == []


def test_every_repo_skill_belongs_to_one_role():
    lists = roles.skill_lists()
    assigned = lists["shared"] + lists["linux-server"] + lists["mac"]
    assert len(assigned) == len(set(assigned))
    assert set(assigned) == roles.catalogue_skill_ids()
    for name in assigned:
        assert (ROOT / "skills" / name / "SKILL.md").is_file()


def test_override_selects_linux_server_on_a_mac(monkeypatch):
    monkeypatch.setenv("MARKSMITH_PRODUCT_ROLE", "linux-server")
    monkeypatch.setattr(roles.platform, "system", lambda: "Darwin")
    assert roles.local_role() == "linux-server"
