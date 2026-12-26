"""Device schedule text blocks compile in the Block Builder language."""
from __future__ import annotations

from app.core import settings as settings_mod
from app.services.schedule_block import (
    compile_schedule,
    device_id,
    load_schedule,
    render_schedule,
)


STARTER = '''RECIPE "wonderland"
VERSION 1
DEVICE wonderland
TIMEZONE host

CONTAINER "Night"
STEP "Backup"
  USE backup
  AT 03:00
  WITH type = "full"

CONTAINER "Evening"
STEP "Vault discovery"
  USE workflow.wf-sprint-checkpoint-4b4cb322-d9c08689
  AT 20:00
'''


def test_starter_schedule_compiles():
    result = compile_schedule(STARTER, expect_device="wonderland")
    assert result["ok"] is True
    assert result["device"] == "wonderland"
    assert result["steps"][0]["use"] == "backup"
    assert result["steps"][0]["at"] == "03:00"
    assert result["steps"][1]["kind"] == "workflow"
    assert result["containers"][0]["title"] == "Night"


def test_missing_at_is_a_line_diagnostic():
    text = STARTER.replace("  AT 03:00\n", "")
    result = compile_schedule(text)
    assert result["ok"] is False
    assert any(item["code"] == "missing_at" for item in result["diagnostics"])


def test_device_mismatch_is_refused():
    result = compile_schedule(STARTER, expect_device="everland")
    assert result["ok"] is False
    assert any(item["code"] == "device_mismatch" for item in result["diagnostics"])


def test_render_round_trip_keeps_containers():
    compiled = compile_schedule(STARTER)
    again = compile_schedule(render_schedule(compiled))
    assert again["ok"] is True
    assert [step["use"] for step in again["steps"]] == ["backup", "workflow.wf-sprint-checkpoint-4b4cb322-d9c08689"]
    assert again["steps"][0]["container"] == "Night"


def test_device_id_recognises_the_three_home_machines():
    assert device_id("MacBook.local") == "wonderland"
    assert device_id("Freddys-iMac.local") == "agentdigital"
    assert device_id("FreddyiMac.local") == "agentdigital"
    assert device_id("dell-mint") == "everland"
    assert device_id("cmmint") == "everland"
    assert device_id("wonderland") == "wonderland"
    assert device_id("agentdigital") == "agentdigital"
    assert device_id("everland") == "everland"
    assert device_id("forge") == "everland"
    assert device_id("macbook") == "wonderland"
    assert device_id("imac") == "agentdigital"


def test_legacy_macbook_file_loads_as_wonderland(tmp_path, monkeypatch):
    home = tmp_path / "udos"
    schedules = home / "config" / "schedules"
    schedules.mkdir(parents=True)
    (schedules / "macbook.ucode").write_text(
        STARTER.replace("wonderland", "macbook"), encoding="utf-8")
    monkeypatch.setattr(settings_mod.settings, "udos_home", home)
    compiled = load_schedule("wonderland", create=True)
    assert compiled["ok"] is True
    assert compiled["device"] == "wonderland"
    assert (schedules / "wonderland.ucode").is_file()
    assert (schedules / "macbook.ucode").is_file()


def test_macs_talk_to_everland_and_not_to_each_other():
    from app.services.schedule_block import peer_allowed

    assert peer_allowed("wonderland", {"host": "cmmint", "role": "drone"})
    assert peer_allowed("agentdigital", {"host": "dell-mint", "role": "drone"})
    assert peer_allowed("wonderland", {"host": "everland", "role": "laptop"})
    assert peer_allowed("agentdigital", {"host": "everland.tailc7bdeb.ts.net", "role": "laptop"})
    assert not peer_allowed("wonderland", {"host": "Freddys-iMac.local", "role": "laptop"})
    assert not peer_allowed("wonderland", {"host": "agentdigital", "role": "laptop"})
    assert not peer_allowed("agentdigital", {"host": "MacBook.local", "role": "laptop"})
    assert not peer_allowed("agentdigital", {"host": "wonderland", "role": "laptop"})
    assert peer_allowed("everland", {"host": "MacBook.local", "role": "laptop"})
    assert peer_allowed("everland", {"host": "wonderland", "role": "laptop"})
    assert peer_allowed("everland", {"host": "Freddys-iMac.local", "role": "laptop"})
    assert peer_allowed("everland", {"host": "agentdigital", "role": "laptop"})
    assert not peer_allowed("everland", {"host": "cmmint", "role": "drone"})
    assert not peer_allowed("everland", {"host": "everland", "role": "laptop"})
    assert peer_allowed("macbook", {"host": "everland", "role": "drone"})
    assert peer_allowed("dell-mint", {"host": "wonderland", "role": "laptop"})
