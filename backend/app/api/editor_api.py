"""
Editor API — web scraping and document operations for the Markdown editor surface.

POST /api/editor/scrape-web     — fetch URL and extract article text
POST /api/editor/summarize      — AI-powered text summarization
POST /api/editor/save-to-binder — export document to Binder
GET  /api/editor/workspace      — list the persistent workspace tree
*    /api/editor/files          — read/create/update/delete workspace entries
"""
from __future__ import annotations

import logging
from typing import Any

from aiohttp import ClientSession, ClientTimeout, web

log = logging.getLogger("ucore.editor")

#: Upper bound for raw HTML returned by scrape-web (200kB is ample for an
#: article body and keeps the JSON payload bounded).
SCRAPE_HTML_LIMIT = 200_000


async def handle_workspace(request: web.Request) -> web.Response:
    """GET /api/editor/workspace — return the bounded workspace tree."""
    from app.services.workspace_files import list_tree

    try:
        return web.json_response({"tree": list_tree(request.query.get("source", "user"))})
    except ValueError as exc:
        return web.json_response({"error": str(exc)}, status=400)


async def handle_workspace_file(request: web.Request) -> web.Response:
    """Read, create, update, rename, or delete an editor workspace entry."""
    from app.services.workspace_files import (
        WorkspaceConflictError,
        create_entry,
        delete_entry,
        move_entry,
        read_file,
        rename_entry,
        write_file,
    )

    source = request.query.get("source", "user")
    try:
        if request.method == "GET":
            return web.json_response(read_file(source, request.query.get("path", "")))
        body = await request.json()
        source = str(body.get("source") or source)
        if request.method == "POST":
            result = create_entry(
                source,
                str(body.get("parent") or ""),
                str(body.get("name") or ""),
                str(body.get("type") or "file"),
            )
        elif request.method == "PUT":
            path = str(body.get("path") or "")
            if "name" in body:
                result = rename_entry(source, path, str(body.get("name") or ""))
            elif "parent" in body:
                result = move_entry(
                    source, path, str(body.get("parent") or ""),
                    str(body.get("destination_source") or "") or None,
                )
            else:
                result = write_file(
                    source,
                    path,
                    str(body.get("content") or ""),
                    str(body.get("version") or "") or None,
                )
        else:
            result = delete_entry(source, str(body.get("path") or ""))
        return web.json_response(result)
    except WorkspaceConflictError as exc:
        return web.json_response({"error": str(exc), "conflict": True}, status=409)
    except (ValueError, OSError) as exc:
        return web.json_response({"error": str(exc)}, status=400)


async def handle_scrape_web(request: web.Request) -> web.Response:
    """POST /api/editor/scrape-web — fetch and extract article content from a URL.

    Body: { "url": "https://..." }
    Returns: { "title": "...", "description": "...", "text": "...", "url": "...",
               "canonical": "..."|null, "favicon": "..."|null, "site": "..."|null }
    """
    try:
        body = await request.json()
    except Exception:
        return web.json_response({"error": "Invalid JSON body"}, status=400)

    url: str = body.get("url", "").strip()
    if not url or not url.startswith(("http://", "https://")):
        return web.json_response({"error": "Valid 'url' field required"}, status=400)

    try:
        timeout = ClientTimeout(total=10)
        headers = {
            "User-Agent": "Mozilla/5.0 (compatible; uCore-Scraper/1.0)",
            "Accept": "text/html,application/xhtml+xml",
        }
        async with ClientSession(timeout=timeout, headers=headers) as session:
            async with session.get(url) as resp:
                if not resp.ok:
                    return web.json_response(
                        {"error": f"HTTP {resp.status}", "url": url}, status=502
                    )
                html = await resp.text(errors="replace")
    except Exception as e:
        return web.json_response({"error": str(e), "url": url}, status=502)

    title, description, text = _extract_article(html, url)
    canonical, favicon, site = _extract_metadata(html, url)
    return web.json_response({
        "url": url,
        "title": title,
        "description": description,
        "text": text,
        "canonical": canonical,
        "favicon": favicon,
        "site": site,
        # Bounded raw HTML so the client can convert it to formatted
        # markdown (htmlToMarkdown); the old 4k truncation cut most pages
        # before the article body. Convert-and-discard: the raw HTML is
        # never stored in document frontmatter.
        "html": html[:SCRAPE_HTML_LIMIT],
    })


async def handle_summarize(request: web.Request) -> web.Response:
    """POST /api/editor/summarize — AI text summarization.

    Body: { "text": "...", "style": "bullets"|"paragraph" }
    Returns: { "summary": "..." }
    """
    try:
        body = await request.json()
    except Exception:
        return web.json_response({"error": "Invalid JSON body"}, status=400)

    text: str = body.get("text", "").strip()
    if not text:
        return web.json_response({"error": "'text' field required"}, status=400)

    style = body.get("style", "bullets")

    try:
        from app.services.provider_router import ProviderRouter
        router = ProviderRouter()
        prompt = (
            f"Summarize the following text as {'bullet points' if style == 'bullets' else 'a concise paragraph'}. "
            f"Be brief and factual.\n\nText:\n{text[:8000]}"
        )
        summary = await router.complete(prompt, max_tokens=512)
        return web.json_response({"summary": summary})
    except Exception as e:
        log.warning("Summarize error: %s", e)
        # Fallback: extract first few sentences
        sentences = text.split(". ")[:3]
        return web.json_response({"summary": ". ".join(sentences) + ".", "fallback": True})


