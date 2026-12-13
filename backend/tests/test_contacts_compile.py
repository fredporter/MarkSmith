"""uContact Phase A dry-run compile: classification, rendering, duplicates, reports."""
from __future__ import annotations

import hashlib
import json

from app.services import contacts_compile as compile_service
from app.services.vault_file_discovery import parse_frontmatter

ALICE = {
    "contact_id": "a" * 32,
    "apple_id": "APPLE-ALICE",
    "title": "Alice Example",
    "company": "Acme",
    "jobtitle": "Engineer",
    "note": "met at work\nsecond line",
    "emails": ["alice@example.com"],
    "phones": ["0400 111 222"],
    "groups": ["Friends"],
    "vip": True,
}
BOB = {
    "contact_id": "b" * 32,
    "apple_id": "APPLE-BOB",
    "title": "Bob Sample",
    "company": "",
    "jobtitle": "",
    "note": "",
    "emails": ["bob@example.com"],
    "phones": ["0400 333 444"],
    "groups": [],
    "vip": False,
}


def _record(contact_id="c" * 32, apple_id="X", **data):
    base = {
        "contact_id": contact_id,
        "apple_id": apple_id,
        "title": "Some Person",
        "company": "",
        "jobtitle": "",
        "note": "",
        "emails": [],
        "phones": [],
        "groups": [],
        "vip": False,
    }
    base.update(data)
    return base


# --- Classification ----------------------------------------------------------


def test_person_with_company_and_personal_email_stays_a_person():
    assert compile_service.classify(ALICE) == {"disposition": "person", "reason": None}


def test_company_only_when_title_equals_company_or_title_missing():
    assert compile_service.classify(_record(title="Acme", company="Acme"))["reason"] == "company-only"
    assert compile_service.classify(_record(title="", company="Acme"))["reason"] == "company-only"


def test_no_person_name_when_title_and_company_missing():
    verdict = compile_service.classify(_record(title="  ", company=""))
    assert verdict == {"disposition": "non-human", "reason": "no-person-name"}


def test_generic_mailbox_by_name_and_by_email_local_part():
    assert compile_service.classify(_record(title="Sales"))["reason"] == "generic-mailbox"
    assert compile_service.classify(_record(emails=["info@acme.example"]))["reason"] == "generic-mailbox"
    assert compile_service.classify(_record(emails=["bookings@venue.example"]))["reason"] == "generic-mailbox"
    assert compile_service.classify(_record(emails=["alice@acme.example"]))["disposition"] == "person"


def test_org_suffix_in_title_is_non_human():
    assert compile_service.classify(_record(title="Acme Ltd"))["reason"] == "org-suffix"
    assert compile_service.classify(_record(title="Widget Inc."))["reason"] == "org-suffix"
    assert compile_service.classify(_record(title="Real Person"))["disposition"] == "person"


def test_non_human_checked_before_channel():
    # No channel at all, but the identity reason wins (never person-no-channel).
    verdict = compile_service.classify(_record(title="Acme", company="Acme"))
    assert verdict["disposition"] == "non-human"


def test_channel_validity_mirrors_dedupe_thresholds():
    assert compile_service.channel_kind(_record(emails=["a@b.example"], phones=[])) == "email-only"
    assert compile_service.channel_kind(_record(phones=["0400 111 222"])) == "phone-only"
    assert compile_service.channel_kind(_record(emails=["a@b.example"], phones=["0400 111 222"])) == "both"
    # Short phone (< 7 digits) and malformed email are not a channel.
    assert compile_service.channel_kind(_record(emails=["not-an-email"], phones=["123"])) == "none"
    assert compile_service.channel_kind(_record(phones=["123456"])) == "none"
    assert compile_service.channel_kind(_record(phones=["1234567"])) == "phone-only"


# --- Renderer + path planner --------------------------------------------------- 


def test_render_is_deterministic_and_round_trips_through_frontmatter_parser():
    first = compile_service.render_contact(ALICE)
    assert first == compile_service.render_contact(ALICE)
    frontmatter = parse_frontmatter(first)
    assert frontmatter["schema"] == "ucore.contact/1"
    assert frontmatter["contact_id"] == ALICE["contact_id"]
    assert frontmatter["apple_id"] == ALICE["apple_id"]
    assert frontmatter["title"] == "Alice Example"
    assert frontmatter["company"] == "Acme"
    assert frontmatter["emails"] == ["alice@example.com"]
    assert frontmatter["phones"] == ["0400 111 222"]
    assert frontmatter["groups"] == ["Friends"]
    assert frontmatter["vip"] is True
    assert "# Alice Example" in first
    assert "met at work\nsecond line" in first  # note verbatim


def test_vip_only_present_when_true():
    assert "vip:" not in compile_service.render_contact(BOB)
    assert parse_frontmatter(compile_service.render_contact(BOB))["title"] == "Bob Sample"


