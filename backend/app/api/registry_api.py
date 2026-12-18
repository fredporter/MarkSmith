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

# Snacks: Snackbar's Device Skills — Apple app sync points, Apple
# Intelligence hooks and device services. Registered here so the Device
# lane is never empty; Snackbar owns them in both User and Developer Mode.
SNACKS=[
 {"id":"apple-reminders-sync","title":"Apple Reminders sync","kind":"apple-sync","detail":"Reminders lists as binder task sync points.","status":"setup"},
 {"id":"apple-contacts-sync","title":"Apple Contacts sync","kind":"apple-sync","detail":"Contacts synced into binder CONTACTS records.","status":"live"},
 {"id":"apple-notes-sync","title":"Apple Notes sync","kind":"apple-sync","detail":"Notes interpreted as tasks or documents in the Vault.","status":"planned"},
 {"id":"apple-mail-sync","title":"Apple Mail sync","kind":"apple-sync","detail":"Local-first mail intake from Apple Mail.","status":"planned"},
 {"id":"apple-calendar-sync","title":"Apple Calendar sync","kind":"apple-sync","detail":"Calendar events as binder sync points.","status":"planned"},
 {"id":"apple-files-sync","title":"Apple Files sync","kind":"apple-sync","detail":"Files and Downloads intake into binder mirrors.","status":"setup"},
 {"id":"apple-intelligence-writing","title":"Apple Intelligence writing","kind":"apple-intelligence","detail":"On-device prose edit and summarise hooks.","status":"setup"},
 {"id":"apple-intelligence-shortcuts","title":"Apple Intelligence Shortcuts","kind":"apple-intelligence","detail":"AI Shortcuts per binder, run from the device.","status":"setup"},
 {"id":"snackbar-secret-store","title":"Secret Store","kind":"device","detail":"Keychain-backed secrets broker, metadata only to agents.","status":"live"},
 {"id":"snackbar-clipboard","title":"Clipboard","kind":"device","detail":"Device clipboard exchange with the Vault.","status":"setup"},
 {"id":"snackbar-popcorn-menu","title":"Popcorn menu","kind":"device","detail":"Menu-bar launcher for surfaces and routines.","status":"live"},
 {"id":"snackbar-collections","title":"Binder collections","kind":"device","detail":"Per-binder Apple collections (Reminders, Notes, Contacts).","status":"setup"},
]
def snacks():
    return [dict(s, owner="Snackbar", lane="device") for s in SNACKS]

def skills():
    root=Path(__file__).resolve().parents[3]/"skills"
    out={"device":[],"workflow":[],"dev":[]}
    if root.exists():
        for p in sorted(root.iterdir()):
            if p.is_dir(): out[classify(p.name)].append({"id":p.name,"owner":"Snackbar" if classify(p.name)=="device" else "Wizard" if classify(p.name)=="dev" else "Workflow"})
    out["device"] = snacks() + [d for d in out["device"] if d["id"] not in {x["id"] for x in SNACKS}]
    return out
async def handle_registry(request):
    return web.json_response({"skills":skills(),"snacks":snacks(),"agents":[{"id":a,"workspace":"wizard","owner":"Cronova"} for a in ["usx-lint","usx-layout","gridcore-layout","markup-triage","feed-validator","binder-librarian","secret-auditor","docs-indexer"]],"feeds":{"owner":"Feedmachine","consumer":"MarkSmith","workspaces":["fredporter","fitzroysttheatre","wizard"]},"secretStore":{"owner":"Snackbar","status":"broker verified in repo docs; Keychain GUI verification pending, MarkSmith copy retained fail-closed until GUI proof + frontend migration"}})
def register_registry_routes(app):
    app.router.add_get("/api/registry", handle_registry)
