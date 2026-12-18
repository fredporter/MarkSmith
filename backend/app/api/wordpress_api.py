"""WordPress API for MCP wp.* tools. Spec: PublishSmith
docs/WORDPRESS-AUTH-SHARING.md. Credentials injected from Snackbar
Secret Store by this local process, never returned. Draft-first,
publish confirm-gated, plugin updates plan-only.
"""
from __future__ import annotations
import asyncio, os, subprocess, sys
from pathlib import Path
from aiohttp import web

def _secret(namespace):
    out = subprocess.run(["security", "find-generic-password", "-a", "publishsmith",
                          "-s", namespace, "-w"], capture_output=True, text=True, timeout=10)
    if out.returncode != 0:
        raise RuntimeError("secret unavailable: " + namespace)
    return out.stdout.strip()

def _client(site):
    if site not in ("cdn", "travel"):
        raise ValueError("site must be cdn or travel")
    os.environ[f"WORDPRESS_{site.upper()}_USER"] = _secret(f"snackbar/publishsmith/wordpress/{site}/user")
    os.environ[f"WORDPRESS_{site.upper()}_APP_PASSWORD"] = _secret(f"snackbar/publishsmith/wordpress/{site}/app-password")
    if site == "cdn":
        os.environ["MEDIA_STUDIO_USER"] = _secret("snackbar/publishsmith/media-studio/user")
        os.environ["MEDIA_STUDIO_APP_PASSWORD"] = _secret("snackbar/publishsmith/media-studio/app-password")
    root = Path.home() / "Code/PublishSmith"
    if str(root) not in sys.path:
        sys.path.append(str(root))
    from udos_publishing.src import wordpress as wp, media_studio
    return wp, media_studio

async def _run(fn):
    try:
        return web.json_response(await asyncio.to_thread(fn))
    except Exception as exc:
        return web.json_response({"error": str(exc)}, status=502)

async def whoami(request):
    site = request.query.get("site", "cdn")
    return await _run(lambda: _client(site)[0].whoami(site))

async def posts(request):
    site = request.query.get("site", "cdn")
    status = request.query.get("status", "publish")
    return await _run(lambda: _client(site)[0].list_posts(site, status))

async def create_draft(request):
    body = await request.json()
    site = body.get("site", "cdn")
    return await _run(lambda: _client(site)[0].create_draft(
        site, body.get("title", ""), body.get("content", ""), body.get("excerpt", "")))

async def publish(request):
    body = await request.json()
    if body.get("confirm") is not True:
        return web.json_response({"error": "publish requires confirm:true"}, status=400)
    site = body.get("site", "cdn")
    return await _run(lambda: _client(site)[0].publish(site, body["post_id"], confirm=True))

async def media_search(request):
    term = request.query.get("q", "")
    return await _run(lambda: (_client("cdn"), __import__("udos_publishing.src.media_studio", fromlist=["search"]).search(term))[1])

async def update_plan(request):
    body = await request.json()
    site, slug = body.get("site", "cdn"), body.get("slug", "")
    if site not in ("cdn", "travel") or not slug:
        return web.json_response({"error": "site and slug required"}, status=400)
    card = (f"# {site} - update {slug}\n\nManual only. Fresh WPMU DEV backup first, "
            f"then framework/wp.py run {site} --write --backup-reference <fresh-backup-id> "
            f"-- plugin update {slug}, then check + verify-source.\n")
    return web.json_response({"plan_only": True, "site": site, "slug": slug, "card": card})

async def share(request):
    body = await request.json()
    site = body.get("site", "cdn")
    return await _run(lambda: _client(site)[0].share(
        site, body["attachment_id"], body["user_id"], body["action"]))

def register_wordpress_routes(app):
    app.router.add_get("/api/wordpress/whoami", whoami)
    app.router.add_get("/api/wordpress/posts", posts)
    app.router.add_post("/api/wordpress/posts/draft", create_draft)
    app.router.add_post("/api/wordpress/posts/publish", publish)
    app.router.add_get("/api/wordpress/media/search", media_search)
    app.router.add_post("/api/wordpress/plugins/update-plan", update_plan)
    app.router.add_post("/api/wordpress/share", share)
