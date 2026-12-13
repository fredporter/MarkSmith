"""Compile contact records to Vault markdown — dry run only (Phase A, E2).

Owner: uCore Engineering tooling. Lifecycle: one-shot dry-run compiler from
``scripts/contacts_compile.py``. Not a resident service and not a writer:
Phase A has no write mode at all — there is intentionally no ``--write``
flag, so "zero files in Vault" is structural, not conventional. The actual
writes into ``~/Documents/Vault/Contacts/`` belong to a later, separately
reviewed Phase B card.

The input is the ``CollectionStore`` (``settings.data_dir/connections.sqlite3``):
Apple-imported contacts carry ``contacts:<apple-id>`` replicas plus ``title``,
``body`` (note), ``company``, ``jobtitle``, ``emails``, ``phones`` and
``groups``, which is identity the lossy taxonomy index does not hold. This
module reuses ``contacts_dedupe.group_duplicates`` (Apple clusters) and
``connections.reconcile.duplicate_candidates`` (store strong/weak pairs)
instead of re-inventing either, and never merges anything: duplicate keeper
choices are recorded in the report only.

Classification (exactly one disposition per record):

* ``person`` — has a person name and passes the non-human rules. A person
  with no valid email and no valid phone is still a person, flagged as the
  ``person-no-channel`` sub-bucket (phone validity: >= 7 digits, mirroring
  ``duplicate_candidates``).
* ``non-human`` — reason ``company-only`` (title empty with a company, or
  title identical to company), ``no-person-name``, ``generic-mailbox``
  (name or email local-part is info/sales/support/...), or ``org-suffix``
  (name ends Ltd/Inc/LLC/GmbH/...). Non-human is checked before channel.

Rendered files are deterministic: frontmatter ``ucore.contact/1`` plus H1,
note verbatim and a Contact section, with no timestamps or run ids inside the
file, so a second run proposes no change. Timestamps live only in the report.
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
import uuid
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.core.settings import settings

SCHEMA = "ucore.contacts.compile/1"
CONTACT_SCHEMA = "ucore.contact/1"
ACTOR = "ucontact-compile"
MAX_FILE_BYTES = 1024 * 1024  # Vault guard limit (scripts/vault_git_guard.py).

GENERIC_MAILBOXES = frozenset(
    {
        "info", "sales", "support", "admin", "office", "contact", "hello",
        "enquiries", "enquiry", "inquiries", "inquiry", "bookings", "accounts",
        "reception", "noreply", "no-reply", "help", "service", "team",
        "general", "mail", "email", "post", "main", "frontdesk", "front-desk",
    }
)
ORG_SUFFIX_RE = re.compile(
    r"\b(?:pty\s+ltd|ltd|limited|inc|llc|gmbh|plc|corp|corporation|company|sarl|bv|nv|oy)\.?$",
    re.IGNORECASE,
)
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
NON_HUMAN_REASONS = ("company-only", "no-person-name", "generic-mailbox", "org-suffix")


class ContactsCompileError(RuntimeError):
    """The dry-run compile cannot run as asked."""


def archive_root() -> Path:
    return settings.udos_home / "flow" / "archive"


# --- Normalisation -----------------------------------------------------------


def _texts(values: Any) -> list[str]:
    if not isinstance(values, list):
        return []
    return [str(value) for value in values if str(value).strip()]


def _digits(value: Any) -> str:
    return re.sub(r"\D", "", str(value))


def valid_emails(record: dict[str, Any]) -> list[str]:
    """Email values that count as a channel (syntactically plausible)."""
    return [value for value in _texts(record.get("emails")) if EMAIL_RE.match(value.strip())]


def valid_phones(record: dict[str, Any]) -> list[str]:
    """Phone values that count as a channel (>= 7 digits, as in dedupe)."""
    return [value for value in _texts(record.get("phones")) if len(_digits(value)) >= 7]


def has_channel(record: dict[str, Any]) -> bool:
    return bool(valid_emails(record) or valid_phones(record))


def channel_kind(record: dict[str, Any]) -> str:
    has_email, has_phone = bool(valid_emails(record)), bool(valid_phones(record))
    if has_email and has_phone:
        return "both"
    if has_email:
        return "email-only"
    if has_phone:
        return "phone-only"
    return "none"


def normalize_store_record(record: dict[str, Any], apple_id: str = "") -> dict[str, Any]:
    """One store record -> the canonical compile input shape."""
    data = record.get("data") or {}
    return {
        "contact_id": str(record.get("id") or ""),
        "apple_id": str(apple_id or ""),
        "title": str(data.get("title") or "").strip(),
        "company": str(data.get("company") or "").strip(),
        "jobtitle": str(data.get("jobtitle") or "").strip(),
        "note": str(data.get("body") or ""),
        "emails": _texts(data.get("emails")),
        "phones": _texts(data.get("phones")),
        "groups": _texts(data.get("groups")),
        "vip": bool(data.get("vip")),
    }


def normalize_dump_person(person: dict[str, Any]) -> dict[str, Any]:
    """One ``contacts_dedupe.parse_dump`` person -> the canonical shape."""
    return {
        "contact_id": "",
        "apple_id": str(person.get("id") or ""),
        "title": str(person.get("name") or "").strip(),
        "company": str(person.get("company") or "").strip(),
        "jobtitle": str(person.get("jobtitle") or "").strip(),
        "note": str(person.get("note") or ""),
        "emails": _texts(person.get("emails")),
        "phones": _texts(person.get("phones")),
        "groups": _texts(person.get("groups")),
        "vip": False,
    }


def apple_ids_by_record(records: list[dict[str, Any]], replicas: list[dict[str, Any]]) -> dict[str, str]:
    """Record id -> Apple id, from ``contacts:<apple-id>`` replicas (first wins)."""
    known = {str(record.get("id") or "") for record in records}
    mapping: dict[str, str] = {}
    for replica in replicas:
        remote = str(replica.get("remote") or "")
        record_id = str(replica.get("record") or "")
        if remote.startswith("contacts:") and record_id in known and record_id not in mapping:
            mapping[record_id] = remote[len("contacts:"):]
    return mapping


# --- Classification ----------------------------------------------------------


def _email_local_part(value: str) -> str:
    return value.split("@", 1)[0].strip().casefold() if "@" in value else ""


def classify(record: dict[str, Any]) -> dict[str, Any]:
    """One disposition per record: ``person`` or ``non-human`` (+ ``reason``).

    Non-human is checked before channel. Precedence: no-person-name /
    company-only (identity), then generic-mailbox (name, then email),
    then org-suffix. Company alone never rejects: a titled person with a
    company and a personal email stays a person.
    """
    title = str(record.get("title") or "")
    title_clean = title.strip()
    title_fold = title_clean.casefold()
    company_fold = str(record.get("company") or "").strip().casefold()
    if not title_clean and company_fold:
        return {"disposition": "non-human", "reason": "company-only"}
    if not title_clean:
        return {"disposition": "non-human", "reason": "no-person-name"}
    if company_fold and title_fold == company_fold:
        return {"disposition": "non-human", "reason": "company-only"}
    if title_fold in GENERIC_MAILBOXES:
        return {"disposition": "non-human", "reason": "generic-mailbox"}
    if any(_email_local_part(value) in GENERIC_MAILBOXES for value in valid_emails(record)):
        return {"disposition": "non-human", "reason": "generic-mailbox"}
    if ORG_SUFFIX_RE.search(title_clean):
        return {"disposition": "non-human", "reason": "org-suffix"}
    return {"disposition": "person", "reason": None}


def partition(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Split canonical records into persons / non-human, with channel flags."""
    persons: list[dict[str, Any]] = []
    non_human: list[dict[str, Any]] = []
    for record in records:
        verdict = classify(record)
        enriched = {**record, **verdict, "channel": channel_kind(record)}
        (persons if verdict["disposition"] == "person" else non_human).append(enriched)
    persons.sort(key=_report_sort_key)
    non_human.sort(key=_report_sort_key)
    return {"persons": persons, "non_human": non_human}


