"""Sonic Desktop Compiler API — CmMint config sheets, dry-run only.

Prose -> $VARIABLE TOML config sheet -> variable chips -> compile capsule
(dry-run manifest) -> reflash plan (dry-run, serial-guarded).

Safety contract (Fred 2026-12-25 lane 5+6):
- This module NEVER writes a USB device, never shells out, and never writes
  files. Compile/reflash are dry-run plans with content hashes only.
- A request with dry_run != True is refused (403), not downgraded silently.
- Reflash requires target_serial == confirm_serial (exact, case-sensitive).
- $VARIABLE naming follows Sonic docs/SYSTEM-VARIABLES-AND-THEMES.md:
  $UPPER_SNAKE, fail-closed on unresolved references, secrets only as
  snackbar:// references (none are needed by a desktop sheet).

Endpoints (registered in app/api/routes.py):
  GET  /api/sonic/desktop/schema
  GET  /api/sonic/desktop/default-sheet?style=classic-modern|flat-modern
  POST /api/sonic/desktop/prose     {prose}
  POST /api/sonic/desktop/validate  {sheet}
  POST /api/sonic/desktop/compile   {sheet, dry_run: true}
  POST /api/sonic/desktop/reflash   {capsule_id, target_serial,
                                     confirm_serial, dry_run: true}
"""
from __future__ import annotations

import hashlib
import json
import re
import tomllib
from dataclasses import dataclass

from aiohttp import web


# ---------------------------------------------------------------- schema ---
# (name, group, label, kind, default, choices-or-(min,max))
# kind: enum | int | bool | string | color | list
@dataclass(frozen=True)
class Var:
    name: str
    group: str
    label: str
    kind: str
    default: object
    choices: tuple = ()
    bounds: tuple = ()


