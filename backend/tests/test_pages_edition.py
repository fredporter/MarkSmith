"""Minimal GitHub Pages prose edition: fail-closed tiers and receipts."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.services.pages_edition import PagesEditionError, compile_pages_edition, sha256_bytes


PUBLISHABLE = """---
title: Garden Notes
tier: published-cloud+mirrored-locally
private_author_key: secret-should-not-ship
vault_path: /Users/fredporter/Documents/Vault/garden.md
---

# Garden Notes

Plant the beans. Draft lived at /Users/fredporter/Documents/Vault/garden.md.
"""

LOCAL_ONLY = """---
title: Private Garden
tier: local-only
---

# Private Garden

Stay home.
"""


def test_publishable_fixture_writes_pages_tree_and_receipt(tmp_path: Path):
    dest = tmp_path / "pages"
    receipt = compile_pages_edition(PUBLISHABLE, dest)
    assert (dest / ".nojekyll").is_file()
    assert (dest / "usx.css").is_file()
    assert (dest / "index.html").is_file()
    assert (dest / "receipt.json").is_file()
    html = (dest / "index.html").read_text(encoding="utf-8")
    assert "Garden Notes" in html
    assert "Plant the beans" in html
    assert "private_author_key" not in html
    assert "/Users/fredporter" not in html
    assert receipt["tier"] == "published-cloud+mirrored-locally"
    assert receipt["auto_publish"] is False
    assert receipt["reviewed"] is False
    disk = json.loads((dest / "receipt.json").read_text(encoding="utf-8"))
    assert disk["files"]["index.html"] == sha256_bytes((dest / "index.html").read_bytes())
    assert disk["index_sha256"] == disk["files"]["index.html"]


def test_local_only_tier_is_refused(tmp_path: Path):
    dest = tmp_path / "pages"
    with pytest.raises(PagesEditionError, match="local-only"):
        compile_pages_edition(LOCAL_ONLY, dest)
    assert not dest.exists()


def test_missing_tier_defaults_local_and_is_refused(tmp_path: Path):
    dest = tmp_path / "pages"
    with pytest.raises(PagesEditionError, match="local-only"):
        compile_pages_edition("# No tier\n\nSilence stays local.\n", dest)
    assert not dest.exists()
