"""Canonical Documentation registry loader + Recipe 4 landing face.

One synced registry (documentation_registry.toml, shipped in git)
covering every published library. Hosts mirror it, so the catalogue
answer is the same on everland/agentdigital/wonderland; a library not
present on a host is listed ``available: false``, never absent.
"""
from __future__ import annotations

import html
import os
import tomllib
from pathlib import Path
from typing import Any, Callable

REGISTRY_PATH = Path(__file__).with_name("documentation_registry.toml")
SCHEMA = "udos.documentation-registry/1"
TIER_LABELS = {
    "published-cloud": "Published · mirrored locally · offline-ready",
    "local-only": "Local only · home network",
}
_BINDER_SKIP = {"Memory", "Sandbox", "Trash", "index"}


def load_registry(path: Path | None = None) -> dict[str, Any]:
    override = os.environ.get("MARKSMITH_DOCUMENTATION_REGISTRY")
    chosen = path or (Path(override).expanduser() if override else REGISTRY_PATH)
    data = tomllib.loads(chosen.read_text(encoding="utf-8"))
    if data.get("schema") != SCHEMA:
        raise ValueError(f"documentation registry schema must be {SCHEMA}")
    data["_path"] = str(chosen)
    return data


def _count_md(root: Path) -> int:
    if root.is_file():
        return 1
    if not root.is_dir():
        return 0
    return sum(1 for p in root.rglob("*.md")
               if not any(part.startswith(".") for part in p.relative_to(root).parts))