def test_render_carries_no_timestamps_or_run_ids():
    rendered = compile_service.render_contact(ALICE)
    assert "202" not in rendered  # no year stamps from a run clock
    assert "T0" not in rendered and "run" not in rendered.casefold().split("groups")[0]


def test_same_name_records_get_distinct_paths_and_paths_are_stable_under_shuffle():
    twin_a = _record(contact_id="1" * 32, apple_id="APPLE-1", title="Sam Smith", emails=["sam@a.example"])
    twin_b = _record(contact_id="2" * 32, apple_id="APPLE-2", title="Sam Smith", emails=["sam@b.example"])
    assert compile_service.proposed_path(twin_a) != compile_service.proposed_path(twin_b)
    assert compile_service.proposed_path(twin_a).startswith("sam-smith--")
    plan = compile_service.plan_paths([twin_b, twin_a])
    assert [item["path"] for item in plan] == sorted(
        [compile_service.proposed_path(twin_a), compile_service.proposed_path(twin_b)]
    )
    assert compile_service.plan_paths([twin_a, twin_b]) == plan


def test_oversized_note_is_flagged_never_truncated():
    big = _record(title="Big Note", note="x" * (compile_service.MAX_FILE_BYTES + 10))
    plan = compile_service.plan_paths([big])
    assert plan[0]["oversized"] is True
    assert plan[0]["bytes"] > compile_service.MAX_FILE_BYTES
    assert "x" * 100 in compile_service.render_contact(big)


def test_slug_folds_diacritics_and_symbols():
    assert compile_service.slugify("José O'Brien!") == "jose-o-brien"
    assert compile_service.slugify("!!!") == "contact"


# --- Duplicates -----------------------------------------------------------------


def test_duplicate_summary_splits_strong_and_weak():
    records = [
        _record(contact_id="1" * 32, apple_id="A1", title="Alice One", emails=["shared@example.com"], phones=["0400 111 222"]),
        _record(contact_id="2" * 32, apple_id="A2", title="Alice Two", emails=["shared@example.com"], phones=[]),
        _record(contact_id="3" * 32, apple_id="A3", title="Carol Three", emails=[], phones=["+61 400 111 222"]),
        _record(contact_id="4" * 32, apple_id="A4", title="Alice One", emails=["unique@example.com"], phones=[]),
    ]
    summary = compile_service.duplicate_summary(records)
    # Apple engine: shared email (A1+A2) and shared >=9-digit phone (A1+A3, +61 form).
    assert summary["apple_clusters"] >= 1
    assert summary["apple_redundant"] >= 1
    assert summary["apple_clusters_skipped_no_apple_id"] == 0
    # Store engine: email/phone are strong; same title alone is weak.
    assert summary["store_strong"] >= 1
    assert summary["store_weak"] >= 1
    assert summary["store_pairs"] == summary["store_strong"] + summary["store_weak"]


def test_duplicate_summary_counts_records_without_apple_id():
    records = [_record(contact_id="9" * 32, apple_id="", title="No Apple", emails=["n@example.com"])]
    summary = compile_service.duplicate_summary(records)
    assert summary["apple_clusters"] == 0
    assert summary["apple_clusters_skipped_no_apple_id"] == 1


# --- Partition + report ---------------------------------------------------------


def _fixture_records():
    return [
        ALICE,
        BOB,
        _record(contact_id="3" * 32, apple_id="APPLE-CO", title="Acme", company="Acme", emails=["info@acme.example"]),
        _record(contact_id="4" * 32, apple_id="APPLE-NO", title="No Channel", emails=[], phones=[]),
        _record(contact_id="5" * 32, apple_id="APPLE-GEN", title="General Shop", emails=["sales@shop.example"]),
        _record(contact_id="6" * 32, apple_id="", title="Missing Apple", emails=["m@example.com"]),
    ]


def test_partition_reconciles_and_flags_no_channel_persons():
    split = compile_service.partition(_fixture_records())
    assert len(split["persons"]) + len(split["non_human"]) == 6
    no_channel = [r for r in split["persons"] if r["channel"] == "none"]
    assert [r["title"] for r in no_channel] == ["No Channel"]
    # The generic-mailbox org never becomes a person-no-channel.
    assert all(r["title"] != "General Shop" for r in split["persons"])


def test_build_report_counts_examples_and_layout():
    report = compile_service.build_report(_fixture_records(), profile="tester", examples=2)
    counts = report["counts"]
    assert report["schema"] == "ucore.contacts.compile/1"
    assert counts["input"] == 6
    assert counts["persons"] + counts["non_human"] == 6
    assert counts["persons"] == 4  # Alice, Bob, No Channel, Missing Apple
    assert counts["person_no_channel"] == 1
    assert counts["non_human_by_reason"]["company-only"] == 1
    assert counts["non_human_by_reason"]["generic-mailbox"] == 1
    assert counts["missing_apple_id"] == 1
    assert counts["path_collisions"] == 0
    assert counts["oversized_notes"] == 0
    assert report["proposed_layout"]["files"] == counts["persons"]
    assert len(report["proposed_files"]) == counts["persons"]
    assert report["input_sha256"] == compile_service.input_sha256(_fixture_records())
    # Examples are capped per bucket.
    for bucket in report["examples"].values():
        assert len(bucket) <= 2
    assert report["examples"]["non_human_company-only"][0]["title"] == "Acme"
    assert report["examples"]["person_no_channel"][0]["title"] == "No Channel"


