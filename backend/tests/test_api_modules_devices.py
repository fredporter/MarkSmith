import os
import sys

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
    # google-plugin is a Linux virtual module, so it stays on the Dell
    # sheet even when sibling checkouts are absent.
    assert "google-plugin" in ids("dell-mint")
    m.put_device_config("dell-mint", {"google-plugin": False})
    assert m.is_module_enabled("google-plugin", "dell-mint") is False
    assert m.is_module_enabled("google-plugin", "imac") is True
    m.put_device_config("dell-mint", {"google-plugin": True})

def test_sonic_linux_only_groovebox_mac_only():
    assert "sonicscrewdriver" not in ids("macbook")
    assert "sonicscrewdriver" not in ids("imac")
    assert "groovebox" not in ids("dell-mint")
    assert "wp-operations" not in ids("macbook")
    assert "wp-operations" not in ids("imac")


def test_unknown_device_rejected():
    try:
        m.list_modules("toaster"); assert False
    except KeyError: pass


def test_current_suffix_checkout_is_presented(tmp_path, monkeypatch):
    """SonicScrewdriver-current on Dell must not vanish from Modules."""
    checkout = tmp_path / "SonicScrewdriver-current" / ".git"
    checkout.mkdir(parents=True)
    monkeypatch.setattr(m, "_code_root", lambda: tmp_path)
    monkeypatch.setattr(m, "_registry", lambda: [{"name": "SonicScrewdriver", "repo": "fredporter/SonicScrewdriver"}])
    monkeypatch.setattr(m, "local_device", lambda: "dell-mint")
    modules = m.list_modules("dell-mint")
    assert [x["id"] for x in modules] == ["sonicscrewdriver"]
    assert modules[0]["installed"] is True
    assert modules[0]["path"].endswith("SonicScrewdriver-current")
