from app.api import modules_api as modules
from app.api.ollama_settings_api import chip_generation, eligible, ollama_status


def test_m4_plus_mac_only():
    assert eligible("Darwin", "Apple M4") and eligible("Darwin", "Apple M4 Pro")
    assert eligible("Darwin", "Apple M5 Max")
    assert not eligible("Darwin", "Apple M3") and not eligible("Darwin", "Intel")
    assert not eligible("Linux", "Apple M4")
    assert chip_generation("Apple M4") == 4

def test_status_honest_on_ineligible(monkeypatch):
    import app.api.ollama_settings_api as api
    monkeypatch.setattr(api._platform, "system", lambda: "Linux")
    status = ollama_status()
    assert status["eligible"] is False and status["online"] is False
    assert status["models"] == [] and "M4+" in status["reason"]

def test_module_gate_m4_capability():
    assert "apple-m4-plus" in modules.DEVICES["agentdigital"]["capabilities"]
    assert "apple-m4-plus" not in modules.DEVICES["wonderland"]["capabilities"]
    assert "ollama-addon" in {m["id"] for m in modules.list_modules("agentdigital")}
    assert "ollama-addon" not in {m["id"] for m in modules.list_modules("wonderland")}
    assert "ollama-addon" not in {m["id"] for m in modules.list_modules("everland")}
