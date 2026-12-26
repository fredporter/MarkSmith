"""Per-device schedule text blocks in the Workflow Block Builder language.

A device schedule is a ``.ucode`` text block, the same shape as a recipe chip:

    RECIPE "wonderland"
    VERSION 1
    DEVICE wonderland
    TIMEZONE host

    CONTAINER "Night"
    STEP "Backup"
      USE backup
      AT 03:00

``TIMEZONE host`` means this machine's clock. Cronova stays the host-local
wakeup. uFlow and the maintenance scheduler still admit the work.
"""
from __future__ import annotations

import hashlib
import re
import socket
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from app.core.settings import settings

KNOWN_DEVICES = ("wonderland", "agentdigital", "everland")
LEGACY_DEVICES = {
    "macbook": "wonderland",
    "imac": "agentdigital",
    "dell-mint": "everland",
}
TIME_PATTERN = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
USE_PATTERN = re.compile(r"^[A-Za-z][A-Za-z0-9_.-]*$")
DEVICE_PATTERN = re.compile(r"^[a-z][a-z0-9-]{0,40}$")
TEMPLATE_DIR = Path(__file__).resolve().parents[3] / "config" / "schedules"


@dataclass
class ScheduleStep:
    title: str
    use: str
    at: str
    container: str
    params: dict[str, Any] = field(default_factory=dict)
    line: int = 0


@dataclass
class ScheduleBlock:
    name: str
    version: str
    device: str
    timezone: str
    steps: list[ScheduleStep]
    source: str
    diagnostics: list[dict[str, Any]]

    @property
    def ok(self) -> bool:
        return not self.diagnostics and bool(self.steps)

    @property
    def version_hash(self) -> str:
        return hashlib.sha256(self.source.encode("utf-8")).hexdigest()


def host_timezone() -> str:
    """IANA zone for this host, or UTC when the link cannot be read."""
    try:
        target = Path("/etc/localtime").resolve()
    except OSError:
        return "UTC"
    parts = target.parts
    if "zoneinfo" in parts:
        zone = "/".join(parts[parts.index("zoneinfo") + 1 :])
        if zone:
            return zone
    return "UTC"


# Live tailnet / Space names are also the product device ids.
# macbook, imac, and dell-mint remain aliases.
DEVICE_NAMES = {
    "wonderland": "wonderland",
    "agentdigital": "agentdigital",
    "everland": "everland",
    "macbook": "wonderland",
    "imac": "agentdigital",
    "dell-mint": "everland",
    "dell": "everland",
    "linux": "everland",
    "forge": "everland",
    "cmmint": "everland",
}
HUB_NAMES = frozenset({
    "everland", "dell-mint", "cmmint", "dell", "forge", "linux",
})
MAC_NAMES = frozenset({
    "wonderland", "agentdigital", "macbook", "imac",
    "freddy-imac", "freds-imac", "freddyimac",
})


def canonical_device(device: str | None) -> str:
    """Map a live name or a legacy product id onto the current product id."""
    key = (device or "").strip().lower()
    if key in LEGACY_DEVICES:
        return LEGACY_DEVICES[key]
    if key in DEVICE_NAMES:
        return DEVICE_NAMES[key]
    return key


def device_id(hostname: str | None = None) -> str:
    """Stable device id: wonderland, agentdigital, or everland."""
    if hostname is None:
        try:
            from app.api.modules_api import local_device

            return local_device()
        except Exception:
            hostname = socket.gethostname()
    name = (hostname or "").strip().lower()
    short = name.split(".")[0]
    if short in DEVICE_NAMES:
        return DEVICE_NAMES[short]
    if short in HUB_NAMES or "dell" in short or "cmmint" in short or short.startswith("mint"):
        return "everland"
    if short in MAC_NAMES or "imac" in short:
        return "agentdigital" if short not in {"macbook", "wonderland"} and "macbook" not in short else "wonderland"
    if "macbook" in short:
        return "wonderland"
    slug = re.sub(r"[^a-z0-9-]+", "-", short).strip("-")
    return slug or "host"


def is_home_hub(device: str | None = None) -> bool:
    """everland is the optional always-on backbone. Macs stay independent without it."""
    return canonical_device(device or device_id()) == "everland"


def _peer_token(peer: dict) -> str:
    host = str(peer.get("host") or "").strip().lower()
    return host.split(".")[0]


