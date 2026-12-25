"""Setup Steps native CogSend actions: Snackbar only, no values out."""
import re
import sys
import types

import pytest

from app.api import setup_stories_api as api


class FakeSecrets:
    def __init__(self):
        self.data = {(api.LEGACY_ENCRYPTION_KEY, "marksmith"): "legacy-key"}

    def exists(self, ns, client):
        return (ns, client) in self.data

    def use(self, ns, client):
        return self.data[(ns, client)]

    def store(self, ns, client, value):
        self.data[(ns, client)] = value


@pytest.fixture
def fake(monkeypatch):
    fake = FakeSecrets()
    monkeypatch.setattr(api, "_secrets", lambda: fake)
    return fake


def test_migrate_encryption_key_hash_verified_original_kept(fake):
    result = api.migrate_encryption_key()
    assert result["migrated"] and result["verified"]
    assert "legacy-key" not in str(result)
    assert fake.data[(api.CANONICAL_ENCRYPTION_KEY, "feedmachine")] == "legacy-key"
    assert fake.data[(api.LEGACY_ENCRYPTION_KEY, "marksmith")] == "legacy-key"
    assert api.migrate_encryption_key()["already_in_snackbar"]


def test_save_cogsend_api_key_requires_cog_prefix(fake):
    with pytest.raises(ValueError):
        api.save_cogsend_api_key("nope")
    result = api.save_cogsend_api_key("cog_test")
    assert result == {"ok": True, "stored": api.COGSEND_API_KEY}
    assert fake.data[(api.COGSEND_API_KEY, "feedmachine")] == "cog_test"


def test_step_labels_have_no_baked_in_step_numbers(monkeypatch):
    # Titles renumber as steps complete, so labels must not carry a
    # fixed "Step N:" prefix (the wizard shows the live position).
    monkeypatch.setattr(api, "_present", lambda ns, client: False)
    labels = [s["label"] for story in api.outstanding()
              for s in story["steps"]]
    assert labels
    assert not any(re.match(r"Step \d+:", label) for label in labels)


def test_generic_secret_allowlisted(fake):
    with pytest.raises(ValueError):
        api.save_story_secret("publishsmith-wordpress", "snackbar/evil", "x")
    result = api.save_story_secret(
        "publishsmith-wordpress",
        "snackbar/publishsmith/media-studio/user", "fred")
    assert result["ok"]