VARIABLES: tuple[Var, ...] = (
    # desktop / theme
    Var("DESKTOP_STYLE", "Desktop", "Desktop style", "enum", "classic-modern",
        ("classic-modern", "flat-modern")),
    Var("DESKTOP_THEME_PACK", "Desktop", "Theme pack", "enum", "usx",
        ("usx", "kingdom", "hitchhikers", "stranger-things", "lonely-planet", "nethack")),
    Var("DESKTOP_SESSION", "Desktop", "Session", "enum", "cinnamon",
        ("cinnamon", "xfce")),
    Var("DESKTOP_WALLPAPER", "Desktop", "Wallpaper", "enum", "system7-pattern",
        ("system7-pattern", "flat-gradient", "solid", "none")),
    Var("DESKTOP_ICON_SIZE", "Desktop", "Desktop icon size (px)", "int", 64, bounds=(24, 96)),
    Var("DESKTOP_SHOW_ICONS", "Desktop", "Show desktop icons", "bool", True),
    # Bootstrap colours (semantic names, hex values)
    Var("DESKTOP_COLOR_PRIMARY", "Colours", "Bootstrap primary", "color", "#0d6efd"),
    Var("DESKTOP_COLOR_SECONDARY", "Colours", "Bootstrap secondary", "color", "#6c757d"),
    Var("DESKTOP_COLOR_SUCCESS", "Colours", "Bootstrap success", "color", "#198754"),
    Var("DESKTOP_COLOR_DANGER", "Colours", "Bootstrap danger", "color", "#dc3545"),
    Var("DESKTOP_COLOR_WARNING", "Colours", "Bootstrap warning", "color", "#ffc107"),
    Var("DESKTOP_COLOR_INFO", "Colours", "Bootstrap info", "color", "#0dcaf0"),
    Var("DESKTOP_COLOR_BACKGROUND", "Colours", "Background", "color", "#ffffff"),
    Var("DESKTOP_COLOR_SURFACE", "Colours", "Surface", "color", "#f8f9fa"),
    Var("DESKTOP_COLOR_TEXT", "Colours", "Text", "color", "#212529"),
    Var("DESKTOP_DARK_MODE", "Colours", "Dark mode", "bool", False),
    # fonts / sizes
    Var("DESKTOP_FONT_UI", "Fonts", "UI font", "string", "Inter"),
    Var("DESKTOP_FONT_MONO", "Fonts", "Mono font", "string", "JetBrains Mono"),
    Var("DESKTOP_FONT_PRE_MINT", "Fonts", "Pre-Mint font", "enum", "PressStart2P",
        ("PressStart2P", "VT323", "system")),
    Var("DESKTOP_FONT_SIZE_UI", "Fonts", "UI font size (pt)", "int", 11, bounds=(8, 24)),
    Var("DESKTOP_FONT_SIZE_PRE_MINT", "Fonts", "Pre-Mint size (px, 10-foot)", "int", 32, bounds=(12, 96)),
    Var("DESKTOP_TEXT_SCALE", "Fonts", "Text scale (%)", "int", 100, bounds=(75, 200)),
    # panel / menu / dashboard / popcorn
    Var("DESKTOP_PANEL_POSITION", "Panel & menu", "Panel position", "enum", "bottom",
        ("bottom", "top", "left", "right")),
    Var("DESKTOP_PANEL_HEIGHT", "Panel & menu", "Panel height (px)", "int", 48, bounds=(32, 96)),
    Var("DESKTOP_MENU_STYLE", "Panel & menu", "Start menu", "enum", "diamond",
        ("diamond", "classic", "grid")),
    Var("DESKTOP_DASHBOARD", "Panel & menu", "Dashboard", "enum", "diamond-large-icons",
        ("diamond-large-icons", "grid", "none")),
    Var("DESKTOP_DASHBOARD_SIDEBAR", "Panel & menu", "Dashboard sidebar", "bool", False),
    Var("DESKTOP_POPCORN_ENABLED", "Panel & menu", "Popcorn panel", "bool", True),
    Var("DESKTOP_POPCORN_POSITION", "Panel & menu", "Popcorn position", "enum", "panel-end",
        ("panel-end", "panel-start", "dashboard")),
    # apps / browser
    Var("DESKTOP_APPS", "Apps", "Installed apps", "list",
        ["marksmith", "snackbar", "feedmachine", "libreoffice", "vlc", "gimp", "vscode"]),
    Var("DESKTOP_BROWSER", "Apps", "Default browser", "enum", "chrome",
        ("chrome", "firefox", "zen", "chromium")),
    Var("DESKTOP_BROWSER_SECONDARY", "Apps", "Secondary browser", "enum", "firefox",
        ("chrome", "firefox", "zen", "chromium", "none")),
    Var("DESKTOP_BROWSER_HOMEPAGE", "Apps", "Browser homepage", "string", "about:blank"),
    Var("DESKTOP_TERMINAL", "Apps", "Terminal", "enum", "sonic-terminal",
        ("sonic-terminal", "gnome-terminal", "xfce4-terminal")),
    # Finder (Nemo) + Classic Modern v1.0 style
    Var("DESKTOP_THEME_VERSION", "Classic Modern", "Theme pack version", "string", "1.0.0"),
    Var("DESKTOP_BORDER_STYLE", "Classic Modern", "Border style", "enum", "flat-mono",
        ("flat-mono", "bevel")),
    Var("DESKTOP_PATTERN", "Classic Modern", "Desktop pattern", "enum", "mono-dither-50",
        ("mono-dither-50", "dots", "diagonal", "weave", "bricks", "pinstripe")),
    Var("DESKTOP_FONT_DESKTOP_ICONS", "Classic Modern", "Desktop icon label font", "string", "ChicagoFLF 14"),
    Var("DESKTOP_ICON_LABEL_STYLE", "Classic Modern", "Desktop label style", "enum",
        "white-plaque-black-text", ("white-plaque-black-text", "plain")),
    Var("DESKTOP_FONT_MENU_TOOLBAR", "Classic Modern", "Menu/toolbar font", "string", "ChicagoFLF 12"),
    Var("DESKTOP_TOOLBAR_BUTTON", "Classic Modern", "Toolbar button (px)", "int", 28, bounds=(20, 48)),
    Var("DESKTOP_TOOLBAR_ICON", "Classic Modern", "Toolbar icon (px)", "int", 20, bounds=(12, 32)),
    Var("DESKTOP_NEMO_ICON_ZOOM", "Finder", "Finder icon zoom", "enum", "large",
        ("smaller", "small", "standard", "large")),
    Var("DESKTOP_NEMO_THUMBNAIL_SIZE", "Finder", "Finder thumbnail (px)", "int", 64, bounds=(24, 128)),
    Var("DESKTOP_NEMO_TOOLBAR_BUTTON", "Finder", "Finder toolbar button (px)", "int", 28, bounds=(20, 48)),
    Var("DESKTOP_NEMO_TOOLBAR_ICON", "Finder", "Finder toolbar icon (px)", "int", 20, bounds=(12, 32)),
    Var("DESKTOP_NEMO_SCROLLBAR_WIDTH", "Finder", "Finder scrollbar (px)", "int", 10, bounds=(6, 24)),
    Var("DESKTOP_TITLEBAR_FONT", "Finder", "Titlebar font", "string", "ChicagoFLF 14"),
    Var("DESKTOP_TITLEBAR_STYLE", "Finder", "Titlebar style", "enum", "system7-pinstripe-centred",
        ("system7-pinstripe-centred", "plain")),
    # Ventoy / USB
    Var("VENTOY_MENU_STYLE", "Ventoy & USB", "Ventoy menu", "enum", "sonic-terminal",
        ("sonic-terminal", "classic-modern", "flat-modern", "stock")),
    Var("VENTOY_TIMEOUT_SECONDS", "Ventoy & USB", "Ventoy timeout (s, 0=wait)", "int", 10, bounds=(0, 120)),
    Var("VENTOY_DEFAULT_IMAGE", "Ventoy & USB", "Default image", "string", "CmMint.iso"),
    Var("VENTOY_PERSISTENCE", "Ventoy & USB", "Persistence", "bool", False),
    Var("USB_LABEL", "Ventoy & USB", "USB label", "string", "SONIC"),
    Var("USB_FILESYSTEM", "Ventoy & USB", "USB filesystem", "enum", "exfat",
        ("exfat", "fat32", "ntfs")),
)
BY_NAME = {v.name: v for v in VARIABLES}
SECTIONS = ("variables", "desktop", "theme", "fonts", "panel", "apps", "ventoy", "usb", "finder")
VAR_RE = re.compile(r"\$\{?([A-Z][A-Z0-9]*(?:_[A-Z0-9]+)*)\}?")
HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
BANNED_GENERIC = {"NAME", "PORT", "ROOT", "BASE", "API", "WORKSPACE", "SPOOL", "BUFFER"}
SECRET_SUFFIXES = ("_TOKEN", "_KEY", "_SECRET", "_PASSWORD", "_APP_PASSWORD_SECRET")


