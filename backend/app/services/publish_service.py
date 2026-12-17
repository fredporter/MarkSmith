"""Publishing Service — Local First Library Delivery.

Reads the binder section from the shared-vault fixture
(``settings.shared_vault_root / "fixtures" / "fixture.json"`` —
``~/Documents/Shared/fixtures/fixture.json`` by default), validates fixture
existence, strips private front-matter, and invokes the uCore publishing
compiler to generate offline Tomb bundles.
"""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any, Dict, Optional

from app.core.settings import settings

log = logging.getLogger("ucore.publish_service")

FIXTURE_PATH = settings.shared_vault_root / "fixtures" / "fixture.json"
DEFAULT_TOMB_OUTPUT = settings.udos_home / "tombs" / "library"

#: Private front-matter keys that must never reach a compiled Tomb
#: (plan S4). Stripping happens *before* compile — the compiler never
#: sees these values, and no post-hoc rewrite of its output is needed.
PRIVATE_FRONTMATTER_KEYS = ("private_author_key",)

_FRONTMATTER_RE = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)


def strip_private_frontmatter(markdown: str) -> str:
    """Remove private keys from a leading YAML front-matter block.

    Only the leading block is touched; bodies are returned unchanged.
    Relative links and all other front-matter lines are preserved.
    """
    match = _FRONTMATTER_RE.match(markdown)
    if not match:
        return markdown
    kept = [
        line
        for line in match.group(1).splitlines()
        if not any(
            line.lstrip().startswith(f"{key}:") for key in PRIVATE_FRONTMATTER_KEYS
        )
    ]
    return "---\n" + "\n".join(kept) + "\n---\n" + markdown[match.end():]


def load_fixture_binder() -> Dict[str, Any]:
    """Load and verify the shared-vault fixture (``FIXTURE_PATH``), returning the binder dict."""
    if not FIXTURE_PATH.exists():
        raise FileNotFoundError(f"Required fixture not found at {FIXTURE_PATH}")

    try:
        data = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    except Exception as e:
        raise ValueError(f"Failed to parse JSON fixture at {FIXTURE_PATH}: {e}")

    binder = data.get("binder")
    if not binder or not isinstance(binder, dict):
        raise ValueError(f"Invalid or missing 'binder' section in fixture at {FIXTURE_PATH}")

    return binder


def compile_binder_to_tomb(output_dir: Optional[Path] = None) -> Dict[str, Any]:
    """Read binder from fixture, compile documents stripping private front-matter, and generate Tomb bundle."""
    binder = load_fixture_binder()

    target_dir = Path(output_dir) if output_dir else DEFAULT_TOMB_OUTPUT
    target_dir.mkdir(parents=True, exist_ok=True)

    title = binder.get("title", "Oakhaven Sanctuary Field Guide")
    edition_num = binder.get("edition_num", 1)
    documents = binder.get("documents", [])

    if not documents:
        raise ValueError("Binder contains no documents to publish")

    # Combine document contents or compile primary document
    # Using the compiler from udos_publishing
    import sys
    publishing_path = settings.udos_root / "PublishSmith"
    if str(publishing_path) not in sys.path:
        sys.path.append(str(publishing_path))

    from udos_publishing.src.compiler import compile_edition_to_static

    # Strip private front-matter *before* compile (plan S4): the compiler
    # never receives private_author_key or any absolute private path it
    # might otherwise copy into the Tomb.
    combined_md_parts = [
        strip_private_frontmatter(str(doc.get("content", "") or "")) for doc in documents
    ]

    full_markdown = "\n\n---\n\n".join(combined_md_parts)

    receipt = compile_edition_to_static(
        edition_markdown=full_markdown,
        title=title,
        edition_num=edition_num,
        output_dir=target_dir,
    )

    return {
        "type": "publish_result",
        "binder_id": binder.get("binder_id"),
        "title": title,
        "tomb_path": str(target_dir),
        "receipt": receipt,
    }


def studio_media(*, attachment=None, term="", page=1):
    """Only public preview fields or a freshly approved figure cross this boundary."""
    import sys
    path = str(settings.udos_root / "PublishSmith")
    if path not in sys.path:
        sys.path.append(path)
    from udos_publishing.src.media_studio import approved, search
    from udos_publishing.src.social_html import image

    if attachment is None:
        return search(term, page)
    # Prevent template evaluation of captions in Jekyll.
    return image(approved(attachment)).replace("{", "&#123;").replace("}", "&#125;")
