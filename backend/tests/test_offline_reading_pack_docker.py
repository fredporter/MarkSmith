"""A03/C06 live proof: the reviewed reading-pack image through the real executor.

Skipped unless Docker is reachable and the pinned image is present locally
(the executor never pulls; the maintainer builds it from
``packaging/offline-reading-pack``). Proves, end to end and without mocks at
the container seam: preview -> install verify -> real run -> inspected
output bytes -> Binder adoption -> repeat-safe re-run -> data-preserving
uninstall that leaves the adopted Binder output untouched.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from app.core.settings import settings
from app.flow import binder_engine
from app.services.app_catalogue import installer
from app.services.app_catalogue.adoption import adopt_run_output
from app.services.app_catalogue.manifest import find_entry, load_catalogue
from app.services.app_catalogue.runs import AppRunQueue
from tests.test_app_runs import FakeSecretStore

pytestmark = pytest.mark.asyncio


def _docker_ok() -> bool:
    if shutil.which("docker") is None:
        return False
    try:
        return subprocess.run(
            ["docker", "info"], capture_output=True, timeout=20, check=False
        ).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


@pytest.fixture()
def home(monkeypatch: pytest.MonkeyPatch):
    # Sandbox under the configured runtime home, not a hard-coded home-root
    # path: the daemon must see the bind sources, and ~/Code/.udos is shared
    # into Colima (see the A02 Docker test).
    import uuid as _uuid

    root = Path(settings.udos_home) / ".ucore-test-reading-pack" / _uuid.uuid4().hex
    vault = root / "vault"
    vault.mkdir(parents=True)
    monkeypatch.setattr(settings, "udos_home", root / "udos_home")
    monkeypatch.setattr(settings, "vault_root", vault)
    monkeypatch.setattr(settings, "shared_vault_root", root / "shared")
    monkeypatch.setattr(binder_engine, "VAULT_ROOT", vault)
    monkeypatch.setattr(binder_engine, "BINDERS_ROOT", vault / "Binders")
    yield root / "udos_home"
    shutil.rmtree(root, ignore_errors=True)


def _entry() -> dict:
    entry = find_entry(load_catalogue(), "offline-reading-pack")
    assert entry is not None
    return entry


def _image_present() -> bool:
    if shutil.which("docker") is None:
        return False
    image = _entry()["execution"]["image"]
    try:
        return subprocess.run(
            ["docker", "image", "inspect", image], capture_output=True, timeout=30, check=False
        ).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


@pytest.mark.skipif(not _docker_ok(), reason="Docker daemon not reachable")
@pytest.mark.skipif(not _image_present(), reason="pinned reading-pack image not built locally")
async def test_preview_install_run_adopt_repeat_uninstall_preserves_output(home: Path):
    entry = _entry()
    # Preview, execute, inspect actual output.
    preview = installer.preview(entry)
    assert preview["artifact"]["matches_catalogue"] is True
    installed = installer.install(entry)
    assert installed["success"] is True
    binder_engine.create_binder("reading", "Reading Pack", "Offline reading")

    vault = Path(settings.vault_root)
    note = vault / "note.md"
    note.write_text("# Hello Links\n\nA useful offline note.\n", encoding="utf-8")

    queue = AppRunQueue(
        home.parent / "app-runs.db", secret_store=FakeSecretStore(),
        entry_provider=lambda app_id: entry,
        verify_provider=lambda e: {"state": "ready"},
    )
    job = await queue.enqueue(
        "offline-reading-pack", inputs=[{"mount": "input", "path": str(note)}]
    )
    done = await queue.process_next()
    assert done["state"] == "completed", (
        f"{done['error']} logs={queue.read_logs(job['id'])['lines']!r}"
    )
    output_dir = home / "runtime" / "apps" / "runs" / job["id"] / "output"
    assert (output_dir / "note.md").read_text(encoding="utf-8").startswith("# Hello Links")
    assert "note.md" in (output_dir / "index.md").read_text(encoding="utf-8")
    assert (output_dir / "manifest.json").is_file()

    # Link the result to a Binder, then repeat safely (no duplicate bytes,
    # no duplicate provenance rows).
    adopted = adopt_run_output(
        queue, app_id="offline-reading-pack", run_id=job["id"], binder_id="reading"
    )
    assert adopted["totals"]["files"] >= 2
    dest = (
        binder_engine.get_binder_documents_dir("reading")
        / "offline-reading-pack" / job["id"] / "index.md"
    )
    adopted_bytes = dest.read_bytes()
    again = adopt_run_output(
        queue, app_id="offline-reading-pack", run_id=job["id"], binder_id="reading"
    )
    assert all(f["already_adopted"] for f in again["files"])

    # Repeat the whole run: deterministic output, second run adopts separately.
    job2 = await queue.enqueue(
        "offline-reading-pack", inputs=[{"mount": "input", "path": str(note)}]
    )
    done2 = await queue.process_next()
    assert done2["state"] == "completed"
    out2 = home / "runtime" / "apps" / "runs" / job2["id"] / "output"
    assert (out2 / "index.md").read_bytes() == (output_dir / "index.md").read_bytes()

    # Uninstall without deleting user output.
    result = installer.uninstall(entry)
    assert result["removed"] is True
    assert dest.read_bytes() == adopted_bytes
    assert installer.status(entry)["active"] is None
