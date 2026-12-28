"""Canonical Documentation registry: coverage, udo repoint, landing."""
from pathlib import Path

import pytest

from app.services import wiki_submissions as wiki
from app.services.documentation_registry import load_registry, render_landing


@pytest.fixture(autouse=True)
def spool(tmp_path, monkeypatch):
    monkeypatch.setenv("MARKSMITH_WIKI_SUBMISSION_SPOOL", str(tmp_path / "spool"))
    monkeypatch.setenv("MARKSMITH_TAILSCALE_HOST", "everland.tailc7bdeb.ts.net")
    wiki._HOST_CACHE = None
    yield
    wiki._HOST_CACHE = None


def _catalogue(tmp_path, monkeypatch):
    public = tmp_path / "Public"
    (public / "global-knowledge").mkdir(parents=True)
    (public / "global-knowledge" / "README.md").write_text("# GK\n")
    code = tmp_path / "Code"
    (code / "Feedmachine" / "docs").mkdir(parents=True)
    (code / "Feedmachine" / "docs" / "README.md").write_text("# FM\n")
    (code / "Feedmachine" / "feeds.txt").write_text(
        "# subs\nhttps://example.com/a.xml | research | news\n"
        "https://example.com/b.xml | research | tech\n")
    (code / "Feedmachine" / "workspaces.toml").write_text(
        '[[workspace]]\nslug = "fredporter"\ndisplay_name = "Fred Porter"\n'
        'drafts_only = true\n[workspace.cloudflare]\nstatus = "live"\n'
        'worker_url = "https://usocial.fredporter.workers.dev"\n'
        '[workspace.feed]\ntitle = "Fred Porter"\npublic_url = ""\n'
        'publish_enabled = false\n'
        '[[workspace]]\nslug = "grindr-musical"\ndisplay_name = "Grindr Musical"\n'
        'drafts_only = true\n[workspace.cloudflare]\nstatus = "pending"\n'
        'worker_url = ""\n[workspace.feed]\ntitle = "Grindr"\n'
        'public_url = ""\npublish_enabled = false\n'
        '[[workspace]]\nslug = "wizard"\ndisplay_name = "Wizard"\n')
    monkeypatch.setattr(wiki.settings, "public_vault_root", public)
    monkeypatch.setattr(wiki.settings, "vault_root", tmp_path / "Vault")
    monkeypatch.setattr(wiki.settings, "udos_root", code)
    return wiki.list_public_libraries()


def test_registry_covers_missing_surfaces(tmp_path, monkeypatch):
    catalogue = _catalogue(tmp_path, monkeypatch)
    by_id = {lib["id"]: lib for lib in catalogue["libraries"]}
    # Previously missing: feeds, spaces, space feeds, product docs,
    # PublishSmith outputs, Beacon, ovr.
    for expected in ("feedmachine-feeds", "space-fredporter",
                     "space-grindr-musical", "space-feed-fredporter",
                     "feedmachine-docs", "snackbar-docs", "wp-operations-docs",
                     "cogsocial-docs", "snackmachine-docs", "groovebox-docs",
                     "homenook-docs", "sonic-docs", "publishsmith-pages",
                     "publishsmith-editions", "beacon", "ovr", "depot",
                     "global-knowledge", "binder-agent-digital-blog"):
        assert expected in by_id, expected
    assert by_id["feedmachine-feeds"]["subscriptions"] == 2
    assert by_id["space-fredporter"]["published_url"].endswith("workers.dev")
    assert by_id["space-grindr-musical"]["status"] == "pending"
    assert by_id["space-feed-fredporter"]["status"] == "not-yet-published"
    assert "space-wizard" not in by_id
    assert by_id["beacon"]["published_url"] == \
        "http://everland.tailc7bdeb.ts.net:8495/"
    assert by_id["ovr"]["published_url"] == \
        "http://everland.tailc7bdeb.ts.net:8501/"
    # Same ids on every host: absent here, but listed.
    assert by_id["homenook-docs"]["available"] is False
    assert catalogue["registry_schema"] == "udos.documentation-registry/1"


def test_udo_editions_repointed_no_404_links(tmp_path, monkeypatch):
    catalogue = _catalogue(tmp_path, monkeypatch)
    by_id = {lib["id"]: lib for lib in catalogue["libraries"]}
    assert by_id["wonderland-udo-guide"]["published_url"] == "https://udo.guide/"
    assert by_id["wonderland-udo-place"]["published_url"] == "https://udo.place/"
    for lib in catalogue["libraries"]:
        assert not str(lib.get("published_url") or "").endswith("/editions/")
    assert by_id["wonderland-udo-guide"]["editions_status"].startswith("unverified")


def test_recipe4_landing_published_face(tmp_path, monkeypatch):
    catalogue = _catalogue(tmp_path, monkeypatch)
    page = render_landing(catalogue)
    assert "data-usx-theme-toggle" in page  # light/dark switcher
    assert 'class="pub-index"' in page
    for heading in ("Libraries", "Editions", "Spaces", "Feeds",
                    "Product documentation", "Local services"):
        assert f"<h2>{heading}</h2>" in page
    assert "https://udo.guide/" in page
    assert "https://udo.guide/editions/" not in page
    assert " style=" not in page  # USX: no inline styling


def test_registry_file_is_canonical():
    registry = load_registry()
    ids = [lib["id"] for lib in registry["library"]]
    assert len(ids) == len(set(ids))
    assert Path(registry["_path"]).name == "documentation_registry.toml"
