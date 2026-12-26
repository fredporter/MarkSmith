"""MarkSmith install roles: Linux Server and Mac.

One repo, two products. Skills stay in skills/<name>/SKILL.md.
config/product-roles.toml names which skills each role loads.
"""
from __future__ import annotations

import os
import platform
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "config" / "product-roles.toml"
SKILLS_ROOT = ROOT / "skills"


def _config() -> dict:
    return tomllib.loads(CONFIG_PATH.read_text())


def local_role() -> str:
    override = (os.environ.get("MARKSMITH_PRODUCT_ROLE") or "").strip().lower()
    if override in {"linux-server", "mac"}:
        return override
    if platform.system() == "Linux":
        return "linux-server"
    return "mac"


def role_record(role: str | None = None) -> dict:
    ident = role or local_role()
    roles = _config()["roles"]
    if ident not in roles:
        raise KeyError(f"unknown product role: {ident}")
    row = dict(roles[ident])
    row["id"] = ident
    return row


def skill_lists() -> dict[str, list[str]]:
    skills = _config()["skills"]
    return {
        "shared": list(skills.get("shared") or []),
        "linux-server": list(skills.get("linux-server") or []),
        "mac": list(skills.get("mac") or []),
    }


def skills_for(role: str | None = None) -> list[str]:
    ident = role or local_role()
    lists = skill_lists()
    if ident not in {"linux-server", "mac"}:
        raise KeyError(f"unknown product role: {ident}")
    seen: list[str] = []
    for name in lists["shared"] + lists[ident]:
        if name not in seen:
            seen.append(name)
    return seen


def skill_path(name: str) -> Path:
    return SKILLS_ROOT / name / "SKILL.md"


def present_skills(role: str | None = None) -> list[dict]:
    out = []
    for name in skills_for(role):
        path = skill_path(name)
        out.append({
            "id": name,
            "path": str(path.relative_to(ROOT)),
            "present": path.is_file(),
        })
    return out


def catalogue_skill_ids() -> set[str]:
    if not SKILLS_ROOT.is_dir():
        return set()
    return {p.parent.name for p in SKILLS_ROOT.glob("*/SKILL.md")}


def snapshot(role: str | None = None) -> dict:
    ident = role or local_role()
    record = role_record(ident)
    skills = present_skills(ident)
    return {
        "role": ident,
        "name": record["name"],
        "platform": record["platform"],
        "hosts": list(record.get("hosts") or []),
        "summary": record.get("summary") or "",
        "skills": skills,
        "skillCount": len(skills),
        "missingSkills": [s["id"] for s in skills if not s["present"]],
    }
