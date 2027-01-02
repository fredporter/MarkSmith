"""Host-owned preferences shared by SnackMachine and the native Popcorn agent."""
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from app.core.settings import settings

FIELDS = {
    "open-ucore": "Open UI Hub",
    "services": "Services Health",
    "snackmachine": "SnackMachine",
    "clipboard": "Clipboard",
    "wp-ops": "WordPress Operations",
}


def _path() -> Path:
    return settings.udos_home / "runtime" / "popcorn-menu.json"


def _text_path() -> Path:
    return settings.udos_home / "runtime" / "popcorn-menu.txt"


def _load_text():
    """Editable text menu: one item per line, order is menu order.

    Format:  id | Label          (show, optional label)
             -id                 (hide)
             # comment
    Ids: open-ucore, services, snackmachine, clipboard, wp-ops
    (wp-ops only appears when ~/Code/wp-operations is present).
    Returns None when the text file does not exist.
    """
    try:
        lines = _text_path().read_text().splitlines()
    except OSError:
        return None
    rows = []
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("-"):
            rows.append({"id": line[1:].strip(), "label": "", "visible": False})
        else:
            key, _, label = line.partition("|")
            rows.append({"id": key.strip(), "label": label.strip(), "visible": True})
    return normalize(rows)


def _sheet_path() -> Path:
    return Path.home() / "Documents/Vault/Snackbar/VARIABLES.md"


def _load_sheet():
    """GH-markdown $VARIABLE sheet in the user Vault.

    Variables table defines $NAME values; menu table rows are
    | id | Title | URL | Visible | in menu order. URLs expand variables.
    Returns None when the sheet does not exist.
    """
    try:
        lines = _sheet_path().read_text().splitlines()
    except OSError:
        return None
    variables, rows, section = {}, [], ""
    for line in lines:
        s = line.strip()
        if s.startswith("## "):
            section = s[3:].strip().lower(); continue
        if not s.startswith("|") or "---" in s:
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if section.startswith("variables") and len(cells) >= 2 and cells[0].startswith("$"):
            variables[cells[0]] = cells[1]
        elif section.startswith("popcorn") and len(cells) >= 4 and cells[0] in FIELDS:
            url = cells[2]
            for name, value in variables.items():
                url = url.replace(name, value)
            rows.append({"id": cells[0], "label": cells[1], "url": url,
                         "visible": cells[3].lower() in ("yes", "true", "1")})
    return normalize(rows) if rows else None


def normalize(rows) -> list[dict]:
    if not isinstance(rows, list):
        raise ValueError("Expected a list of menu items")
    items = {}
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("id"), str):
            raise ValueError("Invalid menu item")
        key = row["id"]
        label = row.get("label", "")
        visible = row.get("visible", True)
        if key not in FIELDS or key in items or not isinstance(label, str) or len(label) > 48 or type(visible) is not bool:
            raise ValueError("Invalid menu item settings")
        url = row.get("url", "")
        items[key] = {"id": key, "label": " ".join(label.split()), "visible": visible,
                      "url": url if isinstance(url, str) and len(url) <= 300 else ""}
    for key in FIELDS:
        items.setdefault(key, {"id": key, "label": "", "visible": True, "url": ""})
    # wp-ops link appears only when the wp-operations repo is present.
    if not (Path.home() / "Code/wp-operations/dashboard/server.py").is_file():
        items["wp-ops"]["visible"] = False
    return list(items.values())


def load() -> list[dict]:
    try:
        sheet_rows = _load_sheet()
        if sheet_rows is not None:
            return sheet_rows
    except ValueError:
        pass
    try:
        text_rows = _load_text()
        if text_rows is not None:
            return text_rows
    except ValueError:
        pass
    try:
        return normalize(json.loads(_path().read_text()))
    except (OSError, ValueError):
        return normalize([])


def save(rows) -> list[dict]:
    items = normalize(rows)
    path = _path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as temp:
        temp_path = Path(temp.name)
        try:
            json.dump(items, temp)
            temp.close()
            temp_path.replace(path)
        finally:
            temp_path.unlink(missing_ok=True)
    return items
