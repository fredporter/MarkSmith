"""External maintainer static-doc build helpers and historical status reads.

Runtime deployment is retired. Building requires an explicit destination chosen
by external tooling; ordinary uCore publication uses user-owned export routes.
"""

from __future__ import annotations

import html
import json
import re
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.core.logging import log
from app.core.settings import settings

SITE_ROOT = settings.public_vault_root / "doc-sites" / "udos-docs"
STATUS_FILE = "publish.json"

SITE_TITLE = "uDos Documentation"
SITE_DESCRIPTION = (
    "Component documentation for the uDos ecosystem, mirrored from in-repo docs/ directories."
)


# ─── Markdown rendering (stdlib only) ─────────────────────────────

_INLINE = (
    (re.compile(r"\*\*(.+?)\*\*"), r"<strong>\1</strong>"),
    (re.compile(r"`([^`\n]+)`"), r"<code>\1</code>"),
    (re.compile(r"\*([^*\n]+)\*"), r"<em>\1</em>"),
    (re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)"), r'<a href="\2">\1</a>'),
)


def _inline(text: str) -> str:
    for pattern, repl in _INLINE:
        text = pattern.sub(repl, text)
    return text


def markdown_to_html(md: str) -> str:
    """Render a small, safe subset of Markdown to HTML."""
    lines = md.split("\n")
    out: list[str] = []
    in_code = False
    code_buf: list[str] = []
    list_buf: list[str] = []
    para_buf: list[str] = []

    def flush_para() -> None:
        nonlocal para_buf
        if para_buf:
            out.append("<p>" + " ".join(_inline(p) for p in para_buf) + "</p>")
            para_buf = []

    def flush_list() -> None:
        nonlocal list_buf
        if list_buf:
            out.append("<ul>" + "".join(f"<li>{_inline(i)}</li>" for i in list_buf) + "</ul>")
            list_buf = []

    for line in lines:
        if line.strip().startswith("```"):
            flush_para()
            flush_list()
            if in_code:
                out.append("<pre><code>" + html.escape("\n".join(code_buf)) + "</code></pre>")
                code_buf = []
            in_code = not in_code
            continue
        if in_code:
            code_buf.append(line)
            continue

        stripped = line.strip()
        if not stripped:
            flush_para()
            flush_list()
            continue

        heading = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if heading:
            flush_para()
            flush_list()
            level = len(heading.group(1))
            out.append(f"<h{level}>{_inline(heading.group(2))}</h{level}>")
            continue

        if re.match(r"^[-*+]\s+", stripped):
            flush_para()
            list_buf.append(stripped[2:].strip())
            continue

        if stripped.startswith("&gt; ") or stripped.startswith("> "):
            flush_para()
            flush_list()
            out.append(f"<blockquote>{_inline(stripped[2:].strip())}</blockquote>")
            continue

        para_buf.append(line.strip())

    flush_para()
    flush_list()
    if in_code and code_buf:
        out.append("<pre><code>" + html.escape("\n".join(code_buf)) + "</code></pre>")
    return "\n".join(out)


# ─── Static site generation ───────────────────────────────────────


# Reader controls (Ross adoption): drab 8.0.4 share/fullscreen/wakelock
# + USX theme/zoom, assets copied by build_site. Published pages only.
_READER_TOOLS = (
    '<div class="usx-reader-tools" role="toolbar" aria-label="Reader controls">'
    '<drab-share><button type="button" data-trigger>'
    '<span data-content>Share</span><template data-swap>Copied</template>'
    "</button></drab-share>"
    '<drab-fullscreen><button type="button" data-trigger>Fullscreen</button>'
    "</drab-fullscreen>"
    '<drab-wakelock auto-lock><button type="button" data-trigger '
    'aria-pressed="false">Keep awake</button></drab-wakelock>'
    '<button type="button" class="pub-theme-toggle" data-usx-theme-toggle aria-pressed="false" aria-label="Switch to dark theme"><svg class="pub-icon-moon" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 13.5A8.5 8.5 0 1 1 10.5 4a7 7 0 0 0 9.5 9.5z"/></svg><svg class="pub-icon-sun" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg></button>'
    '<button type="button" data-usx-zoom="-1" aria-label="Smaller text">A&minus;</button>'
    '<button type="button" data-usx-zoom="0" aria-label="Reset text size">A</button>'
    '<button type="button" data-usx-zoom="1" aria-label="Larger text">A+</button>'
    "</div>"
)


def _page(title: str, body: str, crumb: str = "") -> str:
    header = (
        '<header class="site-header">'
        f'<a class="site-home" href="/udos-docs/">uDos Docs</a>'
        f'<span class="site-crumb">{html.escape(crumb)}</span>'
        "</header>"
    )
    return (
        '<!DOCTYPE html><html lang="en"><head>'
        f'<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{html.escape(title)} — {html.escape(SITE_TITLE)}</title>"
        '<link rel="stylesheet" href="/udos-docs/assets/style.css">'
        '</head><body class="usx-reader">'
        f'{header}{_READER_TOOLS}'
        f'<main class="site-main usx-article usx-prose">{body}</main>'
        '<footer class="site-footer">Generated by uCore docs-publish.</footer>'
        '<script type="module" src="/udos-docs/assets/reader/reader-controls.js"></script>'
        "</body></html>"
    )


def _css() -> str:
    """The ONE canonical USX stylesheet (docs/USX-STYLESHEET.md).

    Published articles ship the exact bundle bytes MarkSmith and Public
    use — tokens, card catalogue, LHS reader, sidebar and prose — never
    a forked palette. Regenerate via packages/usx-tokens/scripts/
    build_usx_css.py.
    """
    bundle = Path(__file__).resolve().parents[3] / "packages" / "usx-tokens" / "usx.css"
    return bundle.read_text(encoding="utf-8")


