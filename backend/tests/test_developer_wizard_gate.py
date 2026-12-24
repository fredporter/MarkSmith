"""Developer gate: routes register in Dev mode, requests need Wizard name+role."""

import pytest
from aiohttp import web

from app.api import developer_api
from app.api.developer_api import dev_mode_enabled, register_developer_routes, wizard_dev_enabled

EXPECTED = {
    ("GET", "/api/developer/repos"),
    ("GET", "/api/developer/repos/{repo_name}/files"),
    ("GET", "/api/developer/repos/{repo_name}/file-preview"),
    ("GET", "/api/developer/repos/{repo_name}/diagnostics"),
    ("GET", "/api/developer/repos/{repo_name}/diff"),
    ("GET", "/api/developer/repos/{repo_name}/diffs"),
    ("GET", "/api/developer/repos/{repo_name}/review"),
    ("GET", "/api/developer/repos/{repo_name}/status"),
    ("GET", "/api/developer/repos/{repo_name}/search"),
    ("GET", "/api/developer/repos/{repo_name}/github"),
    ("GET", "/api/developer/status"),
    ("GET", "/api/developer/conversations"),
    ("GET", "/api/developer/conversations/{conversation_id}"),
    ("GET", "/api/developer/operations/capabilities"),
    ("GET", "/api/developer/operations"),
    ("GET", "/api/developer/operations/{operation_id}"),
    ("POST", "/api/developer/operations/{operation_id}/cancel"),
    ("GET", "/api/developer/repos/{repo_name}/actions"),
    ("GET", "/api/developer/command-runs"),
    ("GET", "/api/developer/command-runs/{run_id}"),
    ("POST", "/api/developer/command-runs/{run_id}/cancel"),
}


def _routes(app):
    return {
        (route.method, route.resource.canonical)
        for route in app.router.routes()
        if route.resource is not None and route.method != "HEAD"
    }


@pytest.mark.parametrize("value", ["1", "true", "YES", "on"])
def test_dev_mode_on_registers_all_developer_routes(monkeypatch, value):
    monkeypatch.setenv("MARKSMITH_DEV_MODE", value)
    assert dev_mode_enabled() is True
    app = web.Application()
    assert register_developer_routes(app) is True
    assert _routes(app) == EXPECTED


@pytest.mark.parametrize("value", ["0", "false", "no", "off", ""])
def test_dev_mode_off_registers_nothing(monkeypatch, value):
    monkeypatch.setenv("MARKSMITH_DEV_MODE", value)
    assert dev_mode_enabled() is False
    assert wizard_dev_enabled() is False
    app = web.Application()
    assert register_developer_routes(app) is False
    assert _routes(app) == set()


def test_default_dev_mode_on_but_gate_needs_wizard(monkeypatch):
    monkeypatch.delenv("MARKSMITH_DEV_MODE", raising=False)
    assert dev_mode_enabled() is True
    # Gate also needs active profile name Wizard + role wizard.
    import app.services.execution_authority as ea
    monkeypatch.setattr(ea, "active_identity", lambda: {
        "active_profile_id": "default",
        "active_profile": {"name": "Fred", "role": "wizard"}})
    assert wizard_dev_enabled() is False
    monkeypatch.setattr(ea, "active_identity", lambda: {
        "active_profile_id": "default",
        "active_profile": {"name": "Wizard", "role": "wizard"}})
    assert wizard_dev_enabled() is True