def _report_sort_key(record: dict[str, Any]) -> tuple[str, str, str]:
    return (
        str(record.get("title") or "").casefold(),
        str(record.get("apple_id") or ""),
        str(record.get("contact_id") or ""),
    )


def field_coverage(records: list[dict[str, Any]]) -> dict[str, int]:
    """Presence counts per field over the whole input (gaps stated plainly)."""
    return {
        "company": sum(1 for r in records if str(r.get("company") or "").strip()),
        "jobtitle": sum(1 for r in records if str(r.get("jobtitle") or "").strip()),
        "note": sum(1 for r in records if str(r.get("note") or "").strip()),
        "groups": sum(1 for r in records if r.get("groups")),
        "vip": sum(1 for r in records if r.get("vip")),
        "emails": sum(1 for r in records if r.get("emails")),
        "phones": sum(1 for r in records if r.get("phones")),
        "valid_channel": sum(1 for r in records if has_channel(r)),
        "apple_id": sum(1 for r in records if str(r.get("apple_id") or "").strip()),
    }


# --- Renderer + path planner ---------------------------------------------------
# YAML emission is hand-rolled (json.dumps quoting) instead of PyYAML so the
# output is byte-deterministic for any value, while staying parseable by
# vault_file_discovery.parse_frontmatter (yaml.safe_load).


