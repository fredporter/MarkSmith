from __future__ import annotations

import json
from urllib.parse import parse_qs, urlparse

import pytest
from snackbar.connections.apple import AppleAdapter


def test_apple_uses_declared_calendar_dictionary_and_bounded_runner():
    scripts = []

    def runner(script):
        scripts.append(script)
        return []

    adapter = AppleAdapter(runner)
    adapter.discover({"config": {"collections": {"calendar": {}}}})
    adapter.pull({}, "calendar", {"lists": ["cal-1"]})
    assert "calendarIdentifier()" in scripts[0]
    assert "stampDate()" in scripts[1]
    assert "1000" in scripts[1]


def test_apple_rejects_lossy_multi_colour_mail_write():
    adapter = AppleAdapter(lambda _: pytest.fail("No native execution expected"))
    with pytest.raises(ValueError, match="one colour"):
        adapter.push(
            {},
            "mail",
            {"target": "inbox"},
            {"id": "a" * 32, "data": {"flags": ["red", "blue"]}},
            {"remote": "mail:1", "version": ""},
        )


def test_apple_read_strips_own_sync_marker_without_exposing_it_as_content():
    adapter = AppleAdapter(
        lambda _: [
            {
                "id": "1",
                "data": {"title": "Note", "body": "Note\nBody\n\nuCore record: " + "a" * 32},
            }
        ]
    )
    assert adapter.pull({}, "notes", {"lists": ["folder"]})[0]["data"]["body"] == "Body"










def test_capabilities_do_not_claim_readiness_or_mail_creation():
    from snackbar.connections.providers import provider_capabilities
    google = provider_capabilities("google", host_platform="Linux")
    assert google["adapter_available"] is False
    assert google["readiness"] == "unsupported_provider"
    apple = provider_capabilities("apple", host_platform="Linux")
    assert not apple["adapter_available"]
    assert all(not item["read"] and not item["update"] for item in apple["collections"].values())
    assert provider_capabilities("linux", host_platform="Linux")["collections"] == {}


def test_capability_matrix_matches_adapter_declarations():
    """The record must not drift from the write maps the adapters actually export."""
    from snackbar.connections.apple import AppleAdapter
    from snackbar.connections.capabilities import COLLECTIONS, WRITABLE

    for provider, adapter in (("apple", AppleAdapter),):
        assert adapter.writable == WRITABLE[provider]
        supported = {
            kind for kind, entry in COLLECTIONS[provider].items() if entry["supported"]
        }
        assert set(adapter.writable) == supported
        for kind, entry in COLLECTIONS[provider].items():
            if entry["supported"]:
                assert WRITABLE[provider][kind] == frozenset(entry["writable_fields"])
                if entry["operations"]["create"] or entry["operations"]["update"]:
                    assert entry["writable_fields"]
                else:
                    assert entry["writable_fields"] == ()
            else:
                assert kind not in WRITABLE[provider]


def test_every_collection_records_identity_operations_and_a_limitation():
    from snackbar.connections.capabilities import COLLECTIONS, OPERATIONS, PROVIDERS

    assert set(COLLECTIONS) == set(PROVIDERS)
    for provider, collections in COLLECTIONS.items():
        assert collections
        for kind, entry in collections.items():
            assert entry["native_identity"], (provider, kind)
            assert set(entry["operations"]) == set(OPERATIONS), (provider, kind)
            assert entry["limitations"], (provider, kind)
            for name in ("create", "update", "delete"):
                if entry["operations"][name]:
                    assert entry["writable_fields"], (provider, kind, name)




def test_recorded_preconditions_match_the_adapter_push_guards():
    """Every refusal an adapter makes before a write is recorded, not discovered later."""
    from snackbar.connections.capabilities import COLLECTIONS

    apple = COLLECTIONS["apple"]
    assert "explicit Contacts group" in " ".join(apple["contacts"]["preconditions"])
    assert "plain notes" in " ".join(apple["notes"]["preconditions"])
    apple_mail = " ".join(apple["mail"]["preconditions"])
    assert "one colour flag" in apple_mail
    assert "new message is never created" in apple_mail
    assert "not mailbox-unique" in apple["mail"]["native_identity"]
    assert "Start and end are required" in " ".join(apple["calendar"]["preconditions"])
    assert "Inbox only" in apple["mail"]["limitations"]


def test_platform_availability_is_recorded_per_collection():
    from snackbar.connections.capabilities import provider_capabilities

    linux = provider_capabilities("apple", host_platform="Linux")
    assert linux["adapter_available"] is False
    assert linux["readiness"] == "unsupported_platform"
    assert linux["requires"] == "macos_automation_permission"
    for item in linux["collections"].values():
        assert item["available"] is False
        assert item["state"] == "unavailable"
        assert item["writable_fields"] == []
        assert not any(
            item[name] for name in ("discover", "read", "create", "update", "delete")
        )

    darwin = provider_capabilities("apple", host_platform="Darwin")
    assert darwin["readiness"] == "requires_connection_and_permissions"
    assert darwin["collections"]["mail"]["create"] is False
    assert darwin["collections"]["mail"]["update"] is True
    assert darwin["account_identity"] == "host_local_account_not_recorded"
    assert provider_capabilities("google", host_platform="Windows")["adapter_available"] is False
    unknown = provider_capabilities("linux", host_platform="Linux")
    assert unknown["readiness"] == "unsupported_provider"
    assert unknown["account_identity"] == ""


def test_read_only_is_derived_from_declared_writes():
    from snackbar.connections.capabilities import (
        COLLECTIONS,
        _collection,
        provider_capabilities,
    )

    mail = provider_capabilities("apple", host_platform="Darwin")["collections"]["mail"]
    assert mail["state"] == "read-write"
    assert mail["read_only"] is False

    read_only_entry = {
        **COLLECTIONS["apple"]["mail"],
        "operations": {
            "discover": True,
            "read": True,
            "create": False,
            "update": False,
            "delete": False,
        },
    }
    derived = _collection(read_only_entry, available=True)
    assert derived["read_only"] is True
    assert derived["state"] == "read-only"
    assert derived["read"] is True
    assert derived["create"] is False


def test_account_selection_is_recorded_as_explicit():
    from snackbar.connections.capabilities import ACCOUNT_SELECTION, render_matrix

    assert ACCOUNT_SELECTION["policy"] == "explicit"
    assert "No account is selected automatically" in ACCOUNT_SELECTION["statement"]
    assert "display label" in ACCOUNT_SELECTION["caveat"]
    assert "Account selection: `explicit`." in render_matrix()


def test_recorded_capability_document_matches_the_contract():
    import importlib.util
    from pathlib import Path

    module_path = (
        Path(__file__).resolve().parents[2] / "scripts" / "check_connection_capability_matrix.py"
    )
    spec = importlib.util.spec_from_file_location(
        "check_connection_capability_matrix", module_path
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.check() == 0