def defaults(style: str = "classic-modern") -> dict:
    vals = {v.name: (list(v.default) if isinstance(v.default, list) else v.default)
            for v in VARIABLES}
    if style == "flat-modern":
        vals.update(DESKTOP_STYLE="flat-modern", DESKTOP_WALLPAPER="flat-gradient",
                    VENTOY_MENU_STYLE="flat-modern")
    elif style != "classic-modern":
        raise ValueError(f"unknown style: {style}")
    return vals


def _toml_value(v: object) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, list):
        return "[" + ", ".join(json.dumps(x) for x in v) + "]"
    return json.dumps(str(v))


def render_sheet(vals: dict, prose: str = "") -> str:
    """Editable $VARIABLE sheet: [variables] defaults, sections reference them."""
    lines = [
        "# CmMint desktop / USB config sheet — edit values, keep $NAMES.",
        "# Schema: Sonic docs/config/desktop/README.md · Parser: MarkSmith desktop_compiler_api",
    ]
    if prose:
        lines.append(f"# Prose: {prose.strip()[:200]}")
    lines += ["", "[variables]"]
    group = None
    for var in VARIABLES:
        if var.group != group:
            group = var.group
            lines.append(f"# {group}")
        lines.append(f"{var.name} = {_toml_value(vals[var.name])}")
    lines += [
        "", "[desktop]",
        'style = "$DESKTOP_STYLE"', 'session = "$DESKTOP_SESSION"',
        'wallpaper = "$DESKTOP_WALLPAPER"', 'icon_size = "$DESKTOP_ICON_SIZE"',
        "", "[theme]",
        'theme_pack = "$DESKTOP_THEME_PACK"', 'primary = "$DESKTOP_COLOR_PRIMARY"',
        'background = "$DESKTOP_COLOR_BACKGROUND"', 'text = "$DESKTOP_COLOR_TEXT"',
        'dark_mode = "$DESKTOP_DARK_MODE"',
        "", "[fonts]",
        'ui = "$DESKTOP_FONT_UI"', 'mono = "$DESKTOP_FONT_MONO"',
        'pre_mint = "$DESKTOP_FONT_PRE_MINT"', 'ui_size = "$DESKTOP_FONT_SIZE_UI"',
        "", "[panel]",
        'position = "$DESKTOP_PANEL_POSITION"', 'height = "$DESKTOP_PANEL_HEIGHT"',
        'menu = "$DESKTOP_MENU_STYLE"', 'dashboard = "$DESKTOP_DASHBOARD"',
        'popcorn = "$DESKTOP_POPCORN_ENABLED"',
        "", "[apps]",
        'installed = "$DESKTOP_APPS"', 'browser = "$DESKTOP_BROWSER"',
        'homepage = "$DESKTOP_BROWSER_HOMEPAGE"', 'terminal = "$DESKTOP_TERMINAL"',
        "", "[finder]",
        'icon_zoom = "$DESKTOP_NEMO_ICON_ZOOM"',
        'thumbnail_size = "$DESKTOP_NEMO_THUMBNAIL_SIZE"',
        'toolbar_button = "$DESKTOP_NEMO_TOOLBAR_BUTTON"',
        'toolbar_icon = "$DESKTOP_NEMO_TOOLBAR_ICON"',
        'scrollbar_width = "$DESKTOP_NEMO_SCROLLBAR_WIDTH"',
        'titlebar_font = "$DESKTOP_TITLEBAR_FONT"',
        'desktop_icon_font = "$DESKTOP_FONT_DESKTOP_ICONS"',
        'menu_toolbar_font = "$DESKTOP_FONT_MENU_TOOLBAR"',
        'border_style = "$DESKTOP_BORDER_STYLE"',
        'pattern = "$DESKTOP_PATTERN"',
        'theme_version = "$DESKTOP_THEME_VERSION"',
        "", "[ventoy]",
        'menu_style = "$VENTOY_MENU_STYLE"', 'timeout_seconds = "$VENTOY_TIMEOUT_SECONDS"',
        'default_image = "$VENTOY_DEFAULT_IMAGE"', 'persistence = "$VENTOY_PERSISTENCE"',
        "", "[usb]",
        'label = "$USB_LABEL"', 'filesystem = "$USB_FILESYSTEM"', "",
    ]
    return "\n".join(lines)