def peer_allowed(local: str, peer: dict) -> bool:
    """wonderland and agentdigital talk to everland. They do not talk to each other."""
    host = _peer_token(peer)
    role = str(peer.get("role") or "").strip().lower()
    hub = (
        role == "drone"
        or host in HUB_NAMES
        or "cmmint" in host
        or "dell" in host
        or host == "everland"
    )
    if canonical_device(local) == "everland":
        return not hub
    return hub


def schedule_dir() -> Path:
    return settings.udos_home / "config" / "schedules"


def schedule_path(device: str | None = None) -> Path:
    ident = canonical_device(device or device_id())
    return schedule_dir() / f"{ident}.ucode"


def resolve_timezone(value: str) -> str:
    text = (value or "").strip()
    if not text or text.lower() == "host":
        return host_timezone()
    return text


def _diag(diagnostics: list[dict[str, Any]], line: int, code: str, message: str) -> None:
    diagnostics.append({"line": line, "code": code, "message": message})


def _literal(token: str) -> Any:
    token = token.strip()
    if len(token) >= 2 and token[0] == '"' and token[-1] == '"':
        return token[1:-1]
    if token in ("true", "false"):
        return token == "true"
    if re.fullmatch(r"-?\d+", token):
        return int(token)
    if re.fullmatch(r"-?\d+\.\d+", token):
        return float(token)
    return token


def compile_schedule(text: str, *, expect_device: str | None = None) -> dict[str, Any]:
    """Compile one schedule text block. Diagnostics carry line numbers."""
    diagnostics: list[dict[str, Any]] = []
    name = ""
    version = ""
    device = ""
    timezone = ""
    container = "Schedule"
    steps: list[ScheduleStep] = []
    current: ScheduleStep | None = None

    def finish() -> None:
        nonlocal current
        if current is None:
            return
        if not current.use:
            _diag(diagnostics, current.line, "missing_use", f"STEP '{current.title}' has no USE target")
        if not current.at:
            _diag(diagnostics, current.line, "missing_at", f"STEP '{current.title}' needs AT HH:MM")
        steps.append(current)
        current = None

    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        upper = line.upper()
        if upper.startswith("RECIPE"):
            finish()
            match = re.fullmatch(r'RECIPE\s+"([^"]+)"\s*', line, re.IGNORECASE)
            if not match:
                _diag(diagnostics, lineno, "invalid_recipe_header", 'RECIPE must be followed by a quoted title: RECIPE "..."')
            else:
                name = match.group(1)
            continue
        if upper.startswith("VERSION"):
            match = re.fullmatch(r"VERSION\s+(\S+)\s*", line, re.IGNORECASE)
            if not match:
                _diag(diagnostics, lineno, "invalid_version", "VERSION must name a version token")
            else:
                version = match.group(1)
            continue
        if upper.startswith("DEVICE"):
            match = re.fullmatch(r"DEVICE\s+(\S+)\s*", line, re.IGNORECASE)
            if not match or not DEVICE_PATTERN.match(match.group(1)):
                _diag(diagnostics, lineno, "invalid_device", "DEVICE must be a lowercase id such as macbook")
            else:
                device = match.group(1)
            continue
        if upper.startswith("TIMEZONE"):
            match = re.fullmatch(r"TIMEZONE\s+(\S+)\s*", line, re.IGNORECASE)
            if not match:
                _diag(diagnostics, lineno, "invalid_timezone", "TIMEZONE must be host or an IANA zone")
            else:
                timezone = match.group(1)
            continue
        if upper.startswith("CONTAINER"):
            finish()
            match = re.fullmatch(r'CONTAINER\s+"([^"]+)"\s*', line, re.IGNORECASE)
            if not match:
                _diag(diagnostics, lineno, "invalid_container", 'CONTAINER must be followed by a quoted title: CONTAINER "..."')
            else:
                container = match.group(1)
            continue
        if upper.startswith("STEP"):
            finish()
            match = re.fullmatch(r'STEP\s+"([^"]*)"\s*', line, re.IGNORECASE)
            if not match:
                _diag(diagnostics, lineno, "invalid_step", 'STEP must be followed by a quoted title: STEP "..."')
                continue
            current = ScheduleStep(title=match.group(1), use="", at="", container=container, line=lineno)
            continue
        if current is None:
            _diag(diagnostics, lineno, "unexpected_line", f"Unexpected line outside a STEP: '{line}'")
            continue
        if upper.startswith("USE"):
            match = re.fullmatch(r"USE\s+(\S+)\s*", line, re.IGNORECASE)
            if not match or not USE_PATTERN.match(match.group(1)):
                _diag(diagnostics, lineno, "invalid_use", "USE must name one chip, skill, snack, script, or workflow")
            else:
                current.use = match.group(1)
            continue
        if upper.startswith("AT"):
            match = re.fullmatch(r"AT\s+(\S+)\s*", line, re.IGNORECASE)
            if not match or not TIME_PATTERN.match(match.group(1)):
                _diag(diagnostics, lineno, "invalid_at", "AT must be a local time HH:MM")
            else:
                current.at = match.group(1)
            continue
        if upper.startswith("WITH"):
            match = re.fullmatch(r"WITH\s+(\S+)\s*=\s*(.+)", line, re.IGNORECASE)
            if not match:
                _diag(diagnostics, lineno, "invalid_with", "WITH must be: WITH param = value")
            else:
                current.params[match.group(1)] = _literal(match.group(2))
            continue
        _diag(diagnostics, lineno, "unexpected_line", f"Unexpected line in STEP: '{line}'")
    finish()

    if not name:
        _diag(diagnostics, 1, "missing_recipe", 'Schedule must start with RECIPE "title"')
    if not version:
        _diag(diagnostics, 1, "missing_version", "Schedule must declare VERSION")
    if not device:
        _diag(diagnostics, 1, "missing_device", "Schedule must declare DEVICE")
    if not timezone:
        _diag(diagnostics, 1, "missing_timezone", "Schedule must declare TIMEZONE")
    if not steps:
        _diag(diagnostics, len(text.splitlines()) or 1, "no_steps", "Schedule declares no STEP blocks")
    if expect_device and device and device != expect_device:
        _diag(diagnostics, 1, "device_mismatch", f"This file is for {device}, and this host is {expect_device}")

    block = ScheduleBlock(
        name=name,
        version=version,
        device=device,
        timezone=timezone,
        steps=steps,
        source=text,
        diagnostics=diagnostics,
    )
    return block_payload(block)


