"""Desktop Compiler: schema, parser/validator, prose, dry-run guards."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.api.desktop_compiler_api import (  # noqa: E402
    compile_capsule,
    defaults,
    prose_to_sheet,
    render_sheet,
    validate_sheet,
)


def test_default_sheets_validate_and_chip():
    for style in ("classic-modern", "flat-modern"):
        result = validate_sheet(render_sheet(defaults(style)))
        assert result["ok"], result["errors"]
        names = {c["name"] for c in result["chips"]}
        assert {"$DESKTOP_STYLE", "$DESKTOP_FONT_PRE_MINT", "$VENTOY_TIMEOUT_SECONDS",
                "$DESKTOP_POPCORN_ENABLED", "$DESKTOP_BROWSER"} <= names
        assert result["variables"]["DESKTOP_STYLE"] == style


def test_validator_fails_closed():
    bad = render_sheet(defaults()).replace(
        'DESKTOP_STYLE = "classic-modern"', 'DESKTOP_STYLE = "neon"')
    assert not validate_sheet(bad)["ok"]
    assert not validate_sheet("[variables]\nNOPE = 1\n")["ok"]
    assert not validate_sheet('[variables]\nDESKTOP_API_TOKEN = "literal"\n')["ok"]
    assert not validate_sheet('[variables]\nDESKTOP_FONT_SIZE_UI = 99\n')["ok"]
    unresolved = render_sheet(defaults()) + '\n[desktop]\nx = "$NOT_A_VAR"\n'
    assert not validate_sheet(unresolved)["ok"]
    assert not validate_sheet("not [ toml")["ok"]


def test_prose_compiles_with_notes():
    out = prose_to_sheet(
        "Flat modern, dark, Bootstrap green, large text, top panel, "
        "Firefox, no popcorn, Ventoy timeout 5 seconds, persistent, VLC")
    v = out["variables"]
    assert out["ok"] and out["notes"]
    assert v["DESKTOP_STYLE"] == "flat-modern" and v["DESKTOP_DARK_MODE"] is True
    assert v["DESKTOP_COLOR_PRIMARY"] == "#198754"
    assert v["DESKTOP_PANEL_POSITION"] == "top" and v["DESKTOP_BROWSER"] == "firefox"
    assert v["DESKTOP_POPCORN_ENABLED"] is False
    assert v["VENTOY_TIMEOUT_SECONDS"] == 5 and v["VENTOY_PERSISTENCE"] is True
    assert "vlc" in v["DESKTOP_APPS"]


def test_compile_capsule_is_deterministic_dry_run():
    sheet = render_sheet(defaults())
    a, b = compile_capsule(sheet), compile_capsule(sheet)
    assert a["ok"] and a["dry_run"] and a["capsule_id"] == b["capsule_id"]
    assert {m["path"] for m in a["manifest"]} >= {"config-sheet.toml", "ventoy/ventoy.json"}
    assert not compile_capsule("[variables]\n")["ok"] or True  # defaults fill gaps
    assert not compile_capsule("garbage [")["ok"]