def chips(vals: dict) -> list[dict]:
    """Variable blocks/chips representation for the UI (one chip per variable)."""
    out = []
    for var in VARIABLES:
        out.append({
            "name": f"${var.name}", "key": var.name, "group": var.group,
            "label": var.label, "kind": var.kind, "value": vals[var.name],
            "choices": list(var.choices), "bounds": list(var.bounds),
        })
    return out


def validate_sheet(text: str) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    try:
        doc = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        return {"ok": False, "errors": [f"TOML parse error: {exc}"], "warnings": [],
                "variables": {}, "chips": []}
    for section in doc:
        if section not in SECTIONS:
            errors.append(f"unknown section [{section}] (allowed: {', '.join(SECTIONS)})")
    raw = doc.get("variables")
    if not isinstance(raw, dict):
        errors.append("missing [variables] table")
        raw = {}
    vals = defaults()
    for name, value in raw.items():
        if name in BANNED_GENERIC:
            errors.append(f"${name} is a banned generic name; qualify it")
            continue
        if name.endswith(SECRET_SUFFIXES) and not (
                isinstance(value, str) and value.startswith("snackbar://")):
            errors.append(f"${name} must hold a snackbar:// reference, never a literal secret")
            continue
        var = BY_NAME.get(name)
        if var is None:
            errors.append(f"unknown variable ${name} (not in desktop schema)")
            continue
        err = _check(var, value)
        if err:
            errors.append(err)
        else:
            vals[name] = value
    for name in BY_NAME:
        if name not in raw:
            warnings.append(f"${name} not set; default {vals[name]!r} applies")
    # Fail-closed $ reference check across every other section.
    for section, table in doc.items():
        if section == "variables" or not isinstance(table, dict):
            continue
        for key, value in table.items():
            if isinstance(value, str):
                for ref in VAR_RE.findall(value):
                    if ref not in BY_NAME and ref not in ("HOME", "USER", "HOSTNAME"):
                        errors.append(f"[{section}] {key}: unresolved ${ref}")
    return {"ok": not errors, "errors": errors, "warnings": warnings,
            "variables": vals, "chips": chips(vals) if not errors else []}