def expand_registry(registry: dict[str, Any], *, public_root: Path,
                    vault_root: Path, code_root: Path, host: str,
                    published_url: Callable[..., str],
                    funnel_url: Callable[..., str],
                    mirror_receipt: Callable[[str], Any]) -> list[dict[str, Any]]:
    """Expand registry entries against this host's roots (same ids everywhere)."""
    roots = {"{public}": public_root, "{vault}": vault_root,
             "{code}": code_root, "{home}": Path.home()}

    def resolve(template: str) -> Path:
        for token, root in roots.items():
            if template.startswith(token):
                rest = template[len(token):].lstrip("/")
                return root / rest if rest else root
        return Path(template).expanduser()

    def entry(**fields: Any) -> dict[str, Any]:
        tier = fields.setdefault("tier", "local-only")
        fields.setdefault("tier_label", TIER_LABELS[tier])
        fields.setdefault("read_only", True)
        fields.setdefault("source", "public")
        fields.setdefault("article", "")
        fields.setdefault("mirror_receipt", None)
        fields.setdefault("available", True)
        if "published_url" not in fields:
            fields["published_url"] = (
                published_url(fields["article"], fields["source"])
                if tier == "published-cloud" and fields["article"] else None)
            if fields["published_url"]:
                fields["funnel_url"] = funnel_url(fields["article"], fields["source"])
        return fields

    libraries: list[dict[str, Any]] = []
    for spec in registry.get("library", []):
        kind = spec.get("kind", "library")
        path = resolve(spec.get("path", "")) if spec.get("path") else Path()
        if kind == "public-roots":
            overrides = spec.get("tier_overrides", {})
            names = list(spec.get("known", []))
            if path.is_dir():
                names += [c.name for c in sorted(path.iterdir(), key=lambda p: p.name.lower())
                          if c.is_dir() and not c.name.startswith((".", "_", "#"))
                          and c.name not in names]
            for name in names:
                child = path / name
                tier = overrides.get(name, "local-only")
                libraries.append(entry(
                    id=name, name=name.replace("-", " ").replace("_", " ").title(),
                    path=str(child), article=f"{name}/", documents=_count_md(child),
                    owner="Wizard" if name == "global-knowledge" else "home network",
                    tier=tier, kind="wiki" if name == "global-knowledge" else "library",
                    available=child.is_dir(), host_local=name not in spec.get("known", []),
                    mirror_receipt=mirror_receipt(name)))
        elif kind == "binders":
            overrides = spec.get("tier_overrides", {})
            names = list(spec.get("known", []))
            if path.is_dir():
                names += [c.name for c in sorted(path.iterdir(), key=lambda p: p.name.lower())
                          if c.is_dir() and not c.name.startswith((".", "_"))
                          and c.name not in _BINDER_SKIP and c.name not in names]
            for name in names:
                child = path / name
                libraries.append(entry(
                    id=f"binder-{name}",
                    name=f"{name.replace('-', ' ').title()} binder",
                    path=str(child), article=f"{name}/", source="vault",
                    documents=_count_md(child), owner="Fred", kind="binder",
                    tier=overrides.get(name, "local-only"),
                    available=child.is_dir(),
                    host_local=name not in spec.get("known", [])))
        elif kind in ("feedmachine-spaces", "feedmachine-space-feeds"):
            workspaces = []
            if path.is_file():
                try:
                    workspaces = tomllib.loads(
                        path.read_text(encoding="utf-8")).get("workspace", [])
                except (OSError, tomllib.TOMLDecodeError):
                    workspaces = []
            if not workspaces:  # same ids on hosts without FeedMachine
                workspaces = [{"slug": s, "display_name": s, "kind": "social"}
                              for s in ("fredporter", "fitzroysttheatre",
                                        "grindr-musical", "baby-shark")]
            for ws in workspaces:
                slug = ws.get("slug") or ws.get("id", "")
                if not slug or slug == "wizard":  # dev config-only, not a Space
                    continue
                cloud = ws.get("cloudflare", {})
                feed = ws.get("feed", {})
                if kind == "feedmachine-spaces":
                    live = cloud.get("status") == "live"
                    libraries.append(entry(
                        id=f"space-{slug}",
                        name=f"{ws.get('display_name', slug)} — CogSocial Space",
                        path=str(path), article="", source="feedmachine",
                        documents=0, owner="home network", kind="space",
                        tier="published-cloud" if live else "local-only",
                        status=cloud.get("status", "pending"),
                        drafts_only=bool(ws.get("drafts_only", True)),
                        available=path.is_file(),
                        published_url=cloud.get("worker_url") or None))
                else:
                    published = bool(feed.get("publish_enabled") and feed.get("public_url"))
                    libraries.append(entry(
                        id=f"space-feed-{slug}",
                        name=f"{feed.get('title') or ws.get('display_name', slug)} — Space feed",
                        path=str(path), article="", source="feedmachine",
                        documents=0, owner="home network", kind="space-feed",
                        tier="published-cloud" if published else "local-only",
                        status="published" if published else "not-yet-published",
                        available=path.is_file(),
                        published_url=feed.get("public_url") or None))
        elif kind == "feeds":
            subs = 0
            if path.is_file():
                subs = sum(1 for line in path.read_text(
                    encoding="utf-8", errors="replace").splitlines()
                    if line.strip() and not line.strip().startswith("#"))
            libraries.append(entry(
                id=spec["id"], name=spec["name"], path=str(path), article="",
                source=spec.get("source", "feedmachine"), documents=subs,
                subscriptions=subs, owner=spec.get("owner", "home network"),
                kind=kind, tier=spec.get("tier", "local-only"),
                available=path.is_file(), published_url=None))
        elif kind == "depot-installers":
            shelves = []
            if path.is_dir():
                shelves = [{"id": c.name,
                            "name": c.name.replace("-", " ").title(),
                            "items": sum(1 for p in c.iterdir()
                                         if not p.name.startswith("."))}
                           for c in sorted(path.iterdir(), key=lambda p: p.name.lower())
                           if c.is_dir() and not c.name.startswith((".", "_"))]
            libraries.append(entry(
                id=spec["id"], name=spec["name"], path=str(path), article="",
                documents=sum(s["items"] for s in shelves), shelves=shelves,
                owner=spec.get("owner", "home network"), kind=kind,
                tier="local-only", available=path.is_dir(),
                published_url=None, mirror_receipt=mirror_receipt("depot")))
        else:
            url = spec.get("url")
            fields: dict[str, Any] = dict(
                id=spec["id"], name=spec["name"], path=str(path),
                article=spec.get("article", ""),
                documents=0 if kind == "service" else _count_md(path),
                owner=spec.get("owner", "Wizard"), kind=kind,
                tier=spec.get("tier", "local-only"),
                source=spec.get("source", "public"),
                available=path.exists())
            if url:
                fields["published_url"] = url.replace("{host}", host)
            if spec.get("external"):
                fields["external"] = True
                fields["editions_url"] = spec.get("editions_url")
                fields["editions_status"] = spec.get("editions_status")
                fields["funnel_url"] = funnel_url(spec.get("article", "editions/"))
                fields["mirror_receipt"] = mirror_receipt("editions")
            libraries.append(entry(**fields))
    return libraries


