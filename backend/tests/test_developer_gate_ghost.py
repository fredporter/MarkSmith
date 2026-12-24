"""Developer gate (Wizard name+role) and Ghost read-only default."""
from app.services.execution_authority import developer_gate_open, is_guest_role, scope_for_role
from app.services.human_roles import capabilities_for, canonical_role
from app.services.identity import Identity, Profile


def test_gate_requires_wizard_name_and_role():
    assert developer_gate_open("Wizard", "wizard")
    assert not developer_gate_open("Fred", "wizard")
    assert not developer_gate_open("Wizard", "knight")
    assert not developer_gate_open("wizard", "wizard")
    assert scope_for_role("wizard", "Fred") == "user"
    assert scope_for_role("wizard", "Wizard") == "developer"
    assert scope_for_role("developer", "Wizard") == "user"


def test_ghost_read_only():
    assert canonical_role("ghost") == ("ghost", False, "canonical")
    caps = capabilities_for("ghost")
    assert caps["read_global_knowledge"] and caps["read_public_tombs"]
    assert not caps["edit_preferences"]
    assert not caps["publish_local"] and not caps["publish_cloud"]
    assert is_guest_role("ghost")


def test_blank_user_is_ghost():
    assert Profile().to_dict() == {"id": "default", "name": "Ghost", "role": "ghost"}
    assert Profile.from_dict({}).name == "Ghost"
    assert Profile.from_dict({"name": " ", "role": ""}).role == "ghost"
    ident = Identity()
    assert ident.profiles[0].name == "Ghost" and ident.profiles[0].role == "ghost"
