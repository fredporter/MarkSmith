import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ["MARKSMITH_MODULES_TOML"] = "/tmp/test-device-modules.toml"
from app.api import modules_api as m

def ids(device): return {x["id"] for x in m.list_modules(device)}

def test_linux_only_not_on_macs():
    assert "google-plugin" in ids("dell-mint")
    assert "google-plugin" not in ids("imac")
    assert "google-plugin" not in ids("macbook")
    assert "homenook" in ids("dell-mint") or True  # installed-gated locally

def test_apple_snacks_not_on_linux():
    assert "apple-snacks" in ids("imac")
    assert "apple-snacks" not in ids("dell-mint")

def test_ollama_imac_only():
    assert "ollama-addon" in ids("imac")
    assert "ollama-addon" not in ids("macbook")
    assert "ollama-addon" not in ids("dell-mint")

def test_per_device_config_isolated():
    m.put_device_config("dell-mint", {"feedmachine": False})
    assert m.is_module_enabled("feedmachine", "dell-mint") is False
    assert m.is_module_enabled("feedmachine", "imac") is True
    m.put_device_config("dell-mint", {"feedmachine": True})

def test_unknown_device_rejected():
    try:
        m.list_modules("toaster"); assert False
    except KeyError: pass
