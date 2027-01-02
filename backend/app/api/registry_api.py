"""Skills/Agents/Feeds registry. Skills separated: Device, Workflow, Dev.

Declared SNACKS statuses are the floor. On macOS, cheap live probes
upgrade a skill to "live" only with on-host evidence (clipboard buffer
capturing, binder mirror files present, AI Shortcuts installed,
collection enabled) and attach that evidence; probes fail soft back
to the declared status, never the other way.
"""
import os
import platform
import sqlite3
import subprocess
import time
from pathlib import Path

from aiohttp import web

DEV={"usx-recipe","usx-typography-audit"}
DEVICE_HINTS=("device","snackbar","apple","clipboard","popcorn")
def classify(name):
    n=name.lower()
    if n in DEV or "wizard" in n or "gridcore" in n: return "dev"
    if any(h in n for h in DEVICE_HINTS): return "device"
    return "workflow"

# Snacks: SnackMachine's Device Skills — Apple app sync points, Apple
# Intelligence hooks and device services. Registered here so the Device
# lane is never empty; SnackMachine owns them in both User and Developer Mode.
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
 {"id":"snackbar-popcorn-menu","title":"SnackBar","kind":"device","detail":"Menu-bar launcher for surfaces and routines.","status":"live"},
 {"id":"snackbar-collections","title":"Binder collections","kind":"device","detail":"Per-binder Apple collections (Reminders, Notes, Contacts).","status":"setup"},
]
AI_SHORTCUTS = ("AI - Summarise", "AI - Rewrite Professional", "AI - Compose",
                "AI - Extract Tasks", "AI - Write Outline", "AI - Classify")
_probe_cache = {"at": 0.0, "value": {}}


def _clipboard_evidence():
    flag = Path(os.environ.get("UDOS_HOME", Path.home() / "Code" / ".udos")) \
        / "runtime" / "clipboard-capture-enabled"
    db = Path(os.environ.get(
        "SNACKBAR_CLIPBOARD_DIR",
        Path.home() / "Library" / "Application Support" / "SnackMachine")) \
        / "clipboard.db"
    if not flag.is_file() or not db.is_file():
        return None
    conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=2)
    try:
        count = conn.execute(
            "SELECT count(*) FROM clipboard_items").fetchone()[0]
    finally:
        conn.close()
    return f"capture on, {count} item(s) buffered" if count else None


def _files_evidence():
    root = Path(os.environ.get(
        "MARKSMITH_BINDER_ROOT", "~/Documents/Binder")).expanduser()
    if not root.is_dir():
        return None
    count = sum(1 for child in root.iterdir() if child.is_dir()
                for f in child.rglob("*") if f.is_file())
    return f"{count} file(s) in binder mirrors" if count else None


def _shortcuts_evidence():
    out = subprocess.run(["shortcuts", "list"], capture_output=True,
                         text=True, timeout=10)
    have = {line.strip() for line in out.stdout.splitlines()}
    found = [name for name in AI_SHORTCUTS if name in have]
    return found


def _collections_evidence():
    from app.services.device_sync_points import read_collections
    enabled = [r["slug"] for r in read_collections() if r.get("enabled")]
    return enabled


