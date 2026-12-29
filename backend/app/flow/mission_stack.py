"""Mission stack: the explicit 4-layer declaration every Mission carries.

Layers, in foundation order (a later layer has nothing to run on without
the ones below it):

1. terminal     — host + agent that runs the work (Dell-Mint/iMac, Muse)
2. memory       — binder/vault paths the mission reads and writes
3. connectivity — connectors/accounts, optionally gated on a SnackMachine
                  Secret Store namespace (presence only, never values)
4. skills       — ordered foundation chain; each skill may ``requires``
                  earlier skills, and a ``gate`` names the human approval
                  that must pass before the next skill runs

A binder is memory+connectivity scoped. A mission is a skill chain with
gates. Preflight checks all four layers before a mission advances and
refuses naming the first skipped foundation layer/skill — the Setup
Stories pattern. Binders without a declaration report ``undeclared``,
never broken; collections are not gated at all.

Canonical spec: docs/MISSION-STACK.md
"""
from __future__ import annotations

import platform
import socket
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

LAYERS = ("terminal", "memory", "connectivity", "skills")

#: Space names Fred uses vs actual hostnames.
HOST_ALIASES = {"dell-mint": "linux", "imac": "freddy-imac"}

#: Default foundation chain a new mission is born with. Order is the
#: contract: intake before drafting, approval before publishing.
FOUNDATION_SKILLS = [
    {"id": "binder-librarian", "gate": None},
    {"id": "connectivity-check", "gate": None, "requires": ["binder-librarian"]},
    {"id": "draft", "gate": None, "requires": ["connectivity-check"]},
    {"id": "approval", "gate": "fred", "requires": ["draft"]},
    {"id": "publish", "gate": "fred", "requires": ["approval"]},
]


def default_stack(binder_id: str, host: str = "dell-mint") -> Dict[str, Any]:
    """Stack declaration a new Mission binder is born with."""
    return {
        "terminal": {"host": host, "agent": "muse"},
        "memory": {"binder": binder_id, "vault": []},
        "connectivity": [],
        "skills": [dict(s) for s in FOUNDATION_SKILLS],
    }


def _str_list(value: Any) -> List[str]:
    if isinstance(value, str):
        return [value] if value.strip() else []
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    return []


def normalise_stack(stack: Any, binder_id: str = "") -> Optional[Dict[str, Any]]:
    """Normalise a declared stack; None when absent/not a declaration."""
    if not isinstance(stack, dict) or not any(k in stack for k in LAYERS):
        return None
    terminal = stack.get("terminal") if isinstance(stack.get("terminal"), dict) else {}
    memory = stack.get("memory") if isinstance(stack.get("memory"), dict) else {}
    connectivity = []
    for item in stack.get("connectivity") or []:
        if isinstance(item, str) and item.strip():
            connectivity.append({"id": item.strip()})
        elif isinstance(item, dict) and str(item.get("id") or "").strip():
            entry = {"id": str(item["id"]).strip()}
            for key in ("account", "secret", "client"):
                if str(item.get(key) or "").strip():
                    entry[key] = str(item[key]).strip()
            connectivity.append(entry)
    skills = []
    for item in stack.get("skills") or []:
        if isinstance(item, str) and item.strip():
            skills.append({"id": item.strip(), "gate": None})
        elif isinstance(item, dict) and str(item.get("id") or "").strip():
            entry = {"id": str(item["id"]).strip(),
                     "gate": str(item["gate"]).strip() if item.get("gate") else None}
            requires = _str_list(item.get("requires"))
            if requires:
                entry["requires"] = requires
            skills.append(entry)
    return {
        "terminal": {"host": str(terminal.get("host") or "").strip(),
                     "agent": str(terminal.get("agent") or "muse").strip()},
        "memory": {"binder": str(memory.get("binder") or binder_id).strip(),
                   "vault": _str_list(memory.get("vault"))},
        "connectivity": connectivity,
        "skills": skills,
    }


def _secret_present(namespace: str, client: str) -> bool:
    """Presence-only check via the SnackMachine broker; fail closed."""
    try:
        import sys
        snackbar = Path.home() / "Code" / "SnackMachine"
        if str(snackbar) not in sys.path:
            sys.path.insert(0, str(snackbar))
        from snackbar import secrets
        return bool(secrets.exists(namespace, client or "marksmith"))
    except Exception:
        return False