def test_input_hash_is_order_independent():
    records = _fixture_records()
    assert compile_service.input_sha256(records) == compile_service.input_sha256(list(reversed(records)))
    assert hashlib.sha256(compile_service.canonical_records_blob(records)).hexdigest() == compile_service.input_sha256(records)


def test_normalised_reports_diff_empty_across_runs():
    records = _fixture_records()
    first = compile_service.build_report(records, run_id="run-1", generated_at="t1")
    second = compile_service.build_report(list(reversed(records)), run_id="run-2", generated_at="t2")
    assert compile_service.normalised(first) == compile_service.normalised(second)


def test_redaction_masks_emails_phones_and_names():
    example = _fixture_records()[0]
    redacted = compile_service.redact_example(compile_service._example(example))
    assert redacted["emails"] == ["a***@example.com"]
    assert redacted["phones"] == ["***22"]
    assert "***" in redacted["title"] and "Alice" not in redacted["title"]
    assert redacted["company"] == "***"


# --- Store fixtures + dry-run entry point ----------------------------------------


def _seed_store(tmp_path, monkeypatch):
    from app.services.connections.store import CollectionStore

    store = CollectionStore(tmp_path / "collection.sqlite3")
    connection = store.configure(
        "tester",
        "apple",
        {
            "enabled": True,
            "collections": {
                "contacts": {"lists": ["all"], "direction": "pull", "target": "all"}
            },
        },
    )
    monkeypatch.setattr("app.services.connections.store.CollectionStore", lambda: store)
    monkeypatch.setattr("app.services.contacts_compile._store", lambda: store)
    return store, connection


def test_load_store_records_joins_apple_ids_via_replicas(tmp_path, monkeypatch):
    store, connection = _seed_store(tmp_path, monkeypatch)
    alice = store.save("tester", "contacts", {
        "title": "Alice Example", "company": "Acme", "jobtitle": "Engineer",
        "body": "met at work", "emails": ["alice@example.com"],
        "phones": ["0400 111 222"], "groups": ["Friends"], "vip": True,
    })
    store.acknowledge(connection["id"], "contacts:APPLE-1", alice["id"], alice["data"], "v1")
    orphan = store.save("tester", "contacts", {"title": "Orphan", "emails": ["o@example.com"], "phones": [], "body": "", "company": "", "jobtitle": "", "groups": [], "vip": False})

    canonical, raw, mapping = compile_service.load_store_records("tester")
    by_title = {record["title"]: record for record in canonical}
    assert by_title["Alice Example"]["apple_id"] == "APPLE-1"
    assert by_title["Alice Example"]["note"] == "met at work"
    assert by_title["Alice Example"]["vip"] is True
    assert by_title["Orphan"]["apple_id"] == ""
    assert mapping[alice["id"]] == "APPLE-1"
    assert orphan["id"] in {record["id"] for record in raw}


def test_dry_run_writes_only_a_report_outside_the_vault(tmp_path, monkeypatch):
    store, connection = _seed_store(tmp_path, monkeypatch)
    alice = store.save("tester", "contacts", {
        "title": "Alice Example", "company": "Acme", "jobtitle": "",
        "body": "", "emails": ["alice@example.com"], "phones": [], "groups": [], "vip": False,
    })
    store.acknowledge(connection["id"], "contacts:APPLE-1", alice["id"], alice["data"], "v1")
    vault_contacts = tmp_path / "Vault" / "Contacts"

    report = compile_service.dry_run(
        profile="tester", report_out=tmp_path / "archive" / "run"
    )
    assert report["counts"] == {
        **report["counts"],
        "input": 1,
        "persons": 1,
        "non_human": 0,
    }
    assert (tmp_path / "archive" / "run" / "report.json").is_file()
    assert (tmp_path / "archive" / "run" / "report.md").is_file()
    assert not vault_contacts.exists()  # Phase A never touches the Vault
    stored = json.loads((tmp_path / "archive" / "run" / "report.json").read_text(encoding="utf-8"))
    assert stored["schema"] == "ucore.contacts.compile/1"
    assert stored["counts"]["persons"] == 1


def test_dry_run_without_report_out_writes_nothing(tmp_path, monkeypatch):
    _seed_store(tmp_path, monkeypatch)
    report = compile_service.dry_run(profile="tester")
    assert report["counts"]["input"] == 0
    assert "report_json" not in report



