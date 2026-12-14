"""Profile-owned binder links and local Google Sheets shortcuts. No uploads."""

import hashlib
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit


def linked_records(store, owner, binder):
    folder = hashlib.sha256(owner.encode()).hexdigest()[:10]
    contacts, notes = [], []
    for row in store.binder_records(owner, binder):
        record = row["data"]
        if record.get("deleted") or record.get("merged_into"):
            continue
        item = {"id": row["id"], "title": record["title"]}
        if row["kind"] == "contacts":
            contacts.append(
                {**item, "emails": record.get("emails", []), "phones": record.get("phones", [])}
            )
        elif row["kind"] == "notes":
            notes.append({**item, "path": f"/Connections/{folder}/{row['id']}.md"})
    return {"contacts": contacts, "notes": notes}


def sheet_links(docs, documents, opener, account=""):
    """Accept only small, visible shortcut files explicitly indexed in this binder."""
    if not docs.is_dir():
        return []
    candidates = set(docs.glob("*.gsheet")) | set(docs.glob("*.sheets"))
    index = docs / "Documents.md"
    if index.is_file() and not index.is_symlink() and index.stat().st_size <= 512_000:
        text = index.read_text(encoding="utf-8", errors="replace")
        for location in re.findall(r"\]\((file:///[^)\n]+\.(?:gsheet|sheets))\)", text):
            path = Path(unquote(urlsplit(location).path))
            if path.is_relative_to(documents):
                candidates.add(path)
    result = []
    for path in sorted(candidates)[:100]:
        try:
            if (
                path.suffix.lower() not in {".gsheet", ".sheets"}
                or any(part.startswith(".") or part == "Originals" for part in path.parts)
                or path.resolve() != path
                or not path.is_file()
                or path.stat().st_size > 16384
            ):
                continue
            url = opener(path, path.read_bytes(), "spreadsheets", account) if opener else None
            if url and not re.fullmatch(
                r"https://docs\.google\.com/spreadsheets/d/[A-Za-z0-9_-]+/edit(?:\?authuser=[^&#]+)?",
                url,
            ):
                continue
            result.append({"title": path.stem, "url": url})
        except (ValueError, OSError, RuntimeError):
            continue
    return result
