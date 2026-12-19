"""Binder-bundled dashboard reads config + operating files inside the binder."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.flow import binder_dashboard, binder_engine


@pytest.fixture()
def vault(tmp_path, monkeypatch):
    monkeypatch.setattr(binder_engine, "VAULT_ROOT", tmp_path)
    monkeypatch.setattr(binder_engine, "BINDERS_ROOT", tmp_path / "Binders")
    return tmp_path


def _make_binder(vault: Path, binder_id: str = "fst", dashboard=None) -> Path:
    bdir = vault / binder_id
    (bdir / "docs").mkdir(parents=True)
    meta = {"id": binder_id, "title": "Fitzroy St Theatre", "state": "ingesting"}
    if dashboard is not None:
        meta["dashboard"] = dashboard
    (bdir / "binder.json").write_text(json.dumps(meta), encoding="utf-8")
    (bdir / "TASKS.md").write_text(
        "# Tasks\n- [ ] **Fred · First** [link](https://example.com)\n- [ ] Second\n- [x] Done\n",
        encoding="utf-8",
    )
    (bdir / "CONTACTS.md").write_text(
        "| Contact | Email |\n| --- | --- |\n| David | d@example.com |\n| Dan | dan@example.com |\n",
        encoding="utf-8",
    )
    (bdir / "docs" / "fst-forecast.md").write_text(
        '---\ntitle: "Seven-Day Forecast"\n---\n# Forecast\n', encoding="utf-8"
    )
    return bdir


def test_dashboard_bundled_config(vault):
    _make_binder(vault, dashboard={
        "enabled": True,
        "title": "FST dashboard",
        "shows": [{"name": "Grindr The Opera", "detail": "Melbourne from 22 Jan"}],
        "widgets": ["shows", "tasks", "bogus"],
    })
    data = binder_dashboard.get_binder_dashboard("fst")
    assert data["enabled"] is True and data["bundled"] is True
    assert data["title"] == "FST dashboard"
    assert data["widgets"] == ["shows", "tasks"]
    assert data["shows"][0]["name"] == "Grindr The Opera"
    assert data["tasks"] == {"open": 2, "done": 1, "next": ["Fred · First link", "Second"]}
    assert data["contacts"]["count"] == 2
    assert data["documents"]["count"] == 1
    assert data["forecast"]["latest"]["title"] == "Seven-Day Forecast"


def test_dashboard_defaults_and_opt_out(vault):
    _make_binder(vault)
    assert binder_dashboard.get_binder_dashboard("fst")["enabled"] is True
    _make_binder(vault, "baby-shark-live", dashboard={"enabled": False})
    data = binder_dashboard.get_binder_dashboard("baby-shark-live")
    assert data["enabled"] is False and data["bundled"] is True


def test_dashboard_missing_binder(vault):
    with pytest.raises(FileNotFoundError):
        binder_dashboard.get_binder_dashboard("nope")