async def handle_save_to_binder(request: web.Request) -> web.Response:
    """POST /api/editor/save-to-binder — save document to Binder project.

    Body: { "title": "...", "content": "...", "project": "...", "tags": [...] }
    Returns: { "ok": true, "id": "..." }
    """
    try:
        body = await request.json()
    except Exception:
        return web.json_response({"error": "Invalid JSON body"}, status=400)

    title = body.get("title", "Untitled")
    content = body.get("content", "")
    if not content:
        return web.json_response({"error": "'content' field required"}, status=400)

    try:
        import re

        from app.services import library_index

        safe_name = re.sub(r"[^a-zA-Z0-9._ -]+", "-", title).strip() or "document"
        result = library_index.create_workspace_file(
            source="user",
            title=title,
            filename=safe_name,
            binder=body.get("project") or "",
            content=content,
        )
        return web.json_response({
            "ok": True,
            "id": result.get("path"),
            "path": result.get("path"),
            "source": "user",
        })
    except Exception as e:
        log.warning("Save to Binder error: %s", e)
        return web.json_response({"ok": False, "error": str(e)}, status=500)


# ─── HTML extraction helpers ─────────────────────────────────────────


def _extract_article(html: str, url: str) -> tuple[str, str, str]:
    """Extract title, description, and main text from raw HTML without dependencies."""
    import re

    # Title
    title_match = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S)
    og_title = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\'](.*?)["\']', html, re.I)
    title = (og_title.group(1) if og_title else title_match.group(1) if title_match else url).strip()

    # Description
    og_desc = re.search(r'<meta[^>]+(?:property=["\']og:description["\']|name=["\']description["\'])[^>]+content=["\'](.*?)["\']', html, re.I)
    description = og_desc.group(1).strip() if og_desc else ""

    # Body text: strip tags, collapse whitespace
    body_match = re.search(r"<(?:article|main|body)[^>]*>([\s\S]*?)</(?:article|main|body)>", html, re.I)
    raw = body_match.group(1) if body_match else html
    # Remove scripts/styles
    raw = re.sub(r"<(script|style|nav|header|footer|aside)[^>]*>[\s\S]*?</\1>", "", raw, flags=re.I)
    # Strip all tags
    text = re.sub(r"<[^>]+>", " ", raw)
    # Collapse whitespace
    text = re.sub(r"\s{3,}", "\n\n", text).strip()

    return title, description, text[:6000]


def _tag_attrs(tag: str) -> dict[str, str]:
    """Parse attributes out of one HTML tag string (order-independent)."""
    import html as _html
    import re as _re

    attrs: dict[str, str] = {}
    for name, double, single, bare in _re.findall(
        r"""([\w-]+)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'/>]+))""", tag
    ):
        attrs[name.lower()] = _html.unescape(double or single or bare).strip()
    return attrs


def _resolve_url(base: str, href: str) -> str | None:
    """Resolve a possibly-relative href against the page URL."""
    from urllib.parse import urljoin, urlparse

    href = href.strip()
    if not href or href.startswith(("data:", "javascript:")):
        return None
    joined = urljoin(base, href)
    if urlparse(joined).scheme not in ("http", "https"):
        return None
    return joined


def _site_label(url: str) -> str | None:
    """Hostname without a leading ``www.`` — mirrors frontend sourceLabel."""
    from urllib.parse import urlparse

    host = urlparse(url).hostname or ""
    if host.startswith("www."):
        host = host[4:]
    return host or None


def _extract_metadata(html: str, url: str) -> tuple[str | None, str | None, str | None]:
    """Extract canonical URL, favicon and site label from raw HTML.

    Returns ``(canonical, favicon, site)``; each is ``None`` when absent so
    the JSON carries explicit nulls and clients can tell "missing" apart
    from "empty".
    """
    import re

    canonical: str | None = None
    for tag in re.findall(r"<link\b[^>]*>", html, re.I):
        attrs = _tag_attrs(tag)
        if "canonical" in attrs.get("rel", "").lower().split():
            canonical = _resolve_url(url, attrs.get("href", ""))
            if canonical:
                break

    favicon: str | None = None
    # Prefer explicit icon links (shortcut icon / apple-touch-icon are the
    # highest-quality artwork); fall back to the conventional /favicon.ico.
    icon_priority = ("shortcut icon", "icon", "apple-touch-icon", "apple-touch-icon-precomposed")
    candidates: dict[str, str] = {}
    for tag in re.findall(r"<link\b[^>]*>", html, re.I):
        attrs = _tag_attrs(tag)
        rel = " ".join(attrs.get("rel", "").lower().split())
        if not rel or rel == "canonical":
            continue
        if "icon" in rel:
            href = attrs.get("href", "")
            if href:
                candidates.setdefault(rel, href)
    for rel in icon_priority:
        if rel in candidates:
            favicon = _resolve_url(url, candidates[rel])
            if favicon:
                break
    if favicon is None:
        favicon = _resolve_url(url, "/favicon.ico")

    return canonical, favicon, _site_label(url)