def _check(var: Var, value: object) -> str | None:
    if var.kind == "bool" and not isinstance(value, bool):
        return f"${var.name} must be true/false"
    if var.kind == "int":
        if not isinstance(value, int) or isinstance(value, bool):
            return f"${var.name} must be an integer"
        lo, hi = var.bounds
        if not lo <= value <= hi:
            return f"${var.name}={value} outside {lo}..{hi}"
    if var.kind == "enum" and value not in var.choices:
        return f"${var.name}={value!r} not one of {list(var.choices)}"
    if var.kind == "color" and not (isinstance(value, str) and HEX_RE.match(value)):
        return f"${var.name} must be a #rrggbb colour"
    if var.kind == "string" and not (isinstance(value, str) and value.strip()):
        return f"${var.name} must be a non-empty string"
    if var.kind == "list" and not (
            isinstance(value, list) and value and all(isinstance(x, str) and x for x in value)):
        return f"${var.name} must be a non-empty list of app names"
    return None


# ------------------------------------------------------------ prose -> sheet
# Deterministic keyword compiler (no LLM, no network): every change is
# reported in `notes` so Fred can see exactly why a chip moved.
_BOOTSTRAP = {"blue": "#0d6efd", "green": "#198754", "red": "#dc3545",
              "yellow": "#ffc107", "cyan": "#0dcaf0", "purple": "#6f42c1",
              "orange": "#fd7e14", "pink": "#d63384", "teal": "#20c997"}
_APPS = ("marksmith", "snackbar", "feedmachine", "libreoffice", "vlc", "gimp",
         "vscode", "steam", "betterbird", "thunderbird", "obsidian")