def block_payload(block: ScheduleBlock) -> dict[str, Any]:
    containers: list[dict[str, Any]] = []
    index: dict[str, dict[str, Any]] = {}
    for step in block.steps:
        bucket = index.get(step.container)
        if bucket is None:
            bucket = {"title": step.container, "steps": []}
            index[step.container] = bucket
            containers.append(bucket)
        bucket["steps"].append(
            {
                "title": step.title,
                "use": step.use,
                "at": step.at,
                "params": step.params,
                "kind": chip_kind(step.use),
            }
        )
    return {
        "ok": block.ok,
        "name": block.name,
        "version": block.version,
        "version_hash": block.version_hash,
        "device": block.device,
        "timezone": block.timezone,
        "timezone_resolved": resolve_timezone(block.timezone) if block.timezone else "",
        "containers": containers,
        "steps": [
            {
                "title": step.title,
                "use": step.use,
                "at": step.at,
                "container": step.container,
                "params": step.params,
                "kind": chip_kind(step.use),
            }
            for step in block.steps
        ],
        "diagnostics": block.diagnostics,
        "source": block.source,
    }


def chip_kind(use: str) -> str:
    if use.startswith("snack."):
        return "snack"
    if use.startswith("script."):
        return "script"
    if use.startswith("workflow."):
        return "workflow"
    return "skill"


