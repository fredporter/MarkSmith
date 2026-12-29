"""uCore test configuration."""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

import pytest

# Ensure backend/ and repo root are on sys.path
BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

# SnackMachine is a sibling product. Prefer an explicit path, then the CI
# checkout, then the local family checkout. Tests that import snackbar
# still fail closed when none of those exist.
_SNACKBAR_CANDIDATES = (
    Path(os.environ["UCORE_SNACKBAR_PATH"]).expanduser()
    if os.environ.get("UCORE_SNACKBAR_PATH")
    else None,
    REPO_ROOT / "external" / "SnackMachine",
    REPO_ROOT.parent / "SnackMachine",
)
for _snackbar_root in _SNACKBAR_CANDIDATES:
    if _snackbar_root is not None and (_snackbar_root / "snackbar").is_dir():
        if str(_snackbar_root) not in sys.path:
            sys.path.insert(0, str(_snackbar_root))
        break


def _snackbar_available() -> bool:
    try:
        import snackbar  # noqa: F401
    except ImportError:
        return False
    return True


def pytest_ignore_collect(collection_path, config):
    """SnackMachine is a private sibling. CI cannot check it out with GITHUB_TOKEN.

    Tests that import it run on a machine that has the checkout, and stay
    uncollected where the package is absent.
    """
    path = Path(str(collection_path))
    if path.suffix != ".py" or _snackbar_available():
        return False
    try:
        source = path.read_text(encoding="utf-8")
    except OSError:
        return False
    # Match the sibling package only. Host module `app.core.snackbar` stays collected.
    if re.search(r"(?m)^\s*(?:from|import)\s+snackbar(?:\.|\s|$)", source):
        return True
    # These host modules import SnackMachine at module level, so collecting a test
    # that imports them fails before any test runs.
    dependent = r"snacks|connections_api|apps_api|publish_api|executables_api|executable_registry"
    return re.search(
        rf"(?m)^\s*(?:from|import)\s+(?:app\.)?(?:api\.(?:{dependent})|services\.executable_registry)\b"
        rf"|^\s*from\s+app\.(?:api|services)\s+import\s+[^\n]*\b(?:{dependent})\b",
        source,
    ) is not None

# Job-level vault roots are deployment configuration, not test input. CI sets
# UDOS_VAULT_ROOT/UDOS_SHARED_ROOT/UDOS_PUBLIC_ROOT for the whole backend job;
# left in place they silently outrank fixtures that pin tmp_path roots (the
# personal-vault alias is UDOS_VAULT_ROOT first, so UDOS_USER_VAULT_ROOT never
# wins). Drop them per test; tests that exercise env precedence set what they
# need via monkeypatch before constructing Settings().
_VAULT_ENV_NAMES = (
    "UDOS_VAULT_ROOT",
    "UDOS_USER_VAULT_ROOT",
    "UDOS_SHARED_ROOT",
    "UDOS_PUBLIC_ROOT",
)


@pytest.fixture(autouse=True)
def _isolate_vault_root_env(monkeypatch):
    for name in _VAULT_ENV_NAMES:
        monkeypatch.delenv(name, raising=False)
    yield


@pytest.fixture(scope="session", autouse=True)
def register_test_hello_world_skill():
    """Provide the documented hello-world API fixture without shipping it."""
    from app.skills import registry
    from app.skills.base import BaseSkill, SkillMeta, SkillParam

    class HelloWorldTestSkill(BaseSkill):
        meta = SkillMeta(
            id="hello-world",
            name="Hello World test fixture",
            category="general",
            params=[SkillParam(name="name", required=False, default="World")],
        )

        async def run(self, **kwargs) -> dict:
            return {
                "success": True,
                "message": f"Hello, {kwargs.get('name', 'World')}!",
            }

    previous_registry = registry._registry
    previous_loaded = registry._loaded
    registry._registry = registry._discover()
    registry._registry["hello-world"] = HelloWorldTestSkill()
    registry._loaded = True
    yield
    registry._registry = previous_registry
    registry._loaded = previous_loaded