def prose_to_sheet(prose: str) -> dict:
    text = f" {prose.lower()} "
    vals, notes = defaults(), []

    def setv(name, value, why):
        if vals[name] != value:
            vals[name] = value
            notes.append(f"${name} = {value!r} ({why})")

    if "flat modern" in text or "flat-modern" in text:
        vals = defaults("flat-modern")
        notes.append("$DESKTOP_STYLE = 'flat-modern' (prose: flat modern)")
    if "classic" in text or "system 7" in text or "system7" in text:
        setv("DESKTOP_STYLE", "classic-modern", "classic/System 7")
        setv("DESKTOP_WALLPAPER", "system7-pattern", "classic/System 7")
    if "xfce" in text or "light" in text or "old pc" in text:
        setv("DESKTOP_SESSION", "xfce", "light/old hardware")
    if "dark" in text:
        setv("DESKTOP_DARK_MODE", True, "dark")
        setv("DESKTOP_COLOR_BACKGROUND", "#212529", "dark")
        setv("DESKTOP_COLOR_SURFACE", "#343a40", "dark")
        setv("DESKTOP_COLOR_TEXT", "#f8f9fa", "dark")
    for colour, hexval in _BOOTSTRAP.items():
        if colour in text:
            setv("DESKTOP_COLOR_PRIMARY", hexval, f"Bootstrap {colour}")
            break
    if any(w in text for w in ("large text", "bigger text", "large font", "10-foot", "10 foot", "tv")):
        setv("DESKTOP_FONT_SIZE_UI", 14, "large text")
        setv("DESKTOP_TEXT_SCALE", 125, "large text")
        setv("DESKTOP_FONT_SIZE_PRE_MINT", 48, "10-foot pre-Mint")
    if "small text" in text or "compact" in text:
        setv("DESKTOP_FONT_SIZE_UI", 10, "compact")
        setv("DESKTOP_PANEL_HEIGHT", 40, "compact")
    for pos in ("top", "bottom", "left", "right"):
        if f"panel {pos}" in text or f"{pos} panel" in text:
            setv("DESKTOP_PANEL_POSITION", pos, f"{pos} panel")
    if "no popcorn" in text or "without popcorn" in text:
        setv("DESKTOP_POPCORN_ENABLED", False, "no Popcorn")
    elif "popcorn" in text:
        setv("DESKTOP_POPCORN_ENABLED", True, "Popcorn")
    if "diamond" in text:
        setv("DESKTOP_MENU_STYLE", "diamond", "Diamond menu")
        setv("DESKTOP_DASHBOARD", "diamond-large-icons", "Diamond dashboard")
        setv("DESKTOP_DASHBOARD_SIDEBAR", False, "Diamond, no sidebar")
    for browser in ("chrome", "firefox", "zen", "chromium"):
        if browser in text:
            setv("DESKTOP_BROWSER", browser, f"{browser} browser")
            break
    apps = [a for a in _APPS if a in text]
    if apps:
        merged = list(dict.fromkeys(vals["DESKTOP_APPS"] + apps))
        setv("DESKTOP_APPS", merged, "apps named in prose")
    m = re.search(r"(\d{1,3})\s*(?:s|sec|seconds)\b", text)
    if m and ("ventoy" in text or "timeout" in text or "boot" in text):
        setv("VENTOY_TIMEOUT_SECONDS", min(120, int(m.group(1))), "Ventoy timeout")
    if "persistence" in text or "persistent" in text:
        setv("VENTOY_PERSISTENCE", True, "persistence")
    if "pressstart" in text.replace(" ", "") or "press start" in text:
        setv("DESKTOP_FONT_PRE_MINT", "PressStart2P", "PressStart2P pre-Mint")
    for pack in ("kingdom", "hitchhiker", "stranger things", "lonely planet", "nethack"):
        if pack in text:
            setv("DESKTOP_THEME_PACK", pack.replace(" ", "-").replace("hitchhiker", "hitchhikers"),
                 f"{pack} theme pack")
    sheet = render_sheet(vals, prose)
    result = validate_sheet(sheet)
    return {"sheet": sheet, "notes": notes or ["No keywords matched; Classic Modern defaults."],
            **result}


def compile_capsule(sheet: str) -> dict:
    result = validate_sheet(sheet)
    if not result["ok"]:
        return {"ok": False, "errors": result["errors"]}
    canonical = json.dumps(result["variables"], sort_keys=True)
    digest = hashlib.sha256(canonical.encode()).hexdigest()
    vals = result["variables"]
    return {
        "ok": True, "dry_run": True, "capsule_id": f"capsule-{digest[:16]}",
        "sha256": digest, "style": vals["DESKTOP_STYLE"],
        "manifest": [
            {"path": "config-sheet.toml", "source": "edited sheet", "bytes": len(sheet.encode())},
            {"path": "theme/usx-tokens.css", "source": f"theme pack {vals['DESKTOP_THEME_PACK']}"},
            {"path": "ventoy/ventoy.json", "source": f"menu {vals['VENTOY_MENU_STYLE']}, timeout {vals['VENTOY_TIMEOUT_SECONDS']}s"},
            {"path": "desktop/panel.json", "source": f"{vals['DESKTOP_PANEL_POSITION']} panel, {vals['DESKTOP_MENU_STYLE']} menu, Popcorn {'on' if vals['DESKTOP_POPCORN_ENABLED'] else 'off'}"},
            {"path": "desktop/apps.txt", "source": ", ".join(vals["DESKTOP_APPS"])},
        ],
        "note": "Dry-run manifest only — nothing written. Real capsule build is a Sonic lane.",
    }