def render_schedule(payload: dict[str, Any]) -> str:
    """Write a compiled schedule back to the Block Builder text shape."""
    lines = [
        f'RECIPE "{payload.get("name") or payload.get("device") or "schedule"}"',
        f'VERSION {payload.get("version") or "1"}',
        f'DEVICE {payload.get("device") or device_id()}',
        f'TIMEZONE {payload.get("timezone") or "host"}',
        "",
    ]
    current = None
    for step in payload.get("steps") or []:
        container = str(step.get("container") or "Schedule")
        if container != current:
            lines.append(f'CONTAINER "{container}"')
            current = container
        lines.append(f'STEP "{step.get("title") or step.get("use")}"')
        lines.append(f'  USE {step.get("use")}')
        lines.append(f'  AT {step.get("at")}')
        for key, value in (step.get("params") or {}).items():
            rendered = f'"{value}"' if isinstance(value, str) else str(value).lower() if isinstance(value, bool) else str(value)
            lines.append(f"  WITH {key} = {rendered}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def template_text(device: str) -> str:
    ident = canonical_device(device) or device
    path = TEMPLATE_DIR / f"{ident}.ucode"
    if path.is_file():
        return path.read_text(encoding="utf-8")
    return render_schedule(
        {
            "name": device,
            "version": "1",
            "device": device,
            "timezone": "host",
            "steps": [],
        }
    )


def _legacy_schedule_path(device: str) -> Path | None:
    ident = canonical_device(device)
    for legacy, current in LEGACY_DEVICES.items():
        if current == ident:
            path = schedule_dir() / f"{legacy}.ucode"
            if path.is_file():
                return path
    return None


def _rewrite_device_lines(text: str, device: str) -> str:
    lines = []
    for line in text.splitlines():
        if line.startswith("RECIPE "):
            lines.append(f'RECIPE "{device}"')
        elif line.startswith("DEVICE "):
            lines.append(f"DEVICE {device}")
        else:
            lines.append(line)
    return "\n".join(lines).rstrip() + "\n"


def ensure_schedule(device: str | None = None) -> Path:
    """Create this device's runtime file from the repo template when it is absent.

    A leftover ``macbook.ucode`` / ``imac.ucode`` / ``dell-mint.ucode`` is copied
    onto the current product id and the DEVICE line is rewritten. The old file
    stays in place.
    """
    ident = canonical_device(device or device_id())
    path = schedule_path(ident)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        legacy = _legacy_schedule_path(ident)
        if legacy is not None:
            path.write_text(_rewrite_device_lines(legacy.read_text(encoding="utf-8"), ident),
                            encoding="utf-8")
        else:
            path.write_text(template_text(ident), encoding="utf-8")
    return path


def load_schedule(device: str | None = None, *, create: bool = False) -> dict[str, Any]:
    ident = canonical_device(device or device_id())
    path = ensure_schedule(ident) if create else schedule_path(ident)
    if not path.exists():
        legacy = _legacy_schedule_path(ident)
        if legacy is not None and not create:
            text = _rewrite_device_lines(legacy.read_text(encoding="utf-8"), ident)
            compiled = compile_schedule(text, expect_device=ident)
            compiled["path"] = str(legacy)
            compiled["present"] = True
            return compiled
    if not path.exists():
        compiled = compile_schedule(template_text(ident), expect_device=ident)
        compiled["path"] = str(path)
        compiled["present"] = False
        return compiled
    text = path.read_text(encoding="utf-8")
    compiled = compile_schedule(text, expect_device=ident if ident == device_id() else None)
    compiled["path"] = str(path)
    compiled["present"] = True
    return compiled


def save_schedule(text: str, device: str | None = None) -> dict[str, Any]:
    ident = canonical_device(device or device_id())
    compiled = compile_schedule(text, expect_device=ident)
    if not compiled["ok"]:
        return compiled
    path = schedule_path(ident)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8")
    compiled["path"] = str(path)
    compiled["present"] = True
    compiled["saved_at"] = datetime.now().astimezone().isoformat()
    return compiled


def maintenance_times(device: str | None = None) -> dict[str, str]:
    """Skill id to HH:MM from the device block, when the block compiles."""
    compiled = load_schedule(device, create=False)
    if not compiled.get("present") or not compiled.get("ok"):
        return {}
    times: dict[str, str] = {}
    for step in compiled.get("steps") or []:
        if step.get("kind") == "skill" and step.get("at"):
            times[str(step["use"])] = str(step["at"])
    return times


def workflow_steps(device: str | None = None) -> list[dict[str, Any]]:
    compiled = load_schedule(device, create=False)
    if not compiled.get("present") or not compiled.get("ok"):
        return []
    zone = compiled.get("timezone_resolved") or host_timezone()
    rows = []
    for step in compiled.get("steps") or []:
        use = str(step.get("use") or "")
        if not use.startswith("workflow.") or not step.get("at"):
            continue
        workflow_id = use.split(".", 1)[1]
        rows.append(
            {
                "schedule_id": f"block-{compiled.get('device')}-{workflow_id}",
                "workflow_id": workflow_id,
                "owner": "default",
                "kind": "calendar",
                "revision": 1,
                "timezone": zone,
                "local_time": step["at"],
                "delay_seconds": 0,
                "enabled": True,
            }
        )
    return rows


def schedule_summary(device: str | None = None) -> dict[str, Any]:
    """Read-only projection for ops and fleet rows. Does not create the file."""
    compiled = load_schedule(device, create=False)
    return {
        "device": compiled.get("device") or device or device_id(),
        "present": bool(compiled.get("present")),
        "ok": bool(compiled.get("ok")),
        "timezone": compiled.get("timezone_resolved") or "",
        "chips": [
            {"title": step.get("title"), "use": step.get("use"), "at": step.get("at"), "kind": step.get("kind")}
            for step in compiled.get("steps") or []
        ],
        "diagnostics": compiled.get("diagnostics") or [],
    }
