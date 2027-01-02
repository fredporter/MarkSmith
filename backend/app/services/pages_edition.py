"""Minimal GitHub Pages prose edition for MarkSmith.

Vault markdown → PublishSmith tier check (fail-closed) → clean edition
(strip private frontmatter and local paths) → USX gh-pages-edition
template + .nojekyll → human receipt with hashes.

One renderer: ``docs_publish.markdown_to_html``. No auto-publish, no
schedule, no git push.
"""

from __future__ import annotations

import hashlib
import html
import json
import re
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.services.content_tiers import (
    TIER_PUBLISHED_CLOUD_MIRRORED_LOCALLY,
    ContentTierError,
    is_publishable,
    tier_from_markdown,
)
from app.services.docs_publish import markdown_to_html

REPO_ROOT = Path(__file__).resolve().parents[3]
TEMPLATE_DIR = REPO_ROOT / "packages" / "usx-tokens" / "templates" / "gh-pages-edition"

PRIVATE_FRONTMATTER_KEYS = (
    "private_author_key",
    "vault_path",
    "local_path",
    "source_path",
    "abs_path",
    "workspace_path",
    "home",
)

_FRONTMATTER_RE = re.compile(r"\A---\n(.*?)\n---\n?", re.DOTALL)
_LOCAL_PATH_RE = re.compile(
    r"(?:/Users/[^\s)\"']+|~/[^\s)\"']+|file://[^\s)\"']+|[A-Za-z]:\\[^\s)\"']+)"
)


class PagesEditionError(ValueError):
    """Raised when a Pages edition cannot be compiled."""


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def strip_private_frontmatter(markdown: str) -> str:
    match = _FRONTMATTER_RE.match(markdown)
    if not match:
        return markdown
    kept = []
    for line in match.group(1).splitlines():
        key = line.split(":", 1)[0].strip()
        if key in PRIVATE_FRONTMATTER_KEYS:
            continue
        kept.append(line)
    body = markdown[match.end():]
    if not kept:
        return body
    return "---\n" + "\n".join(kept) + "\n---\n" + body


def strip_local_paths(text: str) -> str:
    return _LOCAL_PATH_RE.sub("[local path removed]", text)


def assert_publishable_markdown(markdown: str) -> str:
    try:
        tier = tier_from_markdown(markdown, context="vault prose")
    except ContentTierError as exc:
        raise PagesEditionError(str(exc)) from exc
    if not is_publishable(tier):
        raise PagesEditionError(
            f"vault prose tier is {tier}; local-only content stays local"
        )
    return TIER_PUBLISHED_CLOUD_MIRRORED_LOCALLY


def _title_from_markdown(markdown: str, fallback: str) -> str:
    match = _FRONTMATTER_RE.match(markdown)
    if match:
        for line in match.group(1).splitlines():
            if line.startswith("title:"):
                value = line.split(":", 1)[1].strip().strip("\"'")
                if value:
                    return value
    heading = re.search(r"^#\s+(.+)$", markdown, re.M)
    if heading:
        return heading.group(1).strip()
    return fallback


def _body_without_frontmatter(markdown: str) -> str:
    match = _FRONTMATTER_RE.match(markdown)
    return markdown[match.end():] if match else markdown


def _render_index(title: str, body_html: str) -> str:
    template = (TEMPLATE_DIR / "index.html").read_text(encoding="utf-8")
    safe_title = html.escape(title)
    article = (
        f'      <h1>{safe_title}</h1>\n'
        f'      <div class="usx-prose">\n{body_html}\n      </div>'
    )
    rendered = template.replace("<title>Edition title</title>", f"<title>{safe_title}</title>")
    rendered = rendered.replace("<h1>Edition title</h1>", f"<h1>{safe_title}</h1>", 1)
    start = rendered.find('<article class="usx-article usx-prose" id="article">')
    end = rendered.find("</article>", start)
    if start < 0 or end < 0:
        raise PagesEditionError("gh-pages-edition template is missing the article slot")
    tools_end = rendered.find("</div>", rendered.find("usx-reader-tools", start))
    insert_at = tools_end + len("</div>") if tools_end > start else start
    rendered = rendered[:insert_at] + "\n" + article + "\n    " + rendered[end:]
    return rendered


def compile_pages_edition(
    markdown: str,
    destination: Path,
    *,
    title: str | None = None,
) -> dict[str, Any]:
    """Write a reviewable Pages tree. Does not publish or schedule."""
    if not markdown.strip():
        raise PagesEditionError("markdown is required")
    tier = assert_publishable_markdown(markdown)
    cleaned = strip_local_paths(strip_private_frontmatter(markdown))
    if _LOCAL_PATH_RE.search(cleaned):
        raise PagesEditionError("local paths remain after cleaning; refusing to publish")
    edition_title = title or _title_from_markdown(cleaned, "Untitled")
    body_html = markdown_to_html(_body_without_frontmatter(cleaned))

    dest = Path(destination)
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    shutil.copytree(TEMPLATE_DIR, dest, dirs_exist_ok=True)
    if not (dest / ".nojekyll").exists():
        (dest / ".nojekyll").write_text("", encoding="utf-8")

    index_html = _render_index(edition_title, body_html)
    (dest / "index.html").write_text(index_html, encoding="utf-8")

    files = {}
    for path in sorted(dest.rglob("*")):
        if path.is_file() and path.name != "receipt.json":
            rel = str(path.relative_to(dest))
            files[rel] = sha256_bytes(path.read_bytes())

    receipt = {
        "schema": "marksmith.pages-edition-receipt/1",
        "title": edition_title,
        "tier": tier,
        "renderer": "docs_publish.markdown_to_html",
        "reviewed": False,
        "auto_publish": False,
        "created_at": datetime.now(UTC).isoformat(),
        "destination": str(dest),
        "files": files,
        "index_sha256": files.get("index.html"),
    }
    receipt_bytes = (json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode("utf-8")
    (dest / "receipt.json").write_bytes(receipt_bytes)
    receipt["receipt_sha256"] = sha256_bytes(receipt_bytes)
    return receipt