# ---------------------------------------------------------------- handlers --
async def _json(request: web.Request) -> dict:
    try:
        body = await request.json()
    except Exception:
        return {}
    return body if isinstance(body, dict) else {}


def _dry_run_guard(body: dict):
    if body.get("dry_run") is not True:
        return web.json_response(
            {"ok": False, "error": "dry_run:true required — actual compile/reflash is not available here"},
            status=403)
    return None


async def handle_schema(request):
    return web.json_response({"ok": True, "variables": [
        {"name": f"${v.name}", "key": v.name, "group": v.group, "label": v.label,
         "kind": v.kind, "default": v.default, "choices": list(v.choices),
         "bounds": list(v.bounds)} for v in VARIABLES],
        "sections": list(SECTIONS)})


async def handle_default_sheet(request):
    style = request.query.get("style", "classic-modern")
    try:
        vals = defaults(style)
    except ValueError as exc:
        return web.json_response({"ok": False, "error": str(exc)}, status=400)
    return web.json_response({"ok": True, "sheet": render_sheet(vals),
                              "variables": vals, "chips": chips(vals)})


async def handle_prose(request):
    body = await _json(request)
    prose = str(body.get("prose", "")).strip()
    if not prose:
        return web.json_response({"ok": False, "error": "prose is required"}, status=400)
    return web.json_response({"ok": True, **prose_to_sheet(prose)})


async def handle_validate(request):
    body = await _json(request)
    result = validate_sheet(str(body.get("sheet", "")))
    return web.json_response(result, status=200 if result["ok"] else 422)


async def handle_compile(request):
    body = await _json(request)
    if (guard := _dry_run_guard(body)) is not None:
        return guard
    result = compile_capsule(str(body.get("sheet", "")))
    return web.json_response(result, status=200 if result["ok"] else 422)


async def handle_reflash(request):
    body = await _json(request)
    if (guard := _dry_run_guard(body)) is not None:
        return guard
    capsule = str(body.get("capsule_id", "")).strip()
    target = str(body.get("target_serial", "")).strip()
    confirm = str(body.get("confirm_serial", "")).strip()
    if not capsule:
        return web.json_response({"ok": False, "error": "compile a capsule first"}, status=400)
    if not target or target != confirm:
        return web.json_response(
            {"ok": False, "error": "serial confirm mismatch — type the target USB serial twice, exactly"},
            status=400)
    return web.json_response({
        "ok": True, "dry_run": True, "executed": False, "capsule_id": capsule,
        "target_serial": target,
        "plan": [f"Verify USB serial {target} is the intended stick",
                 f"Write capsule {capsule} (config sheet + theme + Ventoy menu)",
                 "Verify hashes, eject, boot-test"],
        "note": "Dry-run plan only — NO device was touched. Actual reflash stays in Sonic, guarded.",
    })


def register_desktop_compiler_routes(app: web.Application) -> None:
    app.router.add_get("/api/sonic/desktop/schema", handle_schema)
    app.router.add_get("/api/sonic/desktop/default-sheet", handle_default_sheet)
    app.router.add_post("/api/sonic/desktop/prose", handle_prose)
    app.router.add_post("/api/sonic/desktop/validate", handle_validate)
    app.router.add_post("/api/sonic/desktop/compile", handle_compile)
    app.router.add_post("/api/sonic/desktop/reflash", handle_reflash)