def test_collections_story_outstanding_until_fst_enabled(monkeypatch):
    # PublishSmith secrets present, CogSend key absent: no Dell pointer.
    # Collections story is macOS-only; pin platform so this also passes
    # on the Linux host (Feedmachine stories are Linux-hosted there).
    monkeypatch.setattr(api.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(api, "_present",
                        lambda ns, client: "api-token" not in ns)
    monkeypatch.setattr(api, "_verified_kinds", lambda: set())
    monkeypatch.setattr(api, "_fst_collection", lambda: {"enabled": False})
    stories = api.outstanding()
    assert [s["id"] for s in stories] == ["collections-fst"]
    assert [s["kind"] for s in stories[0]["steps"]] == [
        "collections-reminders", "collections-contacts",
        "collections-notes", "collections-enable"]
    monkeypatch.setattr(api, "_fst_collection", lambda: {"enabled": True})
    assert api.outstanding() == []


def test_verify_collections_step_requires_container_and_pilot(
        monkeypatch, tmp_path):
    # Isolate verified-step state: never write the live runtime file.
    monkeypatch.setenv("SNACKBAR_COLLECTIONS_VERIFIED",
                       str(tmp_path / "verified.json"))
    monkeypatch.setattr(api, "_jxa", lambda script: {
        "container": True, "pilot": 0, "detail": "FST list found, 0 pilot"})
    assert not api.verify_collections_step("collections-reminders")["verified"]
    monkeypatch.setattr(api, "_jxa", lambda script: {
        "container": True, "pilot": 1, "detail": "FST list found, 1 pilot"})
    assert api.verify_collections_step("collections-reminders")["verified"]
    with pytest.raises(ValueError):
        api.verify_collections_step("collections-evil")


def test_enable_fst_refuses_until_all_verified(monkeypatch):
    monkeypatch.setattr(api, "verify_collections_step", lambda kind: {
        "ok": True, "kind": kind,
        "verified": kind != "collections-notes", "detail": "x"})
    result = api.enable_fst_collection()
    assert not result["ok"] and not result["enabled"]
    assert "Notes" in result["error"]


def test_verified_collections_steps_drop_out(monkeypatch, tmp_path):
    monkeypatch.setenv("SNACKBAR_COLLECTIONS_VERIFIED",
                       str(tmp_path / "verified.json"))
    monkeypatch.setattr(api, "_fst_collection", lambda: {"enabled": False})
    monkeypatch.setattr(api, "_jxa", lambda script: {
        "container": True, "pilot": 1, "detail": "ok"})
    assert api.verify_collections_step("collections-reminders")["verified"]
    kinds = [s["kind"] for s in api.collections_story()["steps"]]
    assert kinds == ["collections-contacts", "collections-notes",
                     "collections-enable"]
    # A later failed verify puts the step back.
    monkeypatch.setattr(api, "_jxa", lambda script: {
        "container": False, "pilot": 0, "detail": "gone"})
    assert not api.verify_collections_step(
        "collections-reminders")["verified"]
    kinds = [s["kind"] for s in api.collections_story()["steps"]]
    assert kinds[0] == "collections-reminders"


def test_exposed_keys_story_outstanding_until_rotated(fake, monkeypatch):
    monkeypatch.setattr(api.platform, "system", lambda: "Linux")
    # Old copy already in canonical namespace does not clear rotation.
    fake.data[("snackbar/marksmith/env/openrouter-api-key", "marksmith")] = "old"
    story = next(s for s in api.outstanding()
                 if s["id"] == "exposed-keys-rotation")
    assert len(story["steps"]) == 7
    assert all("detail" in step for step in story["steps"])
    pat = next(s for s in story["steps"]
               if s["namespace"] == "snackbar/marksmith/github/token")
    for phrase in ("fine-grained", "selected family repositories",
                   "Contents", "Pull requests", "Issues", "Metadata",
                   "90-day expiry", "21 scopes", "gh auth status"):
        assert phrase in pat["detail"]
    result = api.save_story_secret(
        "exposed-keys-rotation",
        "snackbar/marksmith/env/openrouter-api-key", "new-key")
    assert result["ok"] and "new-key" not in str(result)
    assert fake.data[("snackbar/marksmith/env/openrouter-api-key",
                      "marksmith")] == "new-key"
    story = next(s for s in api.outstanding()
                 if s["id"] == "exposed-keys-rotation")
    assert len(story["steps"]) == 6
    assert not any("OpenRouter" in s["label"] for s in story["steps"])


def test_exposed_keys_decision_values_validated(fake):
    with pytest.raises(ValueError):
        api.save_story_secret("exposed-keys-rotation",
                              "snackbar/marksmith/security/ecosystem-decision",
                              "maybe")
    assert api.save_story_secret(
        "exposed-keys-rotation",
        "snackbar/marksmith/security/ecosystem-decision", "RETIRE")["ok"]
    with pytest.raises(ValueError):
        api.save_story_secret("exposed-keys-rotation",
                              "snackbar/marksmith/security/macbook-reaudit",
                              "later")


def test_samba_kodak_story_markers_only(fake, monkeypatch):
    monkeypatch.setattr(api.platform, "system", lambda: "Linux")
    story = next(s for s in api.outstanding()
                 if s["id"] == "homenook-samba-kodak")
    assert [s["namespace"] for s in story["steps"]] == [
        "snackbar/homenook/samba/wizard-password-set",
        "snackbar/homenook/samba/share-verified",
        "snackbar/homenook/samba/finder-connected"]
    assert all("smbpasswd" in s["detail"] or "smbclient" in s["detail"]
               or "smb://dell-mint/Share" in s["detail"]
               for s in story["steps"])
    # The Samba password itself is never an accepted entry: DONE only.
    with pytest.raises(ValueError):
        api.save_story_secret("homenook-samba-kodak",
                              "snackbar/homenook/samba/wizard-password-set",
                              "hunter2")
    for ns in ("snackbar/homenook/samba/wizard-password-set",
               "snackbar/homenook/samba/share-verified",
               "snackbar/homenook/samba/finder-connected"):
        assert api.save_story_secret("homenook-samba-kodak", ns, "DONE")["ok"]
        assert fake.data[(ns, "homenook")] == "DONE"
    assert not any(s["id"] == "homenook-samba-kodak"
                   for s in api.outstanding())


def test_story_categories_classified_and_grouped(monkeypatch):
    # System (host/secrets) separate from Vault/Maintenance/User;
    # Photos Takeout is Maintenance, never System (Fred, 2026-12-24).
    expected = {"feedmachine-fitzroysttheatre": "user",
                "feedmachine-fredporter": "user",
                "publishsmith-wordpress": "user",
                "exposed-keys-rotation": "system",
                "homenook-samba-kodak": "system",
                "photos-takeout": "maintenance",
                "cmmint-usb-restart-test": "system",
                "linux-desktop-apps": "system",
                "cmmint-installer": "system",
                "imac-github-ssh": "system"}
    assert {s["id"]: s["category"] for s in api.STORIES} == expected
    assert all(s["category"] in api.CATEGORIES for s in api.STORIES)
    monkeypatch.setattr(api.platform, "system", lambda: "Linux")
    monkeypatch.setattr(api, "_present", lambda ns, client: False)
    items = api.outstanding()
    assert all(i["category"] in api.CATEGORIES for i in items)
    groups = api.grouped(items)
    assert list(groups) == list(api.CATEGORIES)
    assert sum(g["stepCount"] for g in groups.values()) == \
        sum(len(i["missingSteps"]) for i in items)
    assert groups["maintenance"]["stories"][0]["id"] == "photos-takeout"
    assert groups["vault"]["stepCount"] == 0  # collections is macOS


def test_cmmint_usb_and_linux_desktop_stories_system_category(monkeypatch):
    monkeypatch.setattr(api.platform, "system", lambda: "Linux")
    monkeypatch.setattr(api, "_present", lambda ns, client: False)
    stories = {s["id"]: s for s in api.outstanding()}
    usb = stories["cmmint-usb-restart-test"]
    assert usb["category"] == "system"
    assert len(usb["steps"]) == 5
    assert "150101v01" in usb["steps"][0]["detail"]
    assert "F12" in usb["steps"][2]["detail"]
    desk = stories["linux-desktop-apps"]
    assert desk["category"] == "system"
    assert len(desk["steps"]) == 4


def test_usb_desktop_markers_done_only(fake):
    with pytest.raises(ValueError):
        api.save_story_secret(
            "cmmint-usb-restart-test",
            "snackbar/cmmint/usb-test/reliable-stick", "yes")
    result = api.save_story_secret(
        "linux-desktop-apps",
        "snackbar/linux-desktop/steam-connected", "DONE")
    assert result["ok"]


def test_cmmint_installer_story_try_install_first_run(monkeypatch, fake):
    monkeypatch.setattr(api.platform, "system", lambda: "Linux")
    monkeypatch.setattr(api, "_present", lambda ns, client: False)
    story = {s["id"]: s for s in api.outstanding()}["cmmint-installer"]
    assert story["category"] == "system"
    assert len(story["steps"]) == 7
    labels = [s["label"] for s in story["steps"]]
    assert labels[0].startswith("Boot the GridCore")
    assert "Try the desktop" in labels[1]
    assert "Install on the target" in labels[3]
    assert "First run" in labels[5]
    assert "apply-installer-hero.sh" in story["steps"][5]["detail"]
    # Theme pack is a choice (any case, stored canonical);
    # everything else DONE only.
    with pytest.raises(ValueError):
        api.save_story_secret("cmmint-installer",
                              "snackbar/cmmint/installer/theme-pack",
                              "retro")
    result = api.save_story_secret(
        "cmmint-installer", "snackbar/cmmint/installer/theme-pack",
        "CLASSIC")
    assert result["ok"]
    with pytest.raises(ValueError):
        api.save_story_secret("cmmint-installer",
                              "snackbar/cmmint/installer/boot-hero",
                              "yes")


def test_wpmudev_step_is_decision_not_rotation(fake, monkeypatch):
    # Traced 2026-12-25: flagged pair does not match GitHub formats,
    # nothing consumes it — Fred clears by DELETED or NONE-FOUND.
    monkeypatch.setattr(api.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(api, "_fst_collection", lambda: {"enabled": True})
    story = next(s for s in api.outstanding()
                 if s["id"] == "exposed-keys-rotation")
    assert story["parkedUntil"] == "2026-12-28"
    step = next(s for s in story["steps"]
                if "github-oauth" in s["namespace"])
    assert step["kind"] == "secret"
    assert [c["value"] for c in step["choices"]] == ["DELETED", "NONE-FOUND"]
    assert "agentdigital.co/callback" in step["detail"]
    assert step["link"] == "https://github.com/settings/developers"
    with pytest.raises(ValueError):
        api.save_story_secret("exposed-keys-rotation",
                              step["namespace"], "rotate-it")
    # Any case accepted, canonical value stored.
    assert api.save_story_secret("exposed-keys-rotation",
                                 step["namespace"], "none-found")["ok"]
    assert fake.data[(step["namespace"], "wp-operations")] == "NONE-FOUND"
    story = next(s for s in api.outstanding()
                 if s["id"] == "exposed-keys-rotation")
    assert not any("github-oauth" in s["namespace"]
                   for s in story["steps"])


def test_ecosystem_decision_choices_and_case_insensitive(fake):
    story = next(s for s in api.STORIES
                 if s["id"] == "exposed-keys-rotation")
    step = next(req[4] for req in story["requires"]
                if req[0].endswith("ecosystem-decision"))
    assert [c["value"] for c in step["choices"]] == ["RETIRE", "PURGE"]
    assert api.save_story_secret(
        "exposed-keys-rotation",
        "snackbar/marksmith/security/ecosystem-decision", "retire")["ok"]
    assert fake.data[("snackbar/marksmith/security/ecosystem-decision",
                      "marksmith")] == "RETIRE"


def test_feedmachine_pointer_clears_on_migrated_marker(fake, monkeypatch):
    monkeypatch.setattr(api.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(api, "_fst_collection", lambda: {"enabled": True})
    fake.data[(api.COGSEND_API_KEY, "feedmachine")] = "cog_x"
    # All other stories satisfied.
    for story in api.STORIES:
        for req in story["requires"]:
            ns, client, _label, kind = req[:4]
            fake.data[(api._marker(ns) if kind == "rotate-secret" else ns,
                       client)] = "x"
    stories = api.outstanding()
    assert [s["id"] for s in stories] == ["feedmachine-on-dell-mint"]
    step = stories[0]["steps"][0]
    assert step["kind"] == "host-action"
    assert step["action"] == "feedmachine-migrate-to-dell"
    assert "python3" not in step["label"]
    # Migration keeps MacBook originals; marker is what clears it.
    fake.data[(api.FEEDMACHINE_MIGRATED_MARKER, "feedmachine")] = "DONE"
    assert api.outstanding() == []


def test_macbook_reaudit_clean_scan_clears(fake, tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / ".git").mkdir()
    (repo / "app.py").write_text("x = 1\n")
    import subprocess as sp
    sp.run(["git", "-C", str(repo), "init", "-q"], check=True)
    sp.run(["git", "-C", str(repo), "add", "app.py"], check=True)
    result = api.macbook_reaudit(tmp_path)
    assert result["verified"] and result["findings"] == []
    assert fake.data[("snackbar/marksmith/security/macbook-reaudit",
                      "marksmith")] == "DONE"


def test_macbook_reaudit_finding_does_not_clear(fake, tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "cfg.py").write_text(
        'api_key = "abcd1234efgh5678ijkl9012"\n')
    import subprocess as sp
    sp.run(["git", "-C", str(repo), "init", "-q"], check=True)
    sp.run(["git", "-C", str(repo), "add", "cfg.py"], check=True)
    result = api.macbook_reaudit(tmp_path)
    assert not result["verified"]
    assert result["findings"] == [{"path": "repo/cfg.py", "hits": 1}]
    assert "abcd1234" not in str(result)
    assert ("snackbar/marksmith/security/macbook-reaudit",
            "marksmith") not in fake.data


def test_imac_github_ssh_story_clearable_by_verify(fake, monkeypatch):
    monkeypatch.setattr(api.platform, "system", lambda: "Darwin")
    # Device-specific: absent on MacBook, present on freddy-imac.
    monkeypatch.setattr(api.platform, "node", lambda: "MacBook.local")
    monkeypatch.setattr(api, "_fst_collection", lambda: {"enabled": True})
    assert not any(s["id"] == "imac-github-ssh"
                   for s in api.outstanding())
    monkeypatch.setattr(api.platform, "node", lambda: "freddy-imac.local")
    monkeypatch.setattr(api, "_fst_collection", lambda: {"enabled": True})
    story = next(s for s in api.outstanding()
                 if s["id"] == "imac-github-ssh")
    step = story["steps"][0]
    assert step["link"] == "https://github.com/settings/ssh/new"
    assert step["action"] == "imac-github-ssh"
    assert step["copyText"] == (
        "cd ~/Code/Snackbar && python3 -m snackbar.ssh_keys "
        "refresh-github --host freddy-imac")
    assert "Never paste a private key" in step["detail"]
    assert "revoke" in step["detail"]
    monkeypatch.setattr(api.subprocess, "run", lambda *a, **k: types.SimpleNamespace(
        returncode=1, stdout="", stderr="Hi fredporter! You've successfully authenticated, but GitHub does not provide shell access."))
    assert api.imac_github_ssh()["verified"]
    assert not any(s["id"] == "imac-github-ssh"
                   for s in api.outstanding())
