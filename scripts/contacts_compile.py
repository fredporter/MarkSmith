"""Dry-run compile of contacts to Vault markdown. Writes nothing to the Vault.

Owner: uCore Engineering tooling. Lifecycle: one-shot, dry-run only (Phase A).

    python3 scripts/contacts_compile.py --dry-run --profile default
    python3 scripts/contacts_compile.py --dry-run --report-out $UDOS_HOME/flow/archive/ucontact-compile-<runid>/
    python3 scripts/contacts_compile.py --dry-run --json --examples 3

There is deliberately no ``--write`` flag: this script reads the
CollectionStore, hashes the markdown it *would* write, and reports. The
report (``report.json`` + ``report.md``) goes under ``--report-out`` or,
by default, ``$UDOS_HOME/flow/archive/ucontact-compile-<runid>/``. Phase B —
the actual Vault writes — needs its own reviewed card after report approval.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))


def summarise(report: dict) -> None:
    counts = report["counts"]
    duplicates = report["duplicates"]
    print(
        f"dry-run {report['source']} ({report['profile']}): {counts['input']} input, "
        f"{counts['persons']} person(s) would compile, {counts['non_human']} non-human, "
        f"{counts['person_no_channel']} person(s) with no channel"
    )
    for reason, n in counts["non_human_by_reason"].items():
        print(f"  non-human {reason:18} {n}")
    print(
        f"  channels email-only {counts['persons_email_only']} · "
        f"phone-only {counts['persons_phone_only']} · both {counts['persons_both']} · "
        f"missing apple id {counts['missing_apple_id']} · oversized {counts['oversized_notes']} · "
        f"path collisions {counts['path_collisions']}"
    )
    print(
        f"  duplicates: {duplicates['apple_clusters']} Apple cluster(s) "
        f"({duplicates['apple_redundant']} redundant), {duplicates['store_pairs']} store pair(s) "
        f"[{duplicates['store_strong']} strong, {duplicates['store_weak']} title-only]"
    )
    print(f"  layout: Contacts/ ({report['proposed_layout']['files']} file(s) proposed, none written)")
    print(f"  input sha256 {report['input_sha256'][:16]}…")
    if report.get("report_json"):
        print(f"  report {report['report_json']}")
        print(f"  report {report['report_md']}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Compile in memory and report; writes nothing to the Vault (the only mode).")
    parser.add_argument("--profile", default="default", help="uCore profile whose contacts are read.")
    parser.add_argument("--connection", default="", help="Limit Apple ids to this connection's contacts: replicas.")
    parser.add_argument("--report-out", default="", help="Directory for report.json + report.md (default: $UDOS_HOME/flow/archive/ucontact-compile-<runid>/).")
    parser.add_argument("--examples", type=int, default=10, help="Examples kept per bucket in the report.")
    parser.add_argument("--json", action="store_true", help="Print the full report as JSON.")
    args = parser.parse_args()

    from app.services import contacts_compile as compile_service

    try:
        report_out: Path | None = None
        if args.report_out:
            report_out = Path(args.report_out).expanduser()
        else:
            stamp = compile_service.new_run_id()
            report_out = compile_service.archive_root() / f"ucontact-compile-{stamp}"
        report = compile_service.dry_run(
            profile=args.profile,
            connection=args.connection,
            report_out=report_out,
            examples=args.examples,
        )
    except (compile_service.ContactsCompileError, OSError) as exc:
        print(f"contacts compile unavailable: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False))
    else:
        summarise(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
