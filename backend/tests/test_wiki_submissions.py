"""Wiki submissions, Wizard review queue, tiers, mirror receipts, offline."""

from __future__ import annotations

import pytest

from app.services import wiki_submissions as wiki

GOOD = {
    "title": "Map Reading",
    "body": "---\ntitle: Map Reading\ntags: [navigation]\ntier: published-cloud\n---\n\n"
    "# Map Reading\n\nRead the [[Compass Use]] article first, then practise with a local map.\n",
    "target": "global-knowledge/navigation/map_reading.md",
    "author": "Fred",
}


@pytest.fixture(autouse=True)
def spool(tmp_path, monkeypatch):
    monkeypatch.setenv("MARKSMITH_WIKI_SUBMISSION_SPOOL", str(tmp_path / "spool"))
    monkeypatch.setenv("MARKSMITH_TAILSCALE_HOST", "everland.tailc7bdeb.ts.net")
    wiki._HOST_CACHE = None
    yield tmp_path
    wiki._HOST_CACHE = None


def test_submit_quality_gate_and_spool(spool):
    record = wiki.submit(GOOD)
    assert record["status"] == "pending"
    assert record["tier"] == "published-cloud"
    assert record["checks"]["wiki_links"] == ["Compass Use"]
    queue = spool / "spool" / "queue"
    assert (queue / f"{record['id']}.md").is_file()
    assert (queue / f"{record['id']}.json").is_file()
    assert wiki.list_queue("pending")[0]["id"] == record["id"]
    assert wiki.get_submission(record["id"])["body"] == GOOD["body"]


def test_private_and_bad_tier_fail_closed():
    private = wiki.submit({**GOOD, "body": GOOD["body"] + "\napi_key = hunter2\n"})
    assert private["status"] == "needs_changes"
    assert any("private fail-closed" in e for e in private["checks"]["errors"])
    with pytest.raises(ValueError, match="quality gate"):
        wiki.review(private["id"], action="accept")
    bad_tier = wiki.quality_checks(title="Map Reading", body=GOOD["body"].replace("tier: published-cloud\n", ""), target=GOOD["target"], tier="everyone")
    assert not bad_tier["passed"] and bad_tier["tier"] == "local-only"
    local = wiki.submit({**GOOD, "tier": "local-only",
                         "body": GOOD["body"].replace("tier: published-cloud", "tier: local-only")})
    assert local["tier"] == "local-only" and local["status"] == "pending"


def test_review_accept_stages_patch_no_merge(spool):
    record = wiki.submit(GOOD)
    accepted = wiki.review(record["id"], action="accept", note="Good.")
    assert accepted["status"] == "accepted"
    patch = spool / "spool" / "accepted-patches" / f"{record['id']}.patch"
    assert patch.is_file() and "map_reading.md" in patch.read_text()
    assert "No auto-merge" in patch.read_text()
    with pytest.raises(ValueError, match="already accepted"):
        wiki.review(record["id"], action="reject", note="too late")


def test_reject_and_resubmit_round_trip():
    record = wiki.submit({**GOOD, "body": "short", "tags": []})
    assert record["status"] == "needs_changes"
    with pytest.raises(ValueError, match="note is required"):
        wiki.review(record["id"], action="resubmit")
    wiki.review(record["id"], action="resubmit", note="Needs frontmatter, tags and length.")
    fixed = wiki.resubmit(record["id"], {"body": GOOD["body"]})
    assert fixed["status"] == "pending" and fixed["revision"] == 2
    rejected = wiki.review(record["id"], action="reject", note="Duplicate of canon.")
    assert rejected["status"] == "rejected"


def test_libraries_catalogue_tiers_and_urls(monkeypatch, tmp_path):
    public = tmp_path / "Public"
    (public / "global-knowledge").mkdir(parents=True)
    (public / "global-knowledge" / "README.md").write_text("# GK\n", encoding="utf-8")
    (public / "learning").mkdir()
    (public / "editions").mkdir()
    vault = tmp_path / "Vault"
    (vault / "agent-digital-blog").mkdir(parents=True)
    (vault / "fst").mkdir()
    code = tmp_path / "Code"
    (code / "uCode/docs/manual").mkdir(parents=True)
    (code / "Depot/sonic").mkdir(parents=True)
    monkeypatch.setattr(wiki.settings, "public_vault_root", public)
    monkeypatch.setattr(wiki.settings, "vault_root", vault)
    monkeypatch.setattr(wiki.settings, "udos_root", code)

    catalogue = wiki.list_public_libraries()
    by_id = {item["id"]: item for item in catalogue["libraries"]}
    assert by_id["global-knowledge"]["tier"] == "published-cloud"
    assert by_id["global-knowledge"]["published_url"].startswith(
        "https://everland.tailc7bdeb.ts.net:8443/documentation?tab=wiki&source=public&article=global-knowledge/")
    assert by_id["global-knowledge"]["funnel_url"].startswith("https://everland.tailc7bdeb.ts.net/documentation")
    assert by_id["ucode-manual"]["kind"] == "guide"
    assert by_id["binder-agent-digital-blog"]["tier"] == "published-cloud"
    assert by_id["binder-fst"]["tier"] == "local-only"
    assert by_id["binder-fst"]["published_url"] is None
    # Repointed 2026-12-28: /editions/ 404s, root is live (registry records editions_status).
    assert by_id["wonderland-udo-guide"]["published_url"] == "https://udo.guide/"
    assert by_id["wonderland-udo-place"]["published_url"] == "https://udo.place/"
    assert by_id["depot"]["tier"] == "local-only" and by_id["depot"]["shelves"]


def test_mirror_receipt_and_offline_proof(monkeypatch, tmp_path):
    public = tmp_path / "Public"
    article = public / "global-knowledge" / "README.md"
    article.parent.mkdir(parents=True)
    article.write_text("---\ntitle: GK\ntier: published-cloud\n---\n# GK\n", encoding="utf-8")
    monkeypatch.setattr(wiki.settings, "public_vault_root", public)

    receipt = wiki.mirror_receipt("global-knowledge", write=True)
    assert receipt["offline_ready"] and receipt["documents"] == 1 and receipt["manifest"]
    assert wiki.mirror_receipt("global-knowledge")["manifest"] == receipt["manifest"]

    proof = wiki.offline_proof("global-knowledge/")
    assert proof["cloud_simulated_unreachable"] and not proof["cloud_reachable"]
    assert proof["served_from"] == "local-mirror" and proof["offline_ready"]
    assert proof["tier"] == "published-cloud" and proof["sha256"]
    assert wiki.offline_proof("../etc/passwd")["offline_ready"] is False
