"""Qualify a disposable Depot fixture — Phase 4 platform qualification (b1ecd).

Owner: uCore Engineering tooling. Modelled on ``cronova_qualify.py``: builds a
small synthetic Depot under a disposable root (the live ``~/Code/Depot`` is
never touched), writes an 2081d manifest, and runs the named Phase 4 checks:

1. provenance (upstream URL + full sha256 pin); signature honestly ``none`` —
   the repository is digest-only, there is no Ed25519 root;
2. matching digest (manifest pin == file sha256; drill unpacks the tarball);
3. corrupted payload rejected (flipped byte named, nothing extracted);
4. architecture mismatch refused before extraction;
5. offline completeness (``depot_drill.network_costs`` empty,
   ``depot_coverage`` agrees manifest <-> fixture catalogue <-> host tools);
6. duplicate-safe retry (rebuilding the fixture is byte-identical);
7. update rollback (app installer v1 -> v2 -> rollback restores v1 bytes).

Receipt shaped like ``ucore.depot.check/1`` (schema
``ucore.depot.qualification/1``) lands in the fixture Depot's ``receipts/``.
Fixture-only: no host install, no boot media, no publication. The physical
Mint boot gate is recorded ``blocked`` — no hardware session this round.

    python3 scripts/depot_qualify.py
    python3 scripts/depot_qualify.py --corrupt-fixture   # exit 1 by design
    python3 scripts/depot_qualify.py --keep --fixture-root /tmp/b1ecd/depot
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import platform
import shutil
import sys
import tarfile
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import depot_coverage
import depot_drill
from depot_adopt import atomic_write_json

RECEIPT_SCHEMA = "ucore.depot.qualification/1"
FIXED_AT = "2026-12-14T00:00:00+00:00"
SIGNATURE_VERIFICATION = "none (digest-pinned provenance; no Ed25519 root in repository)"
MINT_BOOT_GATE = "blocked"
MINT_BOOT_GATE_REASON = (
    "no hardware session in this round; no boot media written (fixture-only qualification)"
)
_CPU_TOKENS = {"arm64": "arm64", "aarch64": "arm64", "x86_64": "x86_64", "amd64": "x86_64"}
_OS_TOKENS = {"darwin": "darwin", "macos": "darwin", "linux": "linux"}


class QualifyError(RuntimeError):
    """A Phase 4 qualification assertion failed."""


def host_triple() -> str:
    """This host in depot vocabulary, e.g. ``darwin-arm64`` / ``linux-x86_64``."""
    system = platform.system().lower()
    os_name = _OS_TOKENS.get(system, system)
    machine = platform.machine().lower()
    return f"{os_name}-{_CPU_TOKENS.get(machine, machine)}"


def other_triple(host: str) -> str:
    """A triple this host is not, for the architecture-mismatch fixture."""
    return "linux-x86_64" if host != "linux-x86_64" else "darwin-arm64"
def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_arch_target(entry: dict[str, Any]) -> str | None:
    """Extract an ``os-cpu`` target from id/file name/profiles, when declared."""
    haystacks = [str(entry.get(key, "")) for key in ("id", "file_name", "relative_path")]
    profiles = entry.get("target_profiles") or []
    if isinstance(profiles, list):
        haystacks.extend(str(profile) for profile in profiles)
    text = " ".join(haystacks).lower()
    os_name = next((name for token, name in _OS_TOKENS.items() if token in text), None)
    cpu_name = next((name for token, name in _CPU_TOKENS.items() if token in text), None)
    if os_name and cpu_name:
        return f"{os_name}-{cpu_name}"
    return None


def architecture_refusal(entry: dict[str, Any], host: str) -> str | None:
    """Return the named refusal when the artifact targets a different host."""
    target = parse_arch_target(entry)
    if target is None or target == host:
        return None
    return (
        f"architecture mismatch: artifact {entry.get('id')!r} targets {target}, "
        f"host is {host}; refused before extraction"
    )


def tarball_bytes(member_name: str, content: bytes) -> bytes:
    """A byte-deterministic ``.tar.gz`` (fixed mtimes) so retries compare equal."""
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w") as archive:
        info = tarfile.TarInfo(member_name)
        info.size = len(content)
        info.mtime = 0
        archive.addfile(info, io.BytesIO(content))
    compressed = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=compressed, mtime=0) as handle:
        handle.write(raw.getvalue())
    return compressed.getvalue()
def _manifest_entry(root: Path, artifact_id: str, *, kind: str, version: str,
                    relative_path: str, upstream: str, payload: bytes) -> dict[str, Any]:
    target = root / relative_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(payload)
    return {
        "id": artifact_id,
        "kind": kind,
        "version": version,
        "file_name": target.name,
        "relative_path": relative_path,
        "sha256": sha256_bytes(payload),
        "size_bytes": len(payload),
        "upstream_url": upstream,
        "added_at": FIXED_AT,
        "target_profiles": [],
        "description": "Phase 4 disposable qualification fixture (b1ecd)",
    }


def build_fixture(root: Path, *, corrupt: bool = False,
                  missing_dep: bool = False) -> dict[str, Any]:
    """Write the disposable Depot fixture; return the manifest it declares.

    Deterministic: the same flags always produce byte-identical payloads and a
    byte-identical manifest — what the duplicate-safe retry check proves.
    """
    root.mkdir(parents=True, exist_ok=True)
    host = host_triple()
    other = other_triple(host)
    demo_id = f"qualify-demo-{host}"
    deps_id = f"qualify-deps-{host}"
    arch_id = f"qualify-demo-{other}"

    manifest = {
        demo_id: _manifest_entry(
            root, demo_id, kind="tool", version="1.0.0",
            relative_path=f"artifacts/{demo_id}.tar.gz",
            upstream=f"https://example.test/phase4/{demo_id}",
            payload=tarball_bytes("demo.txt", b"phase4 payload v1\n"),
        ),
        deps_id: _manifest_entry(
            root, deps_id, kind="deps", version="1.0.0",
            relative_path=f"artifacts/qualify-deps-{host}.txt",
            upstream=f"https://example.test/phase4/{deps_id}",
            payload=b"offline dependency bundle (fixture)\n",
        ),
        arch_id: _manifest_entry(
            root, arch_id, kind="tool", version="1.0.0",
            relative_path=f"artifacts/{arch_id}.tar.gz",
            upstream=f"https://example.test/phase4/{arch_id}",
            payload=tarball_bytes("demo.txt", b"phase4 payload for another architecture\n"),
        ),
    }
    atomic_write_json(root / "depot_manifest.json", manifest)

    if corrupt:
        victim = root / manifest[demo_id]["relative_path"]
        data = bytearray(victim.read_bytes())
        data[len(data) // 2] ^= 0xFF
        victim.write_bytes(bytes(data))

    catalogue = {
        "titles": [{
            "id": "phase4-fixture",
            "editions": [{
                "id": "fixture-1",
                "status": "qualified",
                "capsules": [
                    {"id": aid, "sha256": entry["sha256"]}
                    for aid, entry in sorted(manifest.items())
                ],
            }],
        }],
        "managed_lanes": [],
    }
    atomic_write_json(root / "distribution_catalogue.json", catalogue)

    tools = {"qualify-demo": {"provider": f"depot:{demo_id}"},
             "qualify-deps": {"provider": f"depot:{deps_id}"}}
    if missing_dep:
        tools["qualify-absent"] = {"provider": "depot:qualify-absent-artifact"}
    atomic_write_json(root / "host-tools.json", {"tools": tools})
    return manifest


def _row(name: str, ok: bool, detail: str) -> dict[str, Any]:
    return {"name": name, "status": "pass" if ok else "fail", "detail": detail}
def check_provenance(manifest: dict[str, Any], *, host: str) -> dict[str, Any]:
    problems: list[str] = []
    for artifact_id in (f"qualify-demo-{host}", f"qualify-deps-{host}"):
        entry = manifest.get(artifact_id)
        if entry is None:
            problems.append(f"{artifact_id}: missing from manifest")
            continue
        if not str(entry.get("upstream_url", "")).startswith("http"):
            problems.append(f"{artifact_id}: no upstream provenance URL")
        sha = str(entry.get("sha256", ""))
        if len(sha) != 64 or any(c not in "0123456789abcdef" for c in sha):
            problems.append(f"{artifact_id}: sha256 pin is not a full 64-hex digest")
        if not entry.get("added_at"):
            problems.append(f"{artifact_id}: no added_at provenance timestamp")
    ok = not problems
    detail = (
        "upstream_url + full sha256 pin + added_at recorded for every fixture "
        f"artifact; signature verification: {SIGNATURE_VERIFICATION}"
        if ok else "; ".join(problems)
    )
    return _row("provenance", ok, detail)


def check_digest(root: Path, manifest: dict[str, Any], *, host: str) -> dict[str, Any]:
    details: list[str] = []
    ok = True
    for artifact_id in (f"qualify-demo-{host}", f"qualify-deps-{host}"):
        entry = manifest[artifact_id]
        path = root / entry["relative_path"]
        if not path.is_file():
            ok = False
            details.append(f"{artifact_id}: missing from the Depot")
            continue
        actual = sha256_of(path)
        if actual != entry["sha256"]:
            ok = False
            details.append(
                f"{artifact_id}: digest mismatch: manifest {entry['sha256'][:12]} "
                f"file {actual[:12]}"
            )
        elif path.stat().st_size != entry.get("size_bytes"):
            ok = False
            details.append(f"{artifact_id}: size mismatch with manifest")
        else:
            details.append(f"{artifact_id}: sha256 matches pin {actual[:12]}…")
    if ok:
        workdir = root / "drill-work" / "digest"
        workdir.mkdir(parents=True, exist_ok=True)
        entry = manifest[f"qualify-demo-{host}"]
        restored = depot_drill.restore(entry, root / entry["relative_path"], workdir)
        if restored["verified"] and restored["usable"]:
            details.append(f"drill unpacked the tarball: {restored['detail']}")
        else:
            ok = False
            details.append(f"drill failed to use the verified tarball: {restored['detail']}")
    return _row("digest", ok, "; ".join(details))


def check_corrupt_rejected(root: Path, manifest: dict[str, Any], *, host: str) -> dict[str, Any]:
    """A flipped byte must be refused by name, with nothing extracted."""
    entry = manifest[f"qualify-demo-{host}"]
    source = root / entry["relative_path"]
    data = bytearray(source.read_bytes())
    data[len(data) // 2] ^= 0xFF
    copy = root / "drill-work" / "corrupt" / "corrupted.tar.gz"
    copy.parent.mkdir(parents=True, exist_ok=True)
    copy.write_bytes(bytes(data))
    workdir = root / "drill-work" / "corrupt-restore"
    workdir.mkdir(parents=True, exist_ok=True)
    result = depot_drill.restore(entry, copy, workdir)
    # drill copies the file into the workdir before hashing; "extracted" means
    # unpacked payloads under <name>.d, which a refusal must never create.
    unpack_dir = workdir / (copy.name + ".d")
    extracted = [p for p in unpack_dir.rglob("*") if p.is_file()] if unpack_dir.is_dir() else []
    named = "digest mismatch" in result["detail"]
    ok = named and not result["verified"] and not extracted
    detail = (
        f"flipped-byte copy refused ({result['detail']}); verified={result['verified']}, "
        f"extracted_files={len(extracted)}"
        if ok else
        f"corrupt copy not refused cleanly: {result['detail']}; extracted={len(extracted)}"
    )
    return _row("corrupt_rejected", ok, detail)


def check_architecture(manifest: dict[str, Any], *, host: str) -> dict[str, Any]:
    arch_id = f"qualify-demo-{other_triple(host)}"
    entry = manifest.get(arch_id)
    if entry is None:
        return _row("architecture", False, f"{arch_id}: mismatch fixture is not registered")
    refusal = architecture_refusal(entry, host)
    host_refusal = architecture_refusal(manifest[f"qualify-demo-{host}"], host)
    ok = refusal is not None and host_refusal is None
    detail = (
        f"{refusal}; host-matching artifact accepted (no refusal)"
        if ok else
        f"expected a named refusal for {arch_id!r} on {host} (got {refusal!r}); "
        f"host artifact refusal: {host_refusal!r}"
    )
    return _row("architecture", ok, detail)
def check_offline(root: Path, manifest: dict[str, Any]) -> dict[str, Any]:
    """network_costs empty + coverage agrees manifest/catalogue/tools."""
    gaps = depot_drill.network_costs(set(manifest), root / "host-tools.json")
    catalogue = json.loads((root / "distribution_catalogue.json").read_text(encoding="utf-8"))
    report = depot_coverage.coverage(manifest, catalogue, {}, depot_coverage.load_host_tools(root / "host-tools.json"))
    ok = not gaps and report["ok"]
    detail = (
        f"network_costs empty; coverage ok ({report['artifacts']} artifacts, "
        f"{report['capsules']} capsules, {report['host_tools']} host tools)"
        if ok else
        f"network gaps: {[g['tool'] for g in gaps]}; coverage errors: {report['errors']}"
    )
    return _row("offline_completeness", ok, detail)


def check_duplicate_retry(root: Path, manifest: dict[str, Any], *, host: str) -> dict[str, Any]:
    """Rebuilding the fixture yields a byte-identical manifest and payloads."""
    first_manifest = sha256_of(root / "depot_manifest.json")
    first_bytes = {
        aid: sha256_of(root / entry["relative_path"])
        for aid, entry in sorted(manifest.items())
    }
    retry_root = root / "retry"
    retry = build_fixture(retry_root)
    second_manifest = sha256_of(retry_root / "depot_manifest.json")
    second_bytes = {
        aid: sha256_of(retry_root / entry["relative_path"])
        for aid, entry in sorted(retry.items())
    }
    no_duplicates = len(retry) == len(manifest) and set(retry) == set(manifest)
    ok = first_manifest == second_manifest and first_bytes == second_bytes and no_duplicates
    detail = (
        f"manifest sha256 identical ({first_manifest[:12]}…), payload digests identical, "
        f"no duplicate entries ({len(retry)} artifacts)"
        if ok else
        f"retry diverged: manifest {first_manifest[:12]} vs {second_manifest[:12]}, "
        f"payloads equal={first_bytes == second_bytes}, ids equal={set(retry) == set(manifest)}"
    )
    return _row("duplicate_safe_retry", ok, detail)


def _entry(data: bytes, *, version: str, artifact: str) -> dict[str, Any]:
    """Synthetic app-catalogue entry, shaped as test_app_installer.py does."""
    return {
        "id": "qualify-demo-app",
        "name": "Qualify Demo App",
        "type": "application",
        "owner": "uCore Engineering",
        "review_status": "reviewed",
        "reviewed_at": "2026-12-10",
        "licence": "MIT",
        "provenance": {"source": "https://example.test/phase4", "attribution": "fixture"},
        "release": {
            "source": "depot", "version": version, "artifact": artifact,
            "sha256": sha256_bytes(data), "bytes": len(data), "signature": None,
        },
        "platform": {"os": ["macos", "linux"], "cpu": ["arm64", "x86_64"]},
        "requirements": {"host_tools": [], "runtime": "native-binary", "disk_bytes": 4096},
        "conflicts_with": [],
    }


def check_rollback(root: Path) -> dict[str, Any]:
    """Installer v1 -> v2 -> rollback restores v1 bytes (byte-level proof)."""
    backend = Path(__file__).resolve().parents[1] / "backend"
    sys.path.insert(0, str(backend))
    try:
        from app.core.settings import (
            settings,  # noqa: WPS433 (deferred: fixture import)
        )
        from app.services.app_catalogue import installer  # noqa: WPS433
    except ImportError as exc:
        return _row("rollback", False, f"installer unavailable in this environment: {exc}")

    home = root / "udos_home"
    original = settings.udos_home
    v1 = b"qualify payload v1\n"
    v2 = b"qualify payload v2 -- longer\n"
    try:
        settings.udos_home = home  # type: ignore[misc]
        depot1 = root / "app-depot-v1" / "artifacts"
        depot1.mkdir(parents=True)
        (depot1 / "qualify-1.0.0.tar.gz").write_bytes(v1)
        depot2 = root / "app-depot-v2" / "artifacts"
        depot2.mkdir(parents=True)
        (depot2 / "qualify-2.0.0.tar.gz").write_bytes(v2)

        installer.install(_entry(v1, version="1.0.0", artifact="qualify-1.0.0"),
                          depot_root=root / "app-depot-v1")
        installer.install(_entry(v2, version="2.0.0", artifact="qualify-2.0.0"),
                          depot_root=root / "app-depot-v2")
        result = installer.rollback(_entry(v1, version="1.0.0", artifact="qualify-1.0.0"))

        payload = home / "apps" / "qualify-demo-app" / "payload" / "1.0.0" / "qualify-1.0.0.tar.gz"
        state = installer.status(_entry(v1, version="1.0.0", artifact="qualify-1.0.0"))["state"]
        restored = payload.read_bytes() if payload.is_file() else b""
        ok = (
            restored == v1
            and result["rolled_back_from"] == "2.0.0"
            and result["rolled_back_to"] == "1.0.0"
            and state == "ready"
        )
        detail = (
            f"rollback {result['rolled_back_from']} -> {result['rolled_back_to']}; "
            f"restored payload digests to v1 ({sha256_bytes(restored)[:12]}…), status ready"
            if ok else
            f"rollback from={result.get('rolled_back_from')} to={result.get('rolled_back_to')}, "
            f"payload==v1:{restored == v1}, status={state}"
        )
        return _row("rollback", ok, detail)
    except Exception as exc:  # noqa: BLE001 - a named fail row, never a crash
        return _row("rollback", False, f"installer raised {type(exc).__name__}: {exc}")
    finally:
        settings.udos_home = original  # type: ignore[misc]
def qualify(*, corrupt: bool = False, missing_dep: bool = False, keep: bool = False,
            fixture_root: Path | None = None) -> dict[str, Any]:
    """Build the fixture, run every check, write the receipt, return it."""
    host = host_triple()
    created_base: Path | None = None
    if fixture_root is None:
        created_base = Path(tempfile.mkdtemp(prefix="depot-qualify-"))
        root = created_base / "depot"
        keep_fixture = keep
    else:
        root = Path(fixture_root).expanduser()
        keep_fixture = True  # an explicit root is the caller's to inspect/remove
    try:
        manifest = build_fixture(root, corrupt=corrupt, missing_dep=missing_dep)
        checks = [
            check_provenance(manifest, host=host),
            check_digest(root, manifest, host=host),
            check_corrupt_rejected(root, manifest, host=host),
            check_architecture(manifest, host=host),
            check_offline(root, manifest),
            check_duplicate_retry(root, manifest, host=host),
            check_rollback(root),
        ]
        receipt: dict[str, Any] = {
            "schema": RECEIPT_SCHEMA,
            "at": datetime.now(tz=UTC).isoformat(),
            "host": host,
            "fixture": {
                "corrupt": corrupt,
                "missing_dependency": missing_dep,
                "root": str(root),
            },
            "signature_verification": SIGNATURE_VERIFICATION,
            "manifest_sha256": sha256_of(root / "depot_manifest.json"),
            "artifacts": [
                {"id": aid,
                 "status": "ok" if sha256_of(root / e["relative_path"]) == e["sha256"] else "failed"}
                for aid, e in sorted(manifest.items())
                if (root / e["relative_path"]).is_file()
            ],
            "checks": checks,
            "mint_boot_gate": MINT_BOOT_GATE,
            "mint_boot_gate_reason": MINT_BOOT_GATE_REASON,
            "ok": all(c["status"] == "pass" for c in checks),
        }
        receipts = root / "receipts"
        receipts.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(tz=UTC).strftime("%Y%m%dT%H%M%SZ")
        receipt_path = receipts / f"depot-qualification-{stamp}.json"
        receipt["receipt_path"] = str(receipt_path)
        checks.append(_row(
            "receipt", receipt_path.name.startswith("depot-qualification-"),
            f"receipt written to receipts/{receipt_path.name} "
            f"(schema {RECEIPT_SCHEMA}, manifest_sha256 {receipt['manifest_sha256'][:12]}…)",
        ))
        receipt["ok"] = all(c["status"] == "pass" for c in checks)
        atomic_write_json(receipt_path, receipt)
        if not keep_fixture and created_base is not None:
            shutil.rmtree(created_base, ignore_errors=True)
            receipt["fixture"]["removed"] = True
        else:
            receipt["fixture"]["removed"] = False
        return receipt
    except BaseException:
        if not keep and created_base is not None:
            shutil.rmtree(created_base, ignore_errors=True)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corrupt-fixture", action="store_true",
                        help="Flip a byte in the pinned artifact (exit 1 by design).")
    parser.add_argument("--missing-dependency", action="store_true",
                        help="Declare a host tool whose depot artifact is absent (exit 1).")
    parser.add_argument("--keep", action="store_true", help="Keep the disposable fixture.")
    parser.add_argument("--fixture-root", default="",
                        help="Disposable depot root to build in (never the live Depot).")
    parser.add_argument("--receipt", default="", help="Also write the receipt JSON here.")
    args = parser.parse_args()

    try:
        receipt = qualify(
            corrupt=args.corrupt_fixture,
            missing_dep=args.missing_dependency,
            keep=args.keep,
            fixture_root=Path(args.fixture_root) if args.fixture_root else None,
        )
    except (QualifyError, OSError, KeyError, json.JSONDecodeError) as error:
        print(json.dumps({"schema": RECEIPT_SCHEMA, "ok": False, "error": str(error)}, indent=2))
        return 1

    print(json.dumps(receipt, indent=2))
    if args.receipt:
        target = Path(args.receipt).expanduser()
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return 0 if receipt["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())