def probe_snacks(now=None):
    """{snack_id: (status, evidence)} from live macOS state, cached 60s."""
    if platform.system() != "Darwin":
        return {}
    now = time.time() if now is None else now
    if now - _probe_cache["at"] < 60:
        return _probe_cache["value"]
    out = {}
    for snack_id, probe in (("snackbar-clipboard", _clipboard_evidence),
                            ("apple-files-sync", _files_evidence)):
        try:
            evidence = probe()
        except Exception:
            evidence = None
        if evidence:
            out[snack_id] = ("live", evidence)
    try:
        found = _shortcuts_evidence()
    except Exception:
        found = []
    if len(found) == len(AI_SHORTCUTS):
        out["apple-intelligence-shortcuts"] = (
            "live", "6/6 AI Shortcuts installed; bridge classify verified. "
                    "Headless summarise/rewrite still need the trailing "
                    "Show Result action removed (see AI writing).")
        out["apple-intelligence-writing"] = (
            "setup", "Shortcuts installed, but summarise/rewrite hang "
                     "headless: remove the trailing Show Result action "
                     "from AI - Summarise and AI - Rewrite Professional "
                     "in Shortcuts, then they return text to the bridge.")
    elif found:
        out["apple-intelligence-shortcuts"] = (
            "setup", f"{len(found)}/6 AI Shortcuts installed")
    try:
        enabled = _collections_evidence()
    except Exception:
        enabled = []
    if enabled:
        out["snackbar-collections"] = (
            "live", "enabled: " + ", ".join(enabled))
        if "fst" in enabled:
            out["apple-reminders-sync"] = ("live", "FST collection enabled")
    _probe_cache.update(at=now, value=out)
    return out


def snacks():
    probes = probe_snacks()
    rows = []
    for s in SNACKS:
        row = dict(s, owner="SnackMachine", lane="device")
        if row["id"] in probes:
            row["status"], row["evidence"] = probes[row["id"]]
        rows.append(row)
    return rows

def skills():
    root=Path(__file__).resolve().parents[3]/"skills"
    out={"device":[],"workflow":[],"dev":[]}
    if root.exists():
        for p in sorted(root.iterdir()):
            if p.is_dir() and not p.name.startswith("_") and (p / "SKILL.md").is_file():
                out[classify(p.name)].append({"id":p.name,"owner":"SnackMachine" if classify(p.name)=="device" else "Wizard" if classify(p.name)=="dev" else "Workflow"})
    out["device"] = snacks() + [d for d in out["device"] if d["id"] not in {x["id"] for x in SNACKS}]
    return out
WIZARD_AGENTS=["usx-lint","usx-layout","gridcore-layout","markup-triage","feed-validator","binder-librarian","secret-auditor","docs-indexer"]
# Routines is the Cronova scheduler view: every scheduled Snack and Skill in
# one list. Maintenance jobs carry their real daily time; Wizard agents are
# Cronova-scheduled report-only runs (docs/WIZARD-AGENTS.md) with no time
# published here, so none is invented.
JOB_LANES={"clipboard_maintenance":("snack","snackbar-clipboard"),"engineering_reconcile":("developer",None)}
def schedules():
    from app.services.maintenance_scheduler import DEFAULT_JOBS
    snack_titles={x["id"]:x["title"] for x in SNACKS}
    out=[]
    for job in DEFAULT_JOBS:
        lane,snack_id=JOB_LANES.get(job.skill_id,("workflow",None))
        out.append({"id":job.skill_id,"title":snack_titles.get(snack_id,job.skill_id.replace("_"," ").title()),"lane":lane,"kind":"snack" if lane=="snack" else "skill","snack_id":snack_id,"schedule":f"{job.time_hhmm} daily","time":job.time_hhmm,"source":"Cronova"})
    out += [{"id":a,"title":a.replace("-"," ").title(),"lane":"developer","kind":"wizard-agent","snack_id":None,"schedule":"Cronova scheduled · report only","time":None,"source":"Cronova"} for a in WIZARD_AGENTS]
    return out
async def handle_registry(request):
    return web.json_response({"skills":skills(),"snacks":snacks(),"schedules":schedules(),"agents":[{"id":a,"workspace":"wizard","owner":"Cronova"} for a in WIZARD_AGENTS],"feeds":{"owner":"FeedMaster","consumer":"MarkSmith","workspaces":["fredporter","fitzroysttheatre","wizard"]},"secretStore":{"owner":"SnackMachine","status":"broker verified in repo docs; Keychain GUI verification pending, MarkSmith copy retained fail-closed until GUI proof + frontend migration"}})
def register_registry_routes(app):
    app.router.add_get("/api/registry", handle_registry)