def _yaml_scalar(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return repr(value)
    return json.dumps(str(value or ""), ensure_ascii=False)


def _yaml_field(lines: list[str], key: str, value: Any) -> None:
    if isinstance(value, list):
        if not value:
            lines.append(f"{key}: []")
        else:
            lines.append(f"{key}:")
            lines.extend(f"  - {_yaml_scalar(item)}" for item in value)
    else:
        lines.append(f"{key}: {_yaml_scalar(value)}")


def slugify(name: str) -> str:
    """Readable filename slug: ASCII-folded, hyphenated, never empty."""
    folded = unicodedata.normalize("NFKD", name or "")
    ascii_text = folded.encode("ascii", "ignore").decode("ascii").casefold()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")
    return (slug or "contact")[:60].rstrip("-") or "contact"


def identity_key(record: dict[str, Any]) -> str:
    """Stable identity seed: Apple id, else store record id."""
    return str(record.get("apple_id") or "") or str(record.get("contact_id") or "")


def proposed_path(record: dict[str, Any]) -> str:
    """Flat ``<slug>--<sha256(identity)[:12]>.md``; hash keeps name twins apart."""
    digest = hashlib.sha256(identity_key(record).encode("utf-8")).hexdigest()[:12]
    return f"{slugify(str(record.get('title') or ''))}--{digest}.md"


def render_contact(record: dict[str, Any], *, source: str = "apple") -> str:
    """Deterministic markdown for one person record (no timestamps/run ids)."""
    title = str(record.get("title") or "").strip()
    frontmatter: list[tuple[str, Any]] = [
        ("schema", CONTACT_SCHEMA),
        ("contact_id", str(record.get("contact_id") or "")),
        ("apple_id", str(record.get("apple_id") or "")),
        ("title", title),
        ("company", str(record.get("company") or "")),
        ("jobtitle", str(record.get("jobtitle") or "")),
        ("emails", _texts(record.get("emails"))),
        ("phones", _texts(record.get("phones"))),
        ("groups", _texts(record.get("groups"))),
    ]
    if record.get("vip"):
        frontmatter.append(("vip", True))
    frontmatter.append(("source", source))
    lines = ["---"]
    for key, value in frontmatter:
        _yaml_field(lines, key, value)
    lines.append("---")
    lines.append("")
    lines.append(f"# {title}")
    lines.append("")
    note = str(record.get("note") or "")
    if note:
        lines.append(note.rstrip("\n"))
        lines.append("")
    lines.append("## Contact")
    lines.append("")
    company = str(record.get("company") or "").strip()
    jobtitle = str(record.get("jobtitle") or "").strip()
    if company:
        lines.append(f"- Company: {company}")
    if jobtitle:
        lines.append(f"- Job title: {jobtitle}")
    for email in _texts(record.get("emails")):
        lines.append(f"- Email: {email.strip()}")
    for phone in _texts(record.get("phones")):
        lines.append(f"- Phone: {phone.strip()}")
    for group in _texts(record.get("groups")):
        lines.append(f"- Group: {group.strip()}")
    return "\n".join(lines) + "\n"


def plan_paths(persons: list[dict[str, Any]], *, source: str = "apple") -> list[dict[str, Any]]:
    """Proposed file per person: relative path, byte size, sha256 (sorted)."""
    plan = []
    for record in persons:
        blob = render_contact(record, source=source).encode("utf-8")
        plan.append(
            {
                "path": proposed_path(record),
                "contact_id": str(record.get("contact_id") or ""),
                "apple_id": str(record.get("apple_id") or ""),
                "title": str(record.get("title") or ""),
                "bytes": len(blob),
                "sha256": hashlib.sha256(blob).hexdigest(),
                "oversized": len(blob) > MAX_FILE_BYTES,
            }
        )
    plan.sort(key=lambda item: item["path"])
    return plan


def canonical_records_blob(records: list[dict[str, Any]]) -> bytes:
    """Order-independent JSON of the canonical inputs (for the input hash)."""
    ordered = sorted(records, key=lambda r: (str(r.get("apple_id") or ""), str(r.get("contact_id") or ""), str(r.get("title") or "")))
    return json.dumps(ordered, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def input_sha256(records: list[dict[str, Any]]) -> str:
    return hashlib.sha256(canonical_records_blob(records)).hexdigest()


# --- Duplicates (reuse both engines; no merging) --------------------------------


def duplicate_summary(
    records: list[dict[str, Any]],
    *,
    store_records: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Apple clusters + store strong/weak pairs over canonical records.

    ``group_duplicates`` keys on Apple ``id`` and only joins phones with
    >= 9 digits, so persons without an Apple id are excluded there and
    counted as ``apple_clusters_skipped_no_apple_id``. ``duplicate_candidates``
    needs store-shaped records; ``store_records`` supplies them when the
    caller has them, otherwise they are rebuilt from the canonical records.
    """
    from app.services.connections.reconcile import duplicate_candidates
    from app.services.contacts_dedupe import group_duplicates

    with_apple = [r for r in records if str(r.get("apple_id") or "").strip()]
    people = [
        {
            "id": str(r["apple_id"]),
            "name": str(r.get("title") or ""),
            "emails": _texts(r.get("emails")),
            "phones": _texts(r.get("phones")),
        }
        for r in with_apple
    ]
    clusters = group_duplicates(people)
    if store_records is None:
        store_records = [
            {
                "id": str(r.get("contact_id") or r.get("apple_id") or ""),
                "kind": "contacts",
                "data": {
                    "title": str(r.get("title") or ""),
                    "emails": _texts(r.get("emails")),
                    "phones": _texts(r.get("phones")),
                },
            }
            for r in records
        ]
    pairs = duplicate_candidates(store_records)
    strong = [p for p in pairs if p.get("reason") in {"email", "phone"}]
    weak = [p for p in pairs if p.get("reason") not in {"email", "phone"}]
    return {
        "apple_clusters": len(clusters),
        "apple_redundant": sum(int(c["size"]) - 1 for c in clusters),
        "apple_cluster_detail": [
            {
                "keep_apple_id": c["keep"],
                "apple_ids": list(c["ids"]),
                "names": list(c["names"]),
                "size": int(c["size"]),
            }
            for c in clusters
        ],
        "apple_clusters_skipped_no_apple_id": len(records) - len(with_apple),
        "store_pairs": len(pairs),
        "store_strong": len(strong),
        "store_weak": len(weak),
        "store_pairs_capped_at_200": len(pairs) >= 200,
        "store_strong_pairs": strong,
        "store_weak_pairs": weak,
    }


# --- Report builder -------------------------------------------------------------


def _example(record: dict[str, Any]) -> dict[str, Any]:
    return {
        "contact_id": str(record.get("contact_id") or ""),
        "apple_id": str(record.get("apple_id") or ""),
        "title": str(record.get("title") or ""),
        "company": str(record.get("company") or ""),
        "emails": _texts(record.get("emails")),
        "phones": _texts(record.get("phones")),
        "channel": str(record.get("channel") or channel_kind(record)),
        "reason": record.get("reason"),
    }


def _cap_by_title(records: list[dict[str, Any]], limit: int) -> list[dict[str, Any]]:
    return [_example(r) for r in sorted(records, key=_report_sort_key)[: max(0, limit)]]


def build_report(
    records: list[dict[str, Any]],
    *,
    profile: str = "default",
    connection: str = "",
    source: str = "collection-store",
    store_records: list[dict[str, Any]] | None = None,
    examples: int = 10,
    run_id: str = "",
    generated_at: str = "",
) -> dict[str, Any]:
    """The full dry-run report dict (private: examples carry real values)."""
    split = partition(records)
    persons, non_human = split["persons"], split["non_human"]
    plan = plan_paths(persons)
    collisions = [path for path, n in Counter(item["path"] for item in plan).items() if n > 1]
    channels = Counter(str(r.get("channel") or "none") for r in persons)
    by_reason = Counter(str(r.get("reason")) for r in non_human)
    report: dict[str, Any] = {
        "schema": SCHEMA,
        "action": "dry-run",
        "mode": "dry-run",
        "dry_run": True,
        "profile": profile,
        "connection": connection,
        "source": source,
        "run_id": run_id,
        "generated_at": generated_at,
        "input_sha256": input_sha256(records),
        "counts": {
            "input": len(records),
            "persons": len(persons),
            "non_human": len(non_human),
            "non_human_by_reason": {reason: by_reason.get(reason, 0) for reason in NON_HUMAN_REASONS},
            "person_no_channel": channels.get("none", 0),
            "persons_email_only": channels.get("email-only", 0),
            "persons_phone_only": channels.get("phone-only", 0),
            "persons_both": channels.get("both", 0),
            "missing_apple_id": sum(1 for r in records if not str(r.get("apple_id") or "").strip()),
            "oversized_notes": sum(1 for item in plan if item["oversized"]),
            "path_collisions": len(collisions),
        },
        "field_coverage": field_coverage(records),
        "duplicates": duplicate_summary(records, store_records=store_records),
        "proposed_layout": {
            "directory": "Contacts",
            "pattern": "<slugified-name>--<sha256(apple_id-or-contact_id)[:12]>.md",
            "files": len(plan),
            "collisions": sorted(collisions),
            "sample_paths": [item["path"] for item in plan[:10]],
        },
        "proposed_files": plan,
        "examples": {
            "person": _cap_by_title(persons, examples),
            "person_no_channel": _cap_by_title([r for r in persons if r.get("channel") == "none"], examples),
            **{
                f"non_human_{reason}": _cap_by_title(
                    [r for r in non_human if r.get("reason") == reason], examples
                )
                for reason in NON_HUMAN_REASONS
            },
        },
        "field_gaps": [
            "The Apple/store dump carries no postal addresses, URLs, birthdays or photos, "
            "so the Vault markdown is lossy versus Apple Contacts — stated plainly, not padded."
        ],
        "notes": [
            "Phase A writes nothing to the Vault: proposed files are hashed above, never written.",
            "Duplicate merging is out of scope; keeper choices live in the duplicate detail only.",
        ],
    }
    if len(persons) + len(non_human) != len(records):
        raise ContactsCompileError("partition does not reconcile with the input total")
    return report


def render_report_md(report: dict[str, Any]) -> str:
    """Human-readable counts report (companion to ``report.json``)."""
    counts = report["counts"]
    duplicates = report["duplicates"]
    lines = [
        "# uContact Phase A — dry-run compile report",
        "",
        f"- Schema: `{report['schema']}` (actor `{ACTOR}`, mode `dry-run`)",
        f"- Source: `{report['source']}` profile `{report['profile']}`"
        + (f" connection `{report['connection']}`" if report.get("connection") else ""),
        f"- Input SHA-256: `{report['input_sha256']}`",
        "",
        "## Counts",
        "",
        "| Bucket | Count |",
        "| --- | ---: |",
        f"| Input records | {counts['input']} |",
        f"| Persons (would compile) | {counts['persons']} |",
        f"| Non-human (no file in Phase A) | {counts['non_human']} |",
    ]
    for reason, n in counts["non_human_by_reason"].items():
        lines.append(f"|   non-human: {reason} | {n} |")
    lines += [
        f"| Persons with no channel | {counts['person_no_channel']} |",
        f"| Persons email-only / phone-only / both | {counts['persons_email_only']} / {counts['persons_phone_only']} / {counts['persons_both']} |",
        f"| Missing Apple id | {counts['missing_apple_id']} |",
        f"| Oversized rendered files (>1 MiB) | {counts['oversized_notes']} |",
        f"| Proposed path collisions | {counts['path_collisions']} |",
        "",
        "## Duplicates (report only — nothing merged)",
        "",
        f"- Apple clusters: {duplicates['apple_clusters']} ({duplicates['apple_redundant']} redundant; "
        f"{duplicates['apple_clusters_skipped_no_apple_id']} record(s) skipped for missing Apple id)",
        f"- Store pairs: {duplicates['store_pairs']} "
        f"({duplicates['store_strong']} strong, {duplicates['store_weak']} title-only weak"
        + ("; 200-pair cap hit" if duplicates.get("store_pairs_capped_at_200") else "")
        + ")",
        "",
        "## Proposed Vault layout",
        "",
        f"- Directory: `{report['proposed_layout']['directory']}/` (Phase B only — "
        "nothing was written there in Phase A)",
        f"- Pattern: `{report['proposed_layout']['pattern']}`",
        f"- Files: {report['proposed_layout']['files']}",
        "",
        "First proposed paths:",
        "",
    ]
    lines.extend(f"- `{path}`" for path in report["proposed_layout"]["sample_paths"])
    lines += ["", "## Field coverage (whole input)", ""]
    lines.extend(f"- {key}: {value}" for key, value in report["field_coverage"].items())
    lines += ["", "## Field gaps", ""]
    lines.extend(f"- {gap}" for gap in report["field_gaps"])
    lines += ["", "## Notes", ""]
    lines.extend(f"- {note}" for note in report["notes"])
    lines.append("")
    return "\n".join(lines)


# --- Store load + dry-run entry point -------------------------------------------


def _store():
    from app.services.connections.store import CollectionStore

    return CollectionStore()


def load_store_records(profile: str, connection: str = "") -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, str]]:
    """Canonical records from the CollectionStore plus the raw store records.

    With ``connection`` given, Apple ids come only from that connection's
    ``contacts:`` replicas; otherwise every ``contacts:`` replica of the
    profile's connections is joined by record id (first build wins).
    """
    store = _store()
    raw = [
        record
        for record in store.records(profile, kind="contacts")
        if not record["data"].get("deleted") and not record["data"].get("merged_into")
    ]
    connections = [connection] if connection else [c["id"] for c in store.connections(profile)]
    replicas: list[dict[str, Any]] = []
    for cid in connections:
        replicas.extend(store.replicas(cid))
    mapping = apple_ids_by_record(raw, replicas)
    canonical = [
        normalize_store_record(record, mapping.get(str(record["id"]), "")) for record in raw
    ]
    return canonical, raw, mapping


def new_run_id(now: datetime | None = None) -> str:
    stamp = now or datetime.now(tz=UTC)
    return f"{stamp.strftime('%Y%m%dT%H%M%S')}-{uuid.uuid4().hex[:8]}"


def dry_run(
    *,
    profile: str = "default",
    connection: str = "",
    report_out: str | Path | None = None,
    examples: int = 10,
) -> dict[str, Any]:
    """Compile in memory and (when ``report_out`` is given) write the report.

    Writes only ``report.json`` + ``report.md`` under ``report_out`` — never
    anything under the Vault. With no ``report_out``, returns the report dict
    and writes nothing at all.
    """
    now = datetime.now(tz=UTC)
    run_id = new_run_id(now)
    canonical, raw, _mapping = load_store_records(profile, connection)
    report = build_report(
        canonical,
        profile=profile,
        connection=connection,
        source="collection-store",
        store_records=raw,
        examples=examples,
        run_id=run_id,
        generated_at=now.isoformat(),
    )
    if report_out is not None:
        target = Path(report_out).expanduser()
        if target.suffix == ".json":
            target = target.with_suffix("")
        target.mkdir(parents=True, exist_ok=True)
        report["report_dir"] = str(target)
        (target / "report.json").write_text(
            json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        (target / "report.md").write_text(render_report_md(report), encoding="utf-8")
        report["report_json"] = str(target / "report.json")
        report["report_md"] = str(target / "report.md")
    return report


def normalised(report: dict[str, Any]) -> dict[str, Any]:
    """Report minus volatile run fields (for the run-over-run idempotency diff)."""
    volatile = {"run_id", "generated_at", "report_dir", "report_json", "report_md"}
    return {key: value for key, value in report.items() if key not in volatile}


# --- Redaction (handover-safe copies of the private report) ----------------------


def mask_email(value: str) -> str:
    local, sep, domain = str(value).partition("@")
    if not sep:
        return "***"
    return f"{local[:1]}***@{domain}"


def mask_phone(value: str) -> str:
    digits = _digits(value)
    if len(digits) <= 2:
        return "***"
    return f"***{digits[-2:]}"


def redact_example(example: dict[str, Any]) -> dict[str, Any]:
    """Masked example for the committed handover (no real emails/phones)."""
    title = str(example.get("title") or "")
    return {
        "title": (title[:1] + "***") if title else "",
        "company": "***" if str(example.get("company") or "").strip() else "",
        "emails": [mask_email(v) for v in _texts(example.get("emails"))],
        "phones": [mask_phone(v) for v in _texts(example.get("phones"))],
        "channel": example.get("channel"),
        "reason": example.get("reason"),
    }