def preflight(meta: Dict[str, Any], bdir: Optional[Path] = None,
              secret_exists: Optional[Callable[[str, str], bool]] = None,
              hostname: Optional[str] = None) -> Dict[str, Any]:
    """Per-layer status + first missing foundation layer/skill.

    ``ready`` is True only when every declared layer checks out.
    Undeclared missions report status ``undeclared`` with the gap named.
    """
    mission = meta.get("mission") if isinstance(meta.get("mission"), dict) else None
    binder_id = str(meta.get("id") or "")
    if not mission:
        return {"binder": binder_id, "kind": "collection", "status": "not-a-mission",
                "ready": True, "layers": {}, "first_gap": None}
    stack = normalise_stack(mission.get("stack"), binder_id)
    if stack is None:
        gap = {"layer": "stack", "skill": None,
               "message": "Mission has no stack declaration; declare terminal, "
                          "memory, connectivity and skills (docs/MISSION-STACK.md)"}
        return {"binder": binder_id, "kind": "mission", "status": "undeclared",
                "ready": False, "layers": {k: "undeclared" for k in LAYERS},
                "first_gap": gap}

    check_secret = secret_exists or _secret_present
    layers: Dict[str, str] = {}
    gaps: List[Dict[str, Any]] = []

    host = stack["terminal"]["host"]
    here = (hostname or socket.gethostname()).split(".")[0].lower()
    if not host:
        layers["terminal"] = "missing"
        gaps.append({"layer": "terminal", "skill": None,
                     "message": "No terminal/host declared for this mission"})
    elif host.lower() in (here, platform.system().lower(), "any") or             HOST_ALIASES.get(host.lower()) == here:
        layers["terminal"] = "ok"
    else:
        layers["terminal"] = "declared-elsewhere"
        gaps.append({"layer": "terminal", "skill": None,
                     "message": f"Mission terminal is {host}, this host is {here}; "
                                f"advance it on {host}"})

    memory_ok = True
    if bdir is not None and not Path(bdir).is_dir():
        memory_ok = False
        gaps.append({"layer": "memory", "skill": None,
                     "message": f"Binder memory path missing: {bdir}"})
    for rel in stack["memory"]["vault"]:
        path = Path(rel).expanduser()
        if not path.is_absolute() and bdir is not None:
            path = Path(bdir) / rel
        if not path.exists():
            memory_ok = False
            gaps.append({"layer": "memory", "skill": None,
                         "message": f"Declared memory path missing: {rel}"})
    layers["memory"] = "ok" if memory_ok else "missing"

    connectivity_ok = True
    for item in stack["connectivity"]:
        namespace = item.get("secret")
        if namespace and not check_secret(namespace, item.get("client", "")):
            connectivity_ok = False
            gaps.append({"layer": "connectivity", "skill": None,
                         "message": f"Connectivity '{item['id']}' not set up: "
                                    f"secret {namespace} absent from SnackMachine store; "
                                    f"complete its Setup Story first"})
    layers["connectivity"] = "ok" if connectivity_ok else "missing"

    skills_ok = True
    seen: List[str] = []
    if not stack["skills"]:
        skills_ok = False
        gaps.append({"layer": "skills", "skill": None,
                     "message": "No foundation skill chain declared"})
    for skill in stack["skills"]:
        for required in skill.get("requires", []):
            if required not in seen:
                skills_ok = False
                gaps.append({"layer": "skills", "skill": required,
                             "message": f"Skill '{skill['id']}' requires foundation "
                                        f"skill '{required}' earlier in the chain; "
                                        f"it was skipped"})
        seen.append(skill["id"])
    layers["skills"] = "ok" if skills_ok else "missing"

    # First gap in foundation order, not discovery order.
    order = {name: i for i, name in enumerate(LAYERS)}
    gaps.sort(key=lambda g: order.get(g["layer"], 99))
    return {"binder": binder_id, "kind": "mission",
            "status": "ready" if not gaps else "blocked",
            "ready": not gaps, "layers": layers, "stack": stack,
            "first_gap": gaps[0] if gaps else None}


def require_ready(meta: Dict[str, Any], bdir: Optional[Path] = None, **kw) -> Dict[str, Any]:
    """Gate for mission advance paths; collections pass untouched."""
    result = preflight(meta, bdir, **kw)
    if result["kind"] == "mission" and not result["ready"]:
        gap = result["first_gap"] or {}
        raise ValueError(
            f"Mission preflight blocked at {gap.get('layer')} layer: "
            f"{gap.get('message')}")
    return result
