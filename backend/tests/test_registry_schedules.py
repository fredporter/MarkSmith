from app.api.registry_api import schedules, snacks


def test_schedules_cover_snacks_workflow_developer():
    rows = schedules()
    lanes = {r["lane"] for r in rows}
    assert lanes == {"snack", "workflow", "developer"}
    assert all(r["source"] == "Cronova" for r in rows)

def test_scheduled_snack_is_a_registered_snack_with_time():
    snack_rows = [r for r in schedules() if r["lane"] == "snack"]
    assert snack_rows
    snack_ids = {s["id"] for s in snacks()}
    for row in snack_rows:
        assert row["snack_id"] in snack_ids
        assert row["schedule"].endswith(" daily") and row["time"]

def test_wizard_agents_scheduled_without_invented_time():
    agents = [r for r in schedules() if r["kind"] == "wizard-agent"]
    assert len(agents) == 8
    assert all(r["lane"] == "developer" and r["time"] is None for r in agents)
