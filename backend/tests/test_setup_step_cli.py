"""Setup step CLI talks to localhost and never prints secret values."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "setup_step", ROOT / "scripts" / "setup_step.py")
cli = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(cli)


def test_cli_runs_action_and_does_not_print_values(monkeypatch, capsys):
    calls = []

    def fake_request(method, path, payload=None, timeout=180):
        calls.append((method, path, payload))
        if method == "GET":
            return {"outstanding": [{
                "id": "home-ssh-mesh",
                "steps": [{
                    "label": "Authorize home-network SSH on this device",
                    "kind": "secret",
                    "namespace": "snackbar/marksmith/ssh/home-authorized",
                    "action": "authorize-home-ssh",
                    "command": "python3 setup_step.py",
                }],
            }]}
        return {"ok": True, "detail": "Home SSH authorized on this device."}

    monkeypatch.setattr(cli, "request_json", fake_request)
    assert cli.run_step(
        "home-ssh-mesh", "snackbar/marksmith/ssh/home-authorized") == 0
    out = capsys.readouterr().out
    assert "Home SSH authorized" in out
    assert "BEGIN" not in out
    assert calls[-1][1].endswith("/action")
    assert calls[-1][2] == {"action": "authorize-home-ssh"}


def test_cli_secret_prompt_is_hidden_and_not_echoed(monkeypatch, capsys):
    posted = {}

    def fake_request(method, path, payload=None, timeout=180):
        if method == "GET":
            return {"outstanding": [{
                "id": "home-network-secrets",
                "steps": [{
                    "label": "Store the SnackMachine bridge token on this device",
                    "kind": "secret",
                    "namespace": "snackbar/snackbar/bridge/token",
                }],
            }]}
        posted.update(payload or {})
        return {"ok": True, "stored": "snackbar/snackbar/bridge/token"}

    monkeypatch.setattr(cli, "request_json", fake_request)
    monkeypatch.setattr(cli.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(cli.getpass, "getpass", lambda prompt: "hidden-token-value")
    assert cli.run_step(
        "home-network-secrets", "snackbar/snackbar/bridge/token") == 0
    captured = capsys.readouterr()
    assert posted["value"] == "hidden-token-value"
    assert "hidden-token-value" not in captured.out
    assert "hidden-token-value" not in captured.err


def test_cli_refuses_piped_secret(monkeypatch):
    def fake_request(method, path, payload=None, timeout=180):
        return {"outstanding": [{
            "id": "home-network-secrets",
            "steps": [{
                "label": "Store the GitHub token",
                "kind": "secret",
                "namespace": "snackbar/marksmith/github/token",
            }],
        }]}

    monkeypatch.setattr(cli, "request_json", fake_request)
    monkeypatch.setattr(cli.sys.stdin, "isatty", lambda: False)
    with pytest.raises(RuntimeError, match="hidden prompt"):
        cli.run_step("home-network-secrets", "snackbar/marksmith/github/token")


def test_cli_github_token_falls_back_to_hidden_prompt(monkeypatch, capsys):
    posted = {}

    def fake_request(method, path, payload=None, timeout=180):
        if method == "GET":
            return {"outstanding": [{
                "id": "home-network-secrets",
                "steps": [{
                    "label": "Store the GitHub token in this device's Secret Store",
                    "kind": "secret",
                    "namespace": "snackbar/marksmith/github/token",
                    "action": "store-github-token",
                    "secretFallback": True,
                }],
            }]}
        if path.endswith("/action"):
            raise RuntimeError("Paste the token into this Setup step.")
        posted.update(payload or {})
        return {"ok": True, "stored": "snackbar/marksmith/github/token"}

    monkeypatch.setattr(cli, "request_json", fake_request)
    monkeypatch.setattr(cli.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(cli.getpass, "getpass", lambda prompt: "hidden-github-token")
    assert cli.run_step(
        "home-network-secrets", "snackbar/marksmith/github/token") == 0
    captured = capsys.readouterr()
    assert posted["value"] == "hidden-github-token"
    assert "hidden-github-token" not in captured.out
    assert "hidden-github-token" not in captured.err


def test_cli_already_complete(monkeypatch, capsys):
    monkeypatch.setattr(
        cli, "request_json",
        lambda *a, **k: {"outstanding": []})
    assert cli.run_step("home-ssh-mesh", "snackbar/marksmith/ssh/home-authorized") == 0
    assert "Already complete" in capsys.readouterr().out
