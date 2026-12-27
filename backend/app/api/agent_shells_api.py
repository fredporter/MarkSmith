"""Agent shells + Skills registry — Universal system for every shell.

One source (docs/agent-shells/UNIVERSAL.md) generates AGENTS.md (Muse
Code, Codex, Grok, wizolt, Copilot), GEMINI.md, CLAUDE.md,
.cursor/rules/universal.mdc (Cursor, alwaysApply) and
.github/muse-instructions.md. Canonical skills live once in
skills/<name>/SKILL.md; the generator installs them into each shell's
discovery directory as relative symlinks, never copies. Ecosystem map
(lanes/hosts/repos/products) is declared in config/agent-shells.toml
and rendered to docs/ECOSYSTEM-MAP.md. Secrets: snackbar:// refs only.

  GET  /api/agent-shells                 registry + status + map + skills
  GET  /api/agent-shells/instructions    generated instruction files
  GET  /api/agent-shells/skills          skills registry + per-shell install
  GET  /api/agent-shells/ecosystem       lanes/hosts/repos/products
  GET  /api/agent-shells/{id}/mcp-config generated MCP config
  POST /api/agent-shells/generate        {"confirm": true} regenerate
CLI: python3 scripts/generate_agent_shells.py [--check]
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tomllib
from pathlib import Path

from aiohttp import web

ROOT = Path(__file__).resolve().parents[3]
REGISTRY = ROOT / "config" / "agent-shells.toml"
UNIVERSAL = ROOT / "docs" / "agent-shells" / "UNIVERSAL.md"
GENERATED_HEADER = ("<!-- GENERATED from docs/agent-shells/UNIVERSAL.md by "
    "scripts/generate_agent_shells.py — edit the source, regenerate. -->\n")
CURSOR_FRONTMATTER = ("---\ndescription: MarkSmith Universal agent contract — "
    "lanes, vault boundaries, secrets, repo rules, skills routing, MCP.\n"
    "alwaysApply: true\n---\n")
# .agents/skills reaches Codex/Gemini/Grok/Cursor/Copilot; Claude Code
# reads only .claude/skills; Cursor also .cursor/skills; Grok terminal
# .grok/skills; Gemini also .gemini/skills. Muse reads canonical skills/.
SKILL_MIRRORS = [".agents/skills", ".claude/skills", ".cursor/skills",
                 ".grok/skills", ".gemini/skills"]

def load_registry(root: Path = ROOT) -> dict:
    with (root / "config" / "agent-shells.toml").open("rb") as fh:
        return tomllib.load(fh)

def _universal_body(root: Path = ROOT) -> str:
    body = (root / "docs" / "agent-shells" / "UNIVERSAL.md").read_text()
    if body.startswith("<!-- GENERATED"):
        body = body.split("\n", 1)[1]
    return body.lstrip("\n")

def instructions(root: Path = ROOT) -> dict[str, str]:
    body = _universal_body(root)
    plain = GENERATED_HEADER + body
    return {"AGENTS.md": plain, "GEMINI.md": plain, "CLAUDE.md": plain,
            ".cursor/rules/universal.mdc": CURSOR_FRONTMATTER + plain,
            ".github/muse-instructions.md": plain}

def discover_skills(root: Path = ROOT) -> list[dict]:
    roles: dict[str, str] = {}
    roles_file = root / "config" / "product-roles.toml"
    if roles_file.is_file():
        with roles_file.open("rb") as fh:
            for lane, names in tomllib.load(fh).get("skills", {}).items():
                for name in names:
                    roles[name] = lane
    skills = []
    for skill_md in sorted((root / "skills").glob("*/SKILL.md")):
        text = skill_md.read_text(errors="replace")
        meta: dict[str, str] = {}
        if text.startswith("---\n"):
            for line in text[4:].split("\n---", 1)[0].splitlines():
                if ":" in line and not line.startswith((" ", "\t")):
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip().strip("\"'")
        name = meta.get("name", "")
        skills.append({"name": name or skill_md.parent.name,
            "dir": skill_md.parent.name,
            "description": meta.get("description", ""),
            "path": f"skills/{skill_md.parent.name}/SKILL.md",
            "lane": roles.get(skill_md.parent.name, "shared"),
            "sha256": hashlib.sha256(text.encode()).hexdigest(),
            "valid": bool(name == skill_md.parent.name and meta.get("description"))})
    return skills

def skill_install_status(root: Path = ROOT, reg: dict | None = None) -> dict:
    reg = reg or load_registry(root)
    skills = discover_skills(root)
    mirrors = {}
    for mirror in SKILL_MIRRORS:
        installed, missing, conflicts = [], [], []
        for skill in skills:
            link = root / mirror / skill["dir"]
            if link.is_symlink():
                target = (link.parent / os.readlink(link)).resolve()
                (installed if target == (root / "skills" / skill["dir"]).resolve()
                 else conflicts).append(skill["dir"])
            elif link.exists():
                conflicts.append(skill["dir"])
            else:
                missing.append(skill["dir"])
        mirrors[mirror] = {"installed": installed, "missing": missing,
                           "conflicts": conflicts}
    shells = {}
    for shell in reg.get("shell", []):
        dirs = shell.get("skills_discovery") or (
            [shell["skills_dir"].rstrip("/")] if shell.get("skills_dir") else [])
        covered = [d for d in dirs if d in mirrors]
        if shell["id"] == "muse-code":
            state = "canonical"
        elif covered and all(not mirrors[d]["missing"] and
                             not mirrors[d]["conflicts"] for d in covered):
            state = "installed"
        elif covered:
            state = "partial"
        else:
            state = "manual"
        shells[shell["id"]] = {"discovery": dirs, "state": state}
    return {"skills": skills, "mirrors": mirrors, "shells": shells,
            "count": len(skills),
            "invalid": [s["dir"] for s in skills if not s["valid"]]}

def ecosystem_map(root: Path = ROOT, reg: dict | None = None) -> dict:
    reg = reg or load_registry(root)
    eco = reg.get("ecosystem", {})
    return {"lanes": eco.get("lane", []), "hosts": eco.get("host", []),
            "repos": eco.get("repo", []), "products": eco.get("product", []),
            "shells": [{"id": s["id"], "name": s["name"], "role": s["role"],
                        "instructions": s.get("instructions", ""),
                        "skills_discovery": s.get("skills_discovery", [])}
                       for s in reg.get("shell", [])],
            "skills_count": len(discover_skills(root))}

def ecosystem_markdown(root: Path = ROOT, reg: dict | None = None) -> str:
    eco = ecosystem_map(root, reg)
    out = ["<!-- GENERATED from config/agent-shells.toml by "
           "scripts/generate_agent_shells.py — edit the registry, regenerate. -->",
           "# Ecosystem map — lanes, hosts, repos, products, shells, skills", ""]
    for title, key, cols in (
            ("Lanes", "lanes", ("id", "name", "detail")),
            ("Hosts", "hosts", ("id", "name", "role", "space", "detail")),
            ("Repos", "repos", ("id", "path", "lane", "detail")),
            ("Products", "products", ("id", "name", "repo", "detail")),
            ("Shells", "shells", ("id", "name", "role", "instructions"))):
        out += [f"## {title}", "", "| " + " | ".join(cols) + " |",
                "|" + "---|" * len(cols)]
        for row in eco[key]:
            out.append("| " + " | ".join(
                str(row.get(c, "")).replace("|", "/") for c in cols) + " |")
        out.append("")
    out += [f"Canonical skills: {eco['skills_count']} in `skills/<name>/SKILL.md`, "
            "installed per shell as symlinks by the generator. "
            "Registry: `GET /api/agent-shells/skills`.", ""]
    return "\n".join(out)

def generate(root: Path = ROOT, write: bool = True) -> dict:
    """Idempotent. Never clobbers a non-symlink or foreign symlink."""
    changed, conflicts = [], []
    files = {**instructions(root), "docs/ECOSYSTEM-MAP.md": ecosystem_markdown(root)}
    for rel, content in files.items():
        dest = root / rel
        if dest.is_file() and dest.read_text() == content:
            continue
        changed.append(rel)
        if write:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(content)
    for mirror in SKILL_MIRRORS:
        for skill in discover_skills(root):
            link = root / mirror / skill["dir"]
            want = os.path.relpath(root / "skills" / skill["dir"], link.parent)
            if link.is_symlink() and os.readlink(link) == want:
                continue
            if link.is_symlink() or link.exists():
                conflicts.append(str(link.relative_to(root)))
                continue
            changed.append(str(link.relative_to(root)))
            if write:
                link.parent.mkdir(parents=True, exist_ok=True)
                link.symlink_to(want)
    return {"changed": changed, "conflicts": conflicts,
            "ok": not conflicts and (write or not changed)}

def shell_status(shell: dict) -> dict:
    cmd = shell.get("command") or ""
    path = shutil.which(cmd) if cmd else None
    version = None
    if path:
        try:
            out = subprocess.run([path, "--version"], capture_output=True,
                                 text=True, timeout=10)
            version = (out.stdout or out.stderr).strip().splitlines()[0][:80]
        except Exception:
            version = None
    stub = bool(version and "was not found" in version)
    return {**shell, "installed": bool(path) and not stub, "path": path,
            "version": None if stub else version}

def mcp_config(shell_id: str, reg: dict | None = None) -> str:
    reg = reg or load_registry()
    u = reg["universal"]
    stdio = {"command": u["mcp_stdio_command"], "args": u["mcp_stdio_args"],
             "env": u["mcp_env"]}
    if shell_id in ("gemini", "copilot", "claude-code"):
        return json.dumps({"mcpServers": {"marksmith": stdio}}, indent=2)
    if shell_id == "cursor":
        cursor = {"type": "stdio", "command": u["mcp_stdio_command"],
                  "args": ["${workspaceFolder}/" + u["mcp_stdio_args"][0]],
                  "env": u["mcp_env"]}
        return json.dumps({"mcpServers": {"marksmith": cursor}}, indent=2)
    if shell_id in ("codex", "grok"):
        args = ", ".join(json.dumps(a) for a in u["mcp_stdio_args"])
        env = ", ".join(f'{k} = "{v}"' for k, v in u["mcp_env"].items())
        return (f'[mcp_servers.marksmith]\ncommand = "{u["mcp_stdio_command"]}"\n'
                f"args = [{args}]\nenv = {{ {env} }}\n")
    if shell_id == "wizolt":
        args = ", ".join(json.dumps(a) for a in u["mcp_stdio_args"])
        return (f'[mcp.marksmith]\ncommand = "{u["mcp_stdio_command"]}"\n'
                f"args = [{args}]\n")
    if shell_id == "muse-code":
        return "gateway registered as: marksmith (stdio, read-only)"
    return f"# {shell_id}: no verified MCP config — see docs/AGENT-SHELLS.md"

async def handle_shells(request):
    reg = load_registry()
    status = skill_install_status(reg=reg)
    shells = []
    for shell in reg["shell"]:
        entry = shell_status(shell)
        entry["skills_state"] = status["shells"].get(shell["id"], {})
        shells.append(entry)
    return web.json_response({
        "universal": reg["universal"], "shells": shells,
        "skills": {"count": status["count"], "invalid": status["invalid"],
                   "mirrors": {k: {"installed": len(v["installed"]),
                                   "missing": v["missing"],
                                   "conflicts": v["conflicts"]}
                               for k, v in status["mirrors"].items()}},
        "ecosystem": ecosystem_map(reg=reg)})

async def handle_mcp_config(request):
    shell_id = request.match_info["id"]
    reg = load_registry()
    if shell_id not in {s["id"] for s in reg["shell"]}:
        raise web.HTTPNotFound(text=f"unknown shell {shell_id}")
    return web.Response(text=mcp_config(shell_id, reg), content_type="text/plain")

async def handle_instructions(request):
    return web.json_response({"files": instructions()})

async def handle_skills(request):
    return web.json_response(skill_install_status())

async def handle_ecosystem(request):
    return web.json_response(ecosystem_map())

async def handle_generate(request):
    try:
        body = await request.json()
    except Exception:
        body = {}
    if not (isinstance(body, dict) and body.get("confirm") is True):
        return web.json_response(
            {"error": "Regenerating writes instruction files and skill "
                      "symlinks in this repo. Re-submit with {\"confirm\": true}."},
            status=403)
    return web.json_response(generate())

def register_agent_shells_routes(app):
    app.router.add_get("/api/agent-shells", handle_shells)
    app.router.add_get("/api/agent-shells/instructions", handle_instructions)
    app.router.add_get("/api/agent-shells/skills", handle_skills)
    app.router.add_get("/api/agent-shells/ecosystem", handle_ecosystem)
    app.router.add_post("/api/agent-shells/generate", handle_generate)
    app.router.add_get("/api/agent-shells/{id}/mcp-config", handle_mcp_config)
