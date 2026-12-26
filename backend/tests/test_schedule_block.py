"""Device schedule text blocks compile in the Block Builder language."""
from __future__ import annotations

from app.services.schedule_block import compile_schedule, device_id, render_schedule


STARTER = '''RECIPE "macbook"
VERSION 1
DEVICE macbook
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
    result = compile_schedule(STARTER, expect_device="macbook")
    assert result["ok"] is True
    assert result["device"] == "macbook"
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
    result = compile_schedule(STARTER, expect_device="dell-mint")
    assert result["ok"] is False
    assert any(item["code"] == "device_mismatch" for item in result["diagnostics"])


def test_render_round_trip_keeps_containers():
    compiled = compile_schedule(STARTER)
    again = compile_schedule(render_schedule(compiled))
    assert again["ok"] is True
    assert [step["use"] for step in again["steps"]] == ["backup", "workflow.wf-sprint-checkpoint-4b4cb322-d9c08689"]
    assert again["steps"][0]["container"] == "Night"


def test_device_id_recognises_the_three_home_machines():
    assert device_id("MacBook.local") == "macbook"
    assert device_id("Freddys-iMac.local") == "imac"
    assert device_id("dell-mint") == "dell-mint"
    assert device_id("cmmint") == "dell-mint"
    assert device_id("wonderland") == "macbook"
    assert device_id("agentdigital") == "imac"
    assert device_id("everland") == "dell-mint"
    assert device_id("forge") == "dell-mint"


def test_macs_talk_to_everland_and_not_to_each_other():
    from app.services.schedule_block import peer_allowed

    assert peer_allowed("macbook", {"host": "cmmint", "role": "drone"})
    assert peer_allowed("imac", {"host": "dell-mint", "role": "drone"})
    assert peer_allowed("macbook", {"host": "everland", "role": "laptop"})
    assert peer_allowed("imac", {"host": "everland.tailc7bdeb.ts.net", "role": "laptop"})
    assert not peer_allowed("macbook", {"host": "Freddys-iMac.local", "role": "laptop"})
    assert not peer_allowed("macbook", {"host": "agentdigital", "role": "laptop"})
    assert not peer_allowed("imac", {"host": "MacBook.local", "role": "laptop"})
    assert not peer_allowed("imac", {"host": "wonderland", "role": "laptop"})
    assert peer_allowed("dell-mint", {"host": "MacBook.local", "role": "laptop"})
    assert peer_allowed("dell-mint", {"host": "wonderland", "role": "laptop"})
    assert peer_allowed("dell-mint", {"host": "Freddys-iMac.local", "role": "laptop"})
    assert peer_allowed("dell-mint", {"host": "agentdigital", "role": "laptop"})
    assert not peer_allowed("dell-mint", {"host": "cmmint", "role": "drone"})
    assert not peer_allowed("dell-mint", {"host": "everland", "role": "laptop"})
