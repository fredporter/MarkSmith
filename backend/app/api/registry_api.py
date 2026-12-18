"""Skills/Agents/Feeds registry. Skills separated: Device, Workflow, Dev."""
from pathlib import Path
from aiohttp import web
DEV={"usx-recipe","usx-typography-audit","muse-code-everyday","uflow-handoff"}
DEVICE_HINTS=("device","snackbar","apple","clipboard","popcorn")
def classify(name):
    n=name.lower()
    if n in DEV or "wizard" in n or "gridcore" in n: return "dev"
    if any(h in n for h in DEVICE_HINTS): return "device"
    return "workflow"
def skills():
    root=Path(__file__).resolve().parents[3]/"skills"
    out={"device":[],"workflow":[],"dev":[]}
    if root.exists():
        for p in sorted(root.iterdir()):
            if p.is_dir(): out[classify(p.name)].append({"id":p.name,"owner":"Snackbar" if classify(p.name)=="device" else "Wizard" if classify(p.name)=="dev" else "Workflow"})
    return out
async def handle_registry(request):
    return web.json_response({"skills":skills(),"agents":[{"id":a,"workspace":"wizard","owner":"Cronova"} for a in ["usx-lint","usx-layout","gridcore-layout","markup-triage","feed-validator","binder-librarian","secret-auditor","docs-indexer"]],"feeds":{"owner":"Feedmachine","consumer":"MarkSmith","workspaces":["fredporter","fitzroysttheatre","wizard"]},"secretStore":{"owner":"Snackbar","status":"broker verified in repo docs; Keychain GUI verification pending, MarkSmith copy retained fail-closed until GUI proof + frontend migration"}})
def register_registry_routes(app):
    app.router.add_get("/api/registry", handle_registry)