_GROUPS = (
    ("Libraries", {"wiki", "library", "guide", "binder"}),
    ("Editions", {"editions", "published-output"}),
    ("Spaces", {"space"}),
    ("Feeds", {"feeds", "space-feed"}),
    ("Product documentation", {"product-docs"}),
    ("Local services", {"service", "depot-installers"}),
)

_THEME_SCRIPT = (
    "<script>(()=>{const r=document.documentElement,"
    "b=document.querySelector('[data-usx-theme-toggle]');"
    "const sys=matchMedia('(prefers-color-scheme: dark)');"
    "try{const s=localStorage.getItem('usx-reader-theme');if(s)r.dataset.theme=s}catch(e){}"
    "const dark=()=>r.dataset.theme==='dark'||(r.dataset.theme!=='light'&&sys.matches);"
    "const paint=()=>{if(b){b.setAttribute('aria-pressed',String(dark()));"
    "b.setAttribute('aria-label',dark()?'Switch to light theme':'Switch to dark theme')}};"
    "paint();sys.addEventListener?.('change',paint);"
    "b?.addEventListener('click',()=>{r.dataset.theme=dark()?'light':'dark';"
    "try{localStorage.setItem('usx-reader-theme',r.dataset.theme)}catch(e){}paint()})})()</script>")

_TOGGLE = (
    '<button type="button" class="pub-theme-toggle" data-usx-theme-toggle '
    'aria-pressed="false" aria-label="Switch to dark theme">'
    '<svg class="pub-icon-moon" viewBox="0 0 24 24" aria-hidden="true">'
    '<path d="M20 13.5A8.5 8.5 0 1 1 10.5 4a7 7 0 0 0 9.5 9.5z"/></svg>'
    '<svg class="pub-icon-sun" viewBox="0 0 24 24" aria-hidden="true">'
    '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4'
    'M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>'
    "</svg></button>")


def render_landing(catalogue: dict[str, Any], *, title: str = "Documentation",
                   statement: str = "Every published library, one registry.",
                   css_href: str = "/api/docs/landing/usx.css") -> str:
    """Recipe 4 Landing as the published face of the registry.

    Grouped numbered link lists with counts + tier labels, light/dark
    switcher, token-only USX classes, no inline styling.
    """
    libraries = catalogue.get("libraries", [])
    sections = []
    for heading, kinds in _GROUPS:
        rows = []
        for lib in libraries:
            if lib.get("kind") not in kinds:
                continue
            href = lib.get("published_url") or "#"
            meta = f"{lib.get('documents', 0)} docs · {lib.get('tier_label', '')}"
            if lib.get("status"):
                meta += f" · {lib['status']}"
            if not lib.get("available", True):
                meta += " · not on this host"
            rows.append(
                f'<li><a href="{html.escape(href, quote=True)}">'
                f'{html.escape(lib.get("name", lib.get("id", "")))}</a>'
                f'<span class="pub-count">{html.escape(meta)}</span></li>')
        if rows:
            sections.append(f"<h2>{html.escape(heading)}</h2>"
                            f'<ol class="pub-index">{"".join(rows)}</ol>')
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title>
<link rel="stylesheet" href="{html.escape(css_href, quote=True)}"></head>
<body><div class="pub">
<header class="pub-site"><a class="pub-name" href="#">{html.escape(title)}</a>
<nav class="pub-nav">{_TOGGLE}</nav></header>
<h1>{html.escape(title)}</h1><p class="pub-meta">{html.escape(statement)}</p>
{''.join(sections)}
<footer class="pub-footer"><span>One canonical registry · mirrored locally · offline-ready</span></footer>
</div>{_THEME_SCRIPT}</body></html>
"""
