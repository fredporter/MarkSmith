from __future__ import annotations

import sys
import types
from pathlib import Path

import pytest

from app.api import feedmachine_adapter as adapter


@pytest.fixture
def fake_feedmachine(monkeypatch):
    calls = {}
    host_mod = types.ModuleType('feedmachine.host')

    class FeedMachineHost:
        def __init__(self, **kwargs):
            self.__dict__.update(kwargs)
            calls['host_kwargs'] = kwargs

    host_mod.FeedMachineHost = FeedMachineHost
    host_mod.FeedmachineHost = FeedMachineHost  # legacy adapter import
    routes_mod = types.ModuleType('feedmachine.routes')

    def register_routes(app, host):
        calls['register'] = (app, host)

    async def run_due_interest_digests(host, **kwargs):
        calls['run_due'] = (host, kwargs)
        return [{'owner': 'fred', 'state': 'ran'}]

    routes_mod.register_routes = register_routes
    routes_mod.run_due_interest_digests = run_due_interest_digests
    package = types.ModuleType('feedmachine')
    package.__path__ = []
    monkeypatch.setitem(sys.modules, 'feedmachine', package)
    monkeypatch.setitem(sys.modules, 'feedmachine.host', host_mod)
    monkeypatch.setitem(sys.modules, 'feedmachine.routes', routes_mod)
    monkeypatch.setattr(adapter, '_feedmachine', None)
    monkeypatch.setattr(adapter, '_host', None)
    return calls


def test_build_host_supplies_marksmith_paths_and_callbacks(fake_feedmachine):
    host = adapter.build_host()
    kwargs = fake_feedmachine['host_kwargs']
    assert host.dispatch_root == adapter.settings.vault_root / 'Memory' / 'Activity' / 'Transport'
    assert host.token_index_path == adapter.settings.data_dir / 'dispatch_tokens.json'
    assert host.catalog_path == adapter.settings.public_vault_root / 'global-knowledge' / 'elements' / 'catalog.json'
    for name in [
        'ingest_activity', 'promote_activity_to_task', 'link_task_activity',
        'find_element_asset', 'generated_asset_path', 'compile_prose_email',
        'calc_display_capability', 'calc_storage_capacity', 'motif_presets',
        'generate_bob', 'profile_owner', 'interest_store_factory',
        'binder_exists', 'research_queue', 'profile_ids', 'assert_writable',
    ]:
        assert callable(kwargs[name]), name
    assert len(kwargs['write_denied_exceptions']) == 1


def test_register_routes_delegates_to_feedmachine(fake_feedmachine, monkeypatch):
    monkeypatch.setattr(adapter, "is_feedmachine_host", lambda: True)
    app = object()
    adapter.register_feedmachine_routes(app)
    registered_app, host = fake_feedmachine['register']
    assert registered_app is app
    assert host is adapter.build_host()


@pytest.mark.asyncio
async def test_run_due_wrapper_delegates_with_host(fake_feedmachine):
    result = await adapter.run_due_interest_digests(profile_ids=['fred'])
    assert result == [{'owner': 'fred', 'state': 'ran'}]
    host, kwargs = fake_feedmachine['run_due']
    assert host is adapter.build_host()
    assert kwargs == {'profile_ids': ['fred']}