def _slug(path: str) -> str:
    return re.sub(r"[^a-zA-Z0-9._/-]+", "-", path)


def build_site(mirror_root: Path | None = None, site_root: Path | None = None) -> dict[str, Any]:
    """Build the static site from the mirror. Returns status summary."""
    mirror = mirror_root or (settings.udos_home / "docs-mirror")
    if site_root is None:
        raise ValueError("External documentation builds require an explicit output directory")
    root = site_root

    index_file = mirror / "_mirror.json"
    if not index_file.exists():
        return {"status": "error", "error": f"Mirror index missing: {index_file}"}

    index = json.loads(index_file.read_text(encoding="utf-8"))
    entries = index.get("entries", [])

    docs_dir = root / "docs"
    assets_dir = root / "assets"
    docs_dir.mkdir(parents=True, exist_ok=True)
    assets_dir.mkdir(parents=True, exist_ok=True)

    # Reader JS assets (drab vendored subset + USX controls), byte copies.
    reader_src = (Path(__file__).resolve().parents[3]
                  / "packages" / "usx-tokens" / "reader")
    for src in [reader_src / "reader-controls.js",
                *sorted((reader_src / "vendor" / "drab").rglob("*.js"))]:
        dest = assets_dir / "reader" / src.relative_to(reader_src)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)

    # Copy raw markdown for each repo.
    by_repo: dict[str, list[dict[str, Any]]] = {}
    for entry in entries:
        repo = entry.get("source_repo", "?")
        by_repo.setdefault(repo, []).append(entry)

    rendered = 0
    for repo, repo_entries in sorted(by_repo.items()):
        repo_dir = docs_dir / repo
        repo_dir.mkdir(parents=True, exist_ok=True)
        repo_rows: list[str] = []
        for entry in sorted(repo_entries, key=lambda e: str(e.get("source_path", "")).lower()):
            src = mirror / entry["mirrored_path"]
            if not src.is_file():
                continue
            rel = entry["source_path"]
            rel_html = rel[:-3] + ".html" if rel.endswith(".md") else rel + ".html"

            # Raw markdown copy.
            dest_md = docs_dir / repo / rel
            dest_md.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest_md)

            # Rendered HTML page.
            content = src.read_text(encoding="utf-8", errors="replace")
            body = markdown_to_html(content)
            page = _page(rel, body, f"{repo} / {rel}")
            dest_html = docs_dir / repo / rel_html
            dest_html.parent.mkdir(parents=True, exist_ok=True)
            dest_html.write_text(page, encoding="utf-8")
            rendered += 1

            repo_rows.append(
                f'<a class="doc-row" href="/udos-docs/docs/{repo}/{_slug(rel_html)}">'
                f"<code>{_slug(rel)}</code>{html.escape(rel)}</a>"
            )

        repo_page = _page(
            f"{repo} — {len(repo_rows)} docs",
            f'<h1>{repo}</h1><p class="meta">{len(repo_rows)} documents</p>' + "\n".join(repo_rows),
            repo,
        )
        (docs_dir / repo / "index.html").write_text(repo_page, encoding="utf-8")

    # Home page.
    repo_cards = []
    for repo, repo_entries in sorted(by_repo.items()):
        repo_cards.append(
            f'<a class="repo-card" href="/udos-docs/docs/{_slug(repo)}/">'
            f"<strong>{html.escape(repo)}</strong>"
            f'<span class="meta"> · {len(repo_entries)} docs</span></a>'
        )
    home = _page(
        SITE_TITLE,
        f"<h1>{SITE_TITLE}</h1><p>{SITE_DESCRIPTION}</p>"
        f'<p class="meta">Mirrored at {index.get("synced_at", "?")} · {len(entries)} files</p>'
        + "\n".join(repo_cards),
    )
    (root / "index.html").write_text(home, encoding="utf-8")

    (assets_dir / "style.css").write_text(_css(), encoding="utf-8")

    # Keep deploy credentials out of the generated site.
    (root / ".gitignore").write_text(".deploy-remote\n", encoding="utf-8")

    # Sitemap.
    sitemap_rows = ['<li><a href="/udos-docs/">Home</a></li>']
    for repo in sorted(by_repo):
        sitemap_rows.append(
            f'<li><a href="/udos-docs/docs/{_slug(repo)}/">{html.escape(repo)}</a></li>'
        )
    (root / "sitemap.html").write_text(
        _page("Sitemap", "<h1>Sitemap</h1><ul>" + "".join(sitemap_rows) + "</ul>"),
        encoding="utf-8",
    )

    built_at = datetime.now(UTC).isoformat()
    status = {
        "status": "ok",
        "built_at": built_at,
        "site_root": str(root),
        "total_files": len(entries),
        "rendered_pages": rendered,
        "repos": {repo: len(items) for repo, items in sorted(by_repo.items())},
    }
    (root / STATUS_FILE).write_text(json.dumps(status, indent=2), encoding="utf-8")
    log.info("Docs site built: %d pages at %s", rendered, root)
    return status


def publish_status(site_root: Path | None = None) -> dict[str, Any]:
    """Return the last publish status."""
    root = site_root or SITE_ROOT
    path = root / STATUS_FILE
    if not path.exists():
        return {"status": "not-built", "site_root": str(root)}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {"status": "error", "site_root": str(root)}


def deploy_site(site_root: Path | None = None) -> dict[str, Any]:
    """Retired compatibility call; never initialise Git or push a remote."""
    return {"deployed": False, "error": "runtime_deployment_retired", "owner": "external-development"}
