#!/usr/local/bin/python3
"""Offline reading-pack application (A03/C06).

Reviewable, deterministic transform run *inside* the server-owned A02 container
executor: ``/data/in`` (ro) -> ``/data/out`` (rw). It packages Vault Markdown
notes for offline reading -- front matter is preserved for uCore's reader,
private ``private: true`` notes are excluded, a stable index plus a manifest
with per-file digests are written, and copying the same input twice produces
byte-identical output (no timestamps, sorted paths).

The application never touches the host, the network, or a shell: the executor
supplies ``--network none``, a read-only rootfs, bounded tmpfs, dropped caps
and the named mounts the catalogue declares. Stdlib only, so the image needs
no package index access at build or run time beyond its pinned base.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

IN_DIR = Path("/data/in")
OUT_DIR = Path("/data/out")
SCHEMA = "ucore-offline-reading-pack/1"
MAX_INPUT_BYTES = 64 * 1024 * 1024


def _front_matter(text: str) -> dict[str, str]:
    """Best-effort flat ``key: value`` front matter (first block only)."""
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---", 4)
    if end < 0:
        return {}
    meta: dict[str, str] = {}
    for line in text[4:end].splitlines():
        if ":" in line and not line.startswith((" ", "\t", "-")):
            key, _, value = line.partition(":")
            meta[key.strip().lower()] = value.strip().strip("\"'")
    return meta


def _is_private(text: str) -> bool:
    return _front_matter(text).get("private", "").lower() in {"true", "yes", "1"}


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def pack(input_dir: Path = IN_DIR, output_dir: Path = OUT_DIR) -> dict:
    """Copy readable Markdown into ``output_dir`` and write index + manifest."""
    output_dir.mkdir(parents=True, exist_ok=True)
    files: list[dict] = []
    skipped: list[dict] = []
    index_lines: list[str] = ["# Offline reading pack", ""]
    sources = sorted(
        (p for p in input_dir.rglob("*") if p.is_file() and not p.is_symlink()),
        key=lambda p: p.relative_to(input_dir).as_posix(),
    ) if input_dir.is_dir() else []
    for source in sources:
        rel = source.relative_to(input_dir).as_posix()
        data = source.read_bytes()
        if len(data) > MAX_INPUT_BYTES:
            skipped.append({"path": rel, "reason": "exceeds the per-file input cap"})
            continue
        if source.suffix.lower() != ".md":
            skipped.append({"path": rel, "reason": "only Markdown (.md) notes are packed"})
            continue
        text = data.decode("utf-8", errors="replace")
        if _is_private(text):
            skipped.append({"path": rel, "reason": "marked private in front matter"})
            continue
        target = output_dir / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        title = next(
            (line[2:].strip() for line in text.splitlines() if line.startswith("# ")),
            source.stem,
        )
        files.append({
            "path": rel,
            "title": title,
            "sha256": _sha256(data),
            "bytes": len(data),
            "source_sha256": _sha256(data),
        })
        index_lines.append(f"- [{title}]({rel})")
    index_text = "\n".join(index_lines).rstrip() + "\n"
    index_bytes = index_text.encode("utf-8")
    (output_dir / "index.md").write_text(index_text, encoding="utf-8")
    files.append({
        "path": "index.md",
        "title": "Offline reading pack",
        "sha256": _sha256(index_bytes),
        "bytes": len(index_bytes),
        "source_sha256": _sha256(index_bytes),
    })
    files.sort(key=lambda item: item["path"])
    # manifest.json describes the pack files; it does not list itself (the
    # executor receipt hashes it), so its bytes are stable across re-runs.
    manifest = {
        "schema": SCHEMA,
        "files": files,
        "skipped": skipped,
        "totals": {"files": len(files), "bytes": sum(f["bytes"] for f in files)},
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> int:
    manifest = pack()
    print(
        f"reading-pack: packed {manifest['totals']['files']} file(s), "
        f"{manifest['totals']['bytes']} bytes, skipped {len(manifest['skipped'])}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
