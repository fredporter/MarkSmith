"""Setup Steps native CogSend actions: SnackMachine only, no values out."""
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


@pytest.fixture(autouse=True)
def isolated_marker_register(monkeypatch, tmp_path):
    monkeypatch.setenv("MARKSMITH_SETUP_MARKERS",
                       str(tmp_path / "setup-markers.json"))
    monkeypatch.setenv("MARKSMITH_SETUP_PEERS",
                       str(tmp_path / "setup-peers.json"))
    monkeypatch.setattr(api, "push_marker", lambda record: None)
    # Live ~/.ssh encryption state must not leak into unrelated stories.
    monkeypatch.setattr(api.Path, "home", lambda: tmp_path)
    # Badge reads must not depend on a live GitHub or Tailscale probe.
    monkeypatch.setattr(api, "_github_ssh_ok", lambda: True)
    monkeypatch.setattr(api, "_tailscale_ssh_on", lambda: False)


@pytest.fixture
def fake(monkeypatch, tmp_path):
    fake = FakeSecrets()
    monkeypatch.setattr(api, "_secrets", lambda: fake)
    # Marker register + peer push stay inside the test sandbox.
    monkeypatch.setenv("MARKSMITH_SETUP_MARKERS",
                       str(tmp_path / "setup-markers.json"))
    monkeypatch.setattr(api, "push_marker", lambda record: None)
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


@pytest.mark.asyncio
async def test_cogsend_routes_cover_every_feedmachine_space(fake):
    # 2027 strip: FeedMaster/CogSend stories are gone, so those step
    # routes 404. Unknown ids still 404.
    from aiohttp import web
    from aiohttp.test_utils import TestClient, TestServer

    app = web.Application()
    api.register_setup_stories_routes(app)
    async with TestClient(TestServer(app)) as client:
        for story_id in (
                "feedmachine-fitzroysttheatre",
                "feedmachine-fredporter"):
            gone = await client.post(
                f"/api/setup-stories/{story_id}/cogsend-api-key",
                json={"value": "cog_test"})
            assert gone.status == 404
        unknown = await client.post(
            "/api/setup-stories/nope/cogsend-api-key",
            json={"value": "cog_test"})
        assert unknown.status == 404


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


def test_direct_gemini_setup_story_stores_key_in_snackbar_and_clears(
        fake, monkeypatch):
    monkeypatch.setattr(api.platform, "system", lambda: "Darwin")
    namespace = "snackbar/marksmith/env/gemini-api-key"
    story = next(item for item in api.outstanding()
                 if item["id"] == "marksmith-direct-gemini")
    step = story["steps"][0]
    assert step["label"] == "Add a direct Gemini API key for Copilot"
    assert step["kind"] == "secret"
    assert step["namespace"] == namespace
    assert "Google AI Studio" in step["detail"]
    assert step["link"] == "https://aistudio.google.com/app/apikey"

    result = api.save_story_secret(
        "marksmith-direct-gemini", namespace, "fixture-gemini-key")
    assert result["ok"]
    assert "fixture-gemini-key" not in str(result)
    assert fake.data[(namespace, "marksmith")] == "fixture-gemini-key"
    assert not any(item["id"] == "marksmith-direct-gemini"
                   for item in api.outstanding())


def test_collections_story_outstanding_until_fst_enabled(monkeypatch):
    # PublishSmith secrets present, CogSend key absent: no Dell pointer.
    # Collections story is macOS-only; pin platform so this also passes
    # on the Linux host (FeedMaster stories are Linux-hosted there).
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
    monkeypatch.setattr(api, "_story_parked", lambda story: False)
    monkeypatch.setattr(api.platform, "system", lambda: "Linux")
    # Old copy already in canonical namespace does not clear rotation.
    fake.data[("snackbar/marksmith/env/openrouter-api-key", "marksmith")] = "old"
    story = next(s for s in api.outstanding()
                 if s["id"] == "exposed-keys-rotation")
    assert len(story["steps"]) == 6  # MacBook re-audit stays on wonderland
    assert all("detail" in step for step in story["steps"])
    assert not any(s["namespace"].endswith("macbook-reaudit")
                   for s in story["steps"])
    pat = next(s for s in story["steps"]
               if s["namespace"] == "snackbar/marksmith/github/token")
    for phrase in ("fine-grained", "family repos",
                   "Contents", "Pull requests", "Issues", "Metadata",
                   "90-day expiry", "21 scopes"):
        assert phrase in pat["detail"]
    result = api.save_story_secret(
        "exposed-keys-rotation",
        "snackbar/marksmith/env/openrouter-api-key", "new-key")
    assert result["ok"] and "new-key" not in str(result)
    assert fake.data[("snackbar/marksmith/env/openrouter-api-key",
                      "marksmith")] == "new-key"
    story = next(s for s in api.outstanding()
                 if s["id"] == "exposed-keys-rotation")
    assert len(story["steps"]) == 5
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
        "snackbar/homenook/samba/share-verified"]
    # Manual steps carry the exact command to copy, not prose.
    assert [s["copyText"] for s in story["steps"]] == [
        "sudo smbpasswd -a wizard",
        "smbclient //localhost/Share -U wizard -c 'ls'"]
    assert all(s["mode"] == "manual" and s["doneOnly"]
               for s in story["steps"])
    # The Share is hosted on everland. Macs do not get a Finder card.
    monkeypatch.setattr(api.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(api.platform, "node", lambda: "MacBook.local")
    assert not any(s["id"] == "homenook-samba-kodak"
                   for s in api.outstanding())
    monkeypatch.setattr(api.platform, "node", lambda: "agentdigital.local")
    assert not any(s["id"] == "homenook-samba-kodak"
                   for s in api.outstanding())
    # The Samba password itself is never an accepted entry: DONE only.
    monkeypatch.setattr(api.platform, "system", lambda: "Linux")
    with pytest.raises(ValueError):
        api.save_story_secret("homenook-samba-kodak",
                              "snackbar/homenook/samba/wizard-password-set",
                              "hunter2")
    for ns in ("snackbar/homenook/samba/wizard-password-set",
               "snackbar/homenook/samba/share-verified"):
        assert api.save_story_secret("homenook-samba-kodak", ns, "DONE")["ok"]
        assert fake.data[(ns, "homenook")] == "DONE"
    assert not any(s["id"] == "homenook-samba-kodak"
                   for s in api.outstanding())


def test_story_categories_classified_and_grouped(monkeypatch):
    # System (host/secrets) separate from Vault/Maintenance/User;
    # Photos Takeout is Maintenance, never System (Fred, 2026-12-24).
    expected = {"publishsmith-wordpress": "user",
                "exposed-keys-rotation": "system",
                "marksmith-direct-gemini": "system",
                "homenook-samba-kodak": "system",
                "photos-takeout": "maintenance",
                "linux-desktop-apps": "system",
                "cmmint-installer": "system",
                    "imac-github-ssh": "system",
                    "tailscale-ssh": "system",
                    "network-routing": "system",
                    "home-network-secrets": "system",
                "home-ssh-mesh": "system",
                "grok-shell": "system"}
    assert {s["id"]: s["category"] for s in api.all_stories()} == expected
    assert all(s["category"] in api.CATEGORIES for s in api.all_stories())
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


def test_wordpress_setup_stays_on_everland(monkeypatch):
    monkeypatch.setattr(api, "_present", lambda ns, client: False)
    monkeypatch.setattr(api.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(api.platform, "node", lambda: "FreddyiMac.local")
    assert not any(s["id"] == "publishsmith-wordpress" for s in api.outstanding())
    monkeypatch.setattr(api.platform, "system", lambda: "Linux")
    monkeypatch.setattr(api.platform, "node", lambda: "linux")
    assert any(s["id"] == "publishsmith-wordpress" for s in api.outstanding())


def test_agentdigital_setup_offers_ssh_approval(monkeypatch):
    monkeypatch.setattr(api, "_present", lambda ns, client: False)
    monkeypatch.setattr(api.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(api.platform, "node", lambda: "FreddyiMac.local")
    stories = {s["id"]: s for s in api.outstanding()}
    step = stories["home-ssh-mesh"]["steps"][0]
    assert step["label"] == "Let the other devices log in here"
    assert step["action"] == "authorize-home-ssh"
    assert step["mode"] == "one-click"
    assert "copyText" not in step
    verify = [s for s in stories["home-ssh-mesh"]["steps"]
              if s.get("action") == "verify-home-ssh"]
    assert verify and verify[0]["label"] == (
        "Check this Mac can log in to the other Mac")


def test_approve_wonderland_login_ssh_writes_public_key(monkeypatch, tmp_path):
    monkeypatch.setattr(api.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(api.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(api.platform, "node", lambda: "FreddyiMac.local")
    stored = {}

    def fake_store(ns, client, value):
        stored[(ns, client)] = value

    monkeypatch.setattr(api, "_store_verified", fake_store)
    peer_key = ("ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA "
                "wonderland")

    def fake_authorize(home=None):
        from app.services.home_ssh import authorize_keys
        written = authorize_keys([peer_key], home=tmp_path)
        written["missing"] = []
        return written

    monkeypatch.setattr("app.services.home_ssh.local_authorize_from_peers",
                        fake_authorize)
    result = api.approve_wonderland_login_ssh()
    assert result["authorized"] is True
    text = (tmp_path / ".ssh" / "authorized_keys").read_text()
    assert peer_key.split()[1] in text
    assert stored[("snackbar/marksmith/ssh/home-authorized",
                   "marksmith")] == "DONE"
    api.approve_wonderland_login_ssh()
    again = (tmp_path / ".ssh" / "authorized_keys").read_text()
    assert again.count(peer_key.split()[1]) == 1


def test_mac_authorize_succeeds_when_only_everland_identity_is_missing(
        monkeypatch, tmp_path):
    monkeypatch.setattr(api.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(api.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(api.platform, "node", lambda: "MacBook")
    stored = {}

    def fake_store(ns, client, value):
        stored[(ns, client)] = value

    monkeypatch.setattr(api, "_store_verified", fake_store)
    peer_key = ("ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB "
                "agentdigital")

    def fake_authorize(home=None):
        from app.services.home_ssh import authorize_keys
        written = authorize_keys([peer_key], home=tmp_path)
        written["missing"] = [{
            "device": "everland",
            "error": "everland MarkSmith has no home-ssh identity yet "
                     "(HTTP 404).",
        }]
        written["peers"] = [
            {"device": "agentdigital", "ok": True, "user": "fredporter"},
            {"device": "everland", "ok": False},
        ]
        return written

    monkeypatch.setattr("app.services.home_ssh.local_authorize_from_peers",
                        fake_authorize)
    monkeypatch.setattr("app.services.home_ssh.live_device",
                        lambda: "wonderland")
    result = api.authorize_home_ssh()
    assert result["authorized"] is True
    assert "everland" in result["detail"]
    assert stored[("snackbar/marksmith/ssh/home-authorized",
                   "marksmith")] == "DONE"


def test_mac_authorize_still_waits_for_the_other_mac(monkeypatch, tmp_path):
    monkeypatch.setattr(api.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(api.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(api.platform, "node", lambda: "MacBook")
    stored = {}

    def fake_store(ns, client, value):
        stored[(ns, client)] = value

    monkeypatch.setattr(api, "_store_verified", fake_store)

    def fake_authorize(home=None):
        return {"ok": False, "added": 0, "kept": 0, "missing": [{
            "device": "agentdigital",
            "error": "Could not read agentdigital home-ssh identity",
        }], "peers": []}

    monkeypatch.setattr("app.services.home_ssh.local_authorize_from_peers",
                        fake_authorize)
    monkeypatch.setattr("app.services.home_ssh.live_device",
                        lambda: "wonderland")
    try:
        api.authorize_home_ssh()
        raise AssertionError("Mac authorize must wait for the other Mac")
    except RuntimeError as exc:
        assert "agentdigital" in str(exc)
    assert stored == {}


def test_mac_verify_proves_the_other_mac_not_everland(monkeypatch):
    monkeypatch.setattr(api.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(api.platform, "node", lambda: "MacBook")
    stored = {}
    probed = []

    def fake_store(ns, client, value):
        stored[(ns, client)] = value

    def fake_identity(device):
        if device == "everland":
            raise RuntimeError(
                "everland MarkSmith has no home-ssh identity yet (HTTP 404).")
        return {"device": device, "user": "fredporter", "ok": True}

    def fake_whoami(user, device):
        probed.append(device)
        return user

    monkeypatch.setattr(api, "_store_verified", fake_store)
    monkeypatch.setattr("app.services.home_ssh.live_device",
                        lambda: "wonderland")
    monkeypatch.setattr("app.services.home_ssh.fetch_peer_identity",
                        fake_identity)
    monkeypatch.setattr("app.services.home_ssh.ssh_whoami", fake_whoami)
    result = api.verify_home_ssh()
    assert result["verified"] is True
    assert probed == ["agentdigital"]
    assert stored[("snackbar/marksmith/ssh/agentdigital-login-verified",
                   "marksmith")] == "DONE"


def test_home_network_secret_steps_stay_on_this_device(monkeypatch, tmp_path):
    # CI runners have no ~/.ssh keys. The story only asks to encrypt a key
    # that is actually present, so the fixture supplies empty key files.
    ssh_dir = tmp_path / ".ssh"
    ssh_dir.mkdir()
    (ssh_dir / "id_ed25519").write_text("")
    (ssh_dir / "github_ed25519").write_text("")
    monkeypatch.setattr(api.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(api.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(api.platform, "node", lambda: "MacBook.local")
    monkeypatch.setattr(api, "_present", lambda ns, client: False)
    stories = {s["id"]: s for s in api.outstanding()}
    labels = stories["home-network-secrets"]["missingSteps"]
    assert "Encrypt wonderland's SSH keys" in labels
    assert any("bridge token" in label for label in labels)
    assert not any("everland" in label or "agentdigital" in label for label in labels)
    login = stories["home-ssh-mesh"]["missingSteps"]
    assert "Let the other devices log in here" in login
    assert "Check this Mac can log in to the other Mac" in login
    assert "Check every device can log in" not in login
    grok = stories["grok-shell"]
    assert grok["missingSteps"] == ["Sign in to Grok"]
    assert grok["steps"][0]["action"] == "verify-grok-ready"
    assert grok["steps"][0]["copyText"] == "grok login"
    assert "command" not in grok["steps"][0]
    token = next(s for s in stories["home-network-secrets"]["steps"]
                 if s["namespace"] == "snackbar/marksmith/github/token")
    assert token["action"] == "store-github-token"
    bridge = next(s for s in stories["home-network-secrets"]["steps"]
                  if s["namespace"] == "snackbar/snackbar/bridge/token")
    # Peer fetch auto-clears (Fred, 2026-12-27); paste is fallback.
    assert "agentdigital" in bridge["detail"]
    assert "age-encrypted" in bridge["detail"]
    assert bridge["action"] == "peer-fetch-secret"
    assert bridge["secretFallback"] is True
    assert bridge["mode"] == "one-click"
    # One way per step: no every-step Terminal command block.
    for story in stories.values():
        for step in story["steps"]:
            assert "command" not in step
            assert step["mode"] in ("one-click", "paste", "manual")
            assert step["device"] == "wonderland"


def test_encrypt_step_stays_until_live_key_is_encrypted(monkeypatch, tmp_path):
    import subprocess

    ssh_dir = tmp_path / ".ssh"
    ssh_dir.mkdir()
    key = ssh_dir / "id_ed25519"
    subprocess.run(
        ["ssh-keygen", "-t", "ed25519", "-N", "", "-f", str(key), "-C", "throwaway"],
        check=True, capture_output=True, text=True)
    github = ssh_dir / "github_ed25519"
    github.write_bytes(key.read_bytes())
    github.chmod(0o600)
    monkeypatch.setattr(api.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(api.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(api.platform, "node", lambda: "MacBook.local")
    # Namespace presence alone must not hide a still-unencrypted key.
    monkeypatch.setattr(api, "_present", lambda ns, client: True)
    stories = {s["id"]: s for s in api.outstanding()}
    labels = stories["home-network-secrets"]["missingSteps"]
    # One merged step covers both keys.
    assert labels.count("Encrypt wonderland's SSH keys") == 1


def test_encrypt_step_clears_without_separate_github_key(
        monkeypatch, tmp_path):
    # Regression: agentdigital has no github_ed25519 (GitHub uses
    # id_ed25519), but the step also demanded github-passphrase, so
    # the one-click encrypt action could never clear the badge.
    ssh_dir = tmp_path / ".ssh"
    ssh_dir.mkdir()
    (ssh_dir / "id_ed25519").write_text("")
    monkeypatch.setattr(api.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(api.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(api.platform, "node", lambda: "agentdigital.local")
    monkeypatch.setattr(api, "_ssh_private_unencrypted",
                        lambda path: False)
    monkeypatch.setattr(
        api, "_present",
        lambda ns, client: "github-passphrase" not in ns)
    stories = {s["id"]: s for s in api.outstanding()}
    labels = stories.get("home-network-secrets", {}).get(
        "missingSteps", [])
    assert "Encrypt agentdigital's SSH keys" not in labels



def test_encrypt_step_covers_everland_device_key(monkeypatch, tmp_path):
    # Device login key in scope: unencrypted everland_ed25519 keeps the
    # step outstanding even when every passphrase namespace is present;
    # encrypted + namespaces present clears it.
    ssh_dir = tmp_path / ".ssh"
    ssh_dir.mkdir()
    for name in ("id_rsa", "github_ed25519", "everland_ed25519"):
        (ssh_dir / name).write_text("")
    monkeypatch.setattr(api.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(api.platform, "system", lambda: "Linux")
    monkeypatch.setattr(api.platform, "node", lambda: "everland")
    monkeypatch.setattr(api, "_present", lambda ns, client: True)
    monkeypatch.setattr(
        api, "_ssh_private_unencrypted",
        lambda path: path.name == "everland_ed25519")
    stories = {s["id"]: s for s in api.outstanding()}
    assert "Encrypt everland's SSH keys" in \
        stories["home-network-secrets"]["missingSteps"]
    monkeypatch.setattr(api, "_ssh_private_unencrypted",
                        lambda path: False)
    stories = {s["id"]: s for s in api.outstanding()}
    labels = stories.get("home-network-secrets", {}).get("missingSteps", [])
    assert "Encrypt everland's SSH keys" not in labels


def test_encrypt_action_wires_askpass_git_and_peer_agent(
        monkeypatch, tmp_path):
    # One click: encrypt id + github + device, then fold in askpass,
    # git sshCommand and the peer agent -- no manual wiring afterwards.
    ssh_dir = tmp_path / ".ssh"
    ssh_dir.mkdir()
    for name in ("id_rsa", "github_ed25519", "everland_ed25519"):
        (ssh_dir / name).write_text("")
    calls = []
    fake_keys = types.SimpleNamespace(
        encrypt_existing=lambda home, host, purpose, key: (
            calls.append(("encrypt", purpose)),
            {"fingerprint": "SHA256:x",
             "namespace": f"snackbar/ssh/{host}/{purpose}-passphrase"})[1],
        install_askpass=lambda home, host: (
            calls.append(("askpass", host)), home / ".ssh" / ".snackbar-askpass")[1],
        wire_git_ssh=lambda home, host: (
            calls.append(("git", host)), {"git_ssh_command": "env ..."})[1],
        wire_peer_agent=lambda home, host, restart=False: (
            calls.append(("peer", host, restart)),
            {"peer_agent": "systemd", "loaded": True})[1],
    )
    fake_pkg = types.ModuleType("snackbar")
    fake_pkg.ssh_keys = fake_keys
    monkeypatch.setitem(sys.modules, "snackbar", fake_pkg)
    monkeypatch.setattr(api.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(api, "_live_product_device", lambda: "everland")
    out = api.encrypt_local_ssh_keys()
    assert [row["purpose"] for row in out["encrypted"]] == [
        "id", "github", "device"]
    assert ("encrypt", "device") in calls
    assert ("askpass", "everland") in calls
    assert ("git", "everland") in calls
    assert ("peer", "everland", True) in calls
    assert out["wiring"]["peer_agent"] == "systemd"

def test_grok_setup_stays_off_linux_and_agentdigital(monkeypatch):
    monkeypatch.setattr(api, "_present", lambda ns, client: False)
    monkeypatch.setattr(api.platform, "system", lambda: "Linux")
    monkeypatch.setattr(api.platform, "node", lambda: "linux")
    assert not any(s["id"] == "grok-shell" for s in api.outstanding())
    monkeypatch.setattr(api.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(api.platform, "node", lambda: "FreddyiMac.local")
    assert not any(s["id"] == "grok-shell" for s in api.outstanding())


def test_verify_grok_ready_refuses_unsigned_session(monkeypatch):
    monkeypatch.setattr(api.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(api.platform, "node", lambda: "MacBook.local")
    monkeypatch.setattr(api, "_grok_bin", lambda: "/opt/homebrew/bin/grok")

    def fake_run(cmd, **kwargs):
        class Result:
            returncode = 0
            stdout = "You are not authenticated.\n"
            stderr = ""
        return Result()

    monkeypatch.setattr(api.subprocess, "run", fake_run)
    try:
        api.verify_grok_ready()
        raise AssertionError("unsigned Grok must not clear the setup step")
    except RuntimeError as exc:
        assert "grok login" in str(exc)


def test_cmmint_merged_and_linux_desktop_one_click(monkeypatch):
    monkeypatch.setattr(api.platform, "system", lambda: "Linux")
    monkeypatch.setattr(api, "_present", lambda ns, client: False)
    catalog = {s["id"]: s for s in api.STORIES}
    # Retired duplicates stay retired.
    assert "cmmint-usb-restart-test" not in catalog
    assert "agent-shells" not in catalog
    cmmint = catalog["cmmint-installer"]
    assert cmmint["category"] == "system" and cmmint.get("later") is True
    assert len(cmmint["requires"]) == 5
    assert "150101v01" in cmmint["requires"][0][4]["detail"]
    assert "F12" in cmmint["requires"][0][4]["detail"]
    stories = {s["id"]: s for s in api.outstanding()}
    assert "cmmint-installer" not in stories  # later, not nagging
    desk = stories["linux-desktop-apps"]
    assert desk["category"] == "system"
    assert len(desk["steps"]) == 4
    checks = [s for s in desk["steps"]
              if s.get("action") == "verify-linux-desktop"]
    assert len(checks) == 3
    assert all(s["mode"] == "one-click" for s in checks)


def test_verify_linux_desktop_records_only_proven(fake, monkeypatch, tmp_path):
    monkeypatch.setattr(api.platform, "system", lambda: "Linux")
    monkeypatch.setattr(api.Path, "home", lambda: tmp_path)
    (tmp_path / ".steam/steam/config").mkdir(parents=True)
    (tmp_path / ".steam/steam/config/loginusers.vdf").write_text("x")
    (tmp_path / ".thunderbird").mkdir()

    class Result:
        stdout = "google-chrome.desktop\n"
        stderr = ""
        returncode = 0
    monkeypatch.setattr(api.subprocess, "run", lambda *a, **k: Result())
    result = api.verify_linux_desktop()
    assert result["verified"] and "google-chrome" in result["detail"]
    for ns in ("steam-connected", "betterbird-accounts", "browser-default"):
        assert fake.data[(f"snackbar/linux-desktop/{ns}", "homenook")] == "DONE"
    # Missing proof is named, never faked.
    (tmp_path / ".steam/steam/config/loginusers.vdf").unlink()
    try:
        api.verify_linux_desktop()
        raise AssertionError("missing Steam proof must not clear")
    except RuntimeError as exc:
        assert "steam-connected" in str(exc)


def test_legacy_thunderbird_marker_clears_betterbird_step(fake, monkeypatch):
    monkeypatch.setattr(api.platform, "system", lambda: "Linux")
    fake.data[("snackbar/linux-desktop/thunderbird-accounts", "homenook")] = "DONE"
    stories = {s["id"]: s for s in api.outstanding()}
    desk = stories.get("linux-desktop-apps")
    namespaces = [s["namespace"] for s in (desk or {}).get("steps", [])]
    assert "snackbar/linux-desktop/betterbird-accounts" not in namespaces
    saved = api.save_story_secret(
        "linux-desktop-apps",
        "snackbar/linux-desktop/thunderbird-accounts", "DONE")
    assert saved["stored"] == "snackbar/linux-desktop/betterbird-accounts"


def test_usb_desktop_markers_done_only(fake):
    with pytest.raises(ValueError):
        api.save_story_secret(
            "cmmint-installer",
            "snackbar/cmmint/installer/boot-hero", "yes")
    result = api.save_story_secret(
        "linux-desktop-apps",
        "snackbar/linux-desktop/steam-connected", "DONE")
    assert result["ok"]


def test_cmmint_installer_story_try_install_first_run(monkeypatch, fake):
    monkeypatch.setattr(api.platform, "system", lambda: "Linux")
    monkeypatch.setattr(api, "_present", lambda ns, client: False)
    story = {s["id"]: s for s in api.STORIES}["cmmint-installer"]
    assert story["category"] == "system" and story.get("later") is True
    assert len(story["requires"]) == 5
    labels = [req[2] for req in story["requires"]]
    assert labels[0] == "Boot the USB stick"
    assert "Try the desktop" in labels[1]
    assert "Install" in labels[3]
    assert "First run" in labels[4]
    assert "INSTALL.sh" in story["requires"][4][4]["copyText"]
    assert "cmmint-installer" not in {s["id"] for s in api.outstanding()}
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
    monkeypatch.setattr(api, "_story_parked", lambda story: False)
    monkeypatch.setattr(api.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(api, "_fst_collection", lambda: {"enabled": True})
    story = next(s for s in api.outstanding()
                 if s["id"] == "exposed-keys-rotation")
    assert "parkedUntil" not in story  # rotation done 2026-12-26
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
    assert "feedmachine-on-dell-mint" not in [s["id"] for s in stories]
    # 2027 strip phase 1: FeedMaster migration step stays in tree, hidden.
    fake.data[(api.FEEDMACHINE_MIGRATED_MARKER, "feedmachine")] = "DONE"
    assert "feedmachine-on-dell-mint" not in [s["id"] for s in api.outstanding()]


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


def test_macbook_reaudit_beyond_tracked(fake, tmp_path):
    import os
    import subprocess as sp
    repo = tmp_path / "repo"
    repo.mkdir()
    sp.run(["git", "init", "-q", str(repo)], check=True)
    (repo / "app.py").write_text(
        'NS = "snackbar/feedmachine/fitzroysttheatre/api-token"\n')
    sp.run(["git", "-C", str(repo), "add", "app.py"], check=True)
    # Untracked literal, loose .env and embedded remote credential.
    (repo / "scratch.py").write_text(
        'api_key = "abcd1234efgh5678ijkl9012"\n')
    env = repo / ".env"
    env.write_text("MODE=local\n")
    os.chmod(env, 0o644)
    sp.run(["git", "-C", str(repo), "remote", "add", "origin",
            "https://user:pass1234@example.invalid/repo.git"], check=True)
    vault = tmp_path / "Vault"
    vault.mkdir()
    (vault / "note.md").write_text(
        'token = "sk-' + "a" * 40 + '"\n')
    clip = tmp_path / "SnackMachine"
    clip.mkdir()
    (clip / "clipboard.jsonl").write_text("{}\n")
    os.chmod(clip / "clipboard.jsonl", 0o644)
    result = api.macbook_reaudit(tmp_path, vault_root=vault,
                                 clipboard_dir=clip)
    assert not result["verified"]
    paths = {f["path"] for f in result["findings"]}
    assert "repo/scratch.py" in paths
    assert "repo/.env" in paths
    assert "repo remote origin" in paths
    assert "Vault/note.md" in paths
    assert "Snackbar/clipboard.jsonl" in paths
    assert "repo/app.py" not in paths  # namespace reference, not a secret
    assert "abcd1234" not in str(result)
    assert result["untrackedFiles"] >= 1
    assert result["vaultFiles"] == 1
    assert result["embeddedRemotes"] == 1


def test_imac_github_ssh_story_clearable_by_verify(fake, monkeypatch):
    monkeypatch.setattr(api.platform, "system", lambda: "Darwin")
    # Device-specific: absent on MacBook, present on freddy-imac.
    monkeypatch.setattr(api.platform, "node", lambda: "MacBook.local")
    monkeypatch.setattr(api, "_fst_collection", lambda: {"enabled": True})
    assert not any(s["id"] == "imac-github-ssh"
                   for s in api.outstanding())
    monkeypatch.setattr(api.platform, "node", lambda: "FreddyiMac.local")
    monkeypatch.setattr(api, "_fst_collection", lambda: {"enabled": True})
    monkeypatch.setattr(api, "_github_ssh_ok", lambda: False)
    story = next(s for s in api.outstanding()
                 if s["id"] == "imac-github-ssh")
    step = story["steps"][0]
    assert step["link"] == "https://github.com/settings/ssh/new"
    assert step["action"] == "verify-github-ssh"
    assert "Never paste a private key" in step["detail"]
    assert "agentdigital github" in step["detail"]
    monkeypatch.setattr(api.platform, "node", lambda: "agentdigital")
    monkeypatch.setattr(api, "_github_ssh_ok", lambda: False)
    story = next(s for s in api.outstanding() if s["id"] == "imac-github-ssh")
    assert story["missingSteps"] == ["Re-register the agentdigital GitHub SSH key"]
    monkeypatch.setattr(api, "_github_ssh_ok", lambda: True)
    assert api.verify_github_ssh()["verified"]
    assert not any(s["id"] == "imac-github-ssh"
                   for s in api.outstanding())
    # A stored DONE marker does not hide a live GitHub SSH failure.
    fake.store("snackbar/marksmith/github/imac-ssh-verified", "marksmith", "DONE")
    monkeypatch.setattr(api, "_github_ssh_ok", lambda: False)
    assert any(s["id"] == "imac-github-ssh" for s in api.outstanding())


# Collected live 2026-12-27 (public keys only). Fred deleted every
# GitHub SSH key 25 Dec; each host re-registers its existing key.
EVERLAND_GITHUB_PUB = (
    "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIBV1mW6mM8Va7wQrkelxEJqccZksFCuaKBVRULpcV+P2"
    " fredporter@linux")
WONDERLAND_GITHUB_PUB = (
    "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIGo9oPpLnRJW3l6eIAPJbHxu3xwnKuerUawWVHv20djF"
    " wonderland")


def test_github_ssh_story_exact_keys_all_hosts(fake, monkeypatch):
    story = next(s for s in api.STORIES if s["id"] == "imac-github-ssh")
    steps = {req[4]["devices"][0]: req for req in story["requires"]}
    assert set(steps) == {"agentdigital", "everland", "wonderland"}
    for device, req in steps.items():
        meta = req[4]
        assert f"{device} github" in meta["detail"]
        assert meta["link"] == "https://github.com/settings/ssh/new"
        assert "Never paste" in meta["detail"]
    # No key material in the git template: each device serves its
    # own live public key locally when the step is shown.
    for req in steps.values():
        assert "copyText" not in req[4]


def test_local_github_pubkey_follows_ssh_config_identity(tmp_path):
    # wonderland shape: github.com IdentityFile is wonderland_ed25519,
    # github_ed25519 belongs to another service and must not be served.
    ssh = tmp_path / ".ssh"
    ssh.mkdir()
    (ssh / "config").write_text(
        "Host github.com\n  IdentityFile ~/.ssh/wonderland_ed25519\n")
    (ssh / "wonderland_ed25519.pub").write_text(WONDERLAND_GITHUB_PUB + "\n")
    (ssh / "github_ed25519.pub").write_text(EVERLAND_GITHUB_PUB + "\n")
    assert api._local_github_pubkey() == WONDERLAND_GITHUB_PUB


# --- Synced setup markers: decisions/rotations clear estate-wide ---

def test_shared_markers_are_exposed_keys_minus_device_steps():
    assert set(api.SHARED_MARKER_STEPS) == {
        "snackbar/marksmith/env/openrouter-api-key",
        "snackbar/marksmith/env/deepseek-api-key",
        "snackbar/marksmith/env/mistral-api-key",
        "snackbar/marksmith/github/token",
        "snackbar/wp-operations/github-oauth/decision",
        "snackbar/marksmith/security/ecosystem-decision"}
    # Per-device steps never sync.
    for ns in ("snackbar/marksmith/security/macbook-reaudit",
               "snackbar/marksmith/github/imac-ssh-verified",
               "snackbar/publishsmith/media-studio/app-password"):
        assert ns not in api.SHARED_MARKER_STEPS


def test_merge_markers_applies_and_clears_outstanding(fake, monkeypatch):
    monkeypatch.setattr(api, "_story_parked", lambda story: False)
    monkeypatch.setattr(api.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(api.platform, "node", lambda: "FreddyiMac.local")
    monkeypatch.setattr(api, "_fst_collection", lambda: {"enabled": True})
    result = api.merge_markers([
        {"namespace": "snackbar/marksmith/env/openrouter-api-key",
         "value": "rotated", "host": "macbook",
         "ts": "2026-12-25T04:00:00+00:00", "evidence": "in-page"},
        {"namespace": "snackbar/marksmith/security/ecosystem-decision",
         "value": "RETIRE", "host": "macbook",
         "ts": "2026-12-25T04:01:00+00:00", "evidence": "in-page"},
        # Secret-shaped and per-device records are rejected outright.
        {"namespace": "snackbar/marksmith/env/openrouter-api-key",
         "value": "sk-live-secret", "host": "macbook", "ts": None},
        {"namespace": "snackbar/publishsmith/media-studio/app-password",
         "value": "hunter2", "host": "macbook", "ts": None},
    ])
    assert len(result["applied"]) == 2 and result["rejected"] == 2
    # Marker mirrored locally; the secret itself never arrived.
    assert fake.data[("snackbar/marksmith/env/openrouter-api-key"
                      "/rotated-2026-12-24", "marksmith")] == "rotated"
    assert ("snackbar/marksmith/env/openrouter-api-key",
            "marksmith") not in fake.data
    assert fake.data[("snackbar/marksmith/security/ecosystem-decision",
                      "marksmith")] == "RETIRE"
    story = next(s for s in api.outstanding()
                 if s["id"] == "exposed-keys-rotation")
    labels = [s["label"] for s in story["steps"]]
    assert not any("OpenRouter" in label for label in labels)
    assert not any("ecosystem" in label for label in labels)
    assert "parkedUntil" not in story


def test_linux_server_badge_matches_current_hub_work(monkeypatch):
    monkeypatch.setattr(api.platform, "system", lambda: "Linux")
    monkeypatch.setattr(api, "_present", lambda ns, client: False)
    items = {s["id"]: s for s in api.outstanding()}
    assert "exposed-keys-rotation" in items  # unparked: rotation done 2026-12-26
    assert "marksmith-direct-gemini" not in items
    assert "agent-shells" not in items
    assert "cmmint-usb-restart-test" not in items
    assert "cmmint-installer" not in items
    assert "macbook-reaudit" not in str(items)
    samba = items["homenook-samba-kodak"]["missingSteps"]
    assert not any("Finder" in label for label in samba)
    assert "publishsmith-wordpress" in items
    assert "photos-takeout" in items
    assert "home-network-secrets" in items
    assert "home-ssh-mesh" in items
    assert "tailscale-ssh" in items
    token = next(s for s in items["home-network-secrets"]["steps"]
                 if s["namespace"] == "snackbar/marksmith/github/token")
    assert token["action"] == "store-github-token"
    assert token["secretFallback"] is True
    monkeypatch.setattr(api, "_github_ssh_ok", lambda: False)
    github = next(s for s in api.outstanding() if s["id"] == "imac-github-ssh")
    assert github["missingSteps"] == ["Re-register the everland GitHub SSH key"]
    namespaces = [step["namespace"] for story in items.values()
                  for step in story["steps"]]
    assert "snackbar/marksmith/security/macbook-reaudit" not in namespaces
    assert "snackbar/homenook/samba/finder-connected" not in namespaces


def test_marker_conflict_latest_wins_with_history(fake):
    ns = "snackbar/marksmith/security/ecosystem-decision"
    api.merge_markers([{"namespace": ns, "value": "RETIRE",
                        "host": "macbook",
                        "ts": "2026-12-25T04:00:00+00:00"}])
    result = api.merge_markers([{"namespace": ns, "value": "PURGE",
                                 "host": "freddy-imac",
                                 "ts": "2026-12-25T05:00:00+00:00"}])
    assert result["conflicts"] == [{"namespace": ns, "kept": "PURGE",
                                    "superseded": "RETIRE"}]
    register = api._read_register()
    assert register["markers"][ns]["value"] == "PURGE"
    assert [h["value"] for h in register["history"]] == ["RETIRE"]
    # An older conflicting record never beats the latest decision.
    api.merge_markers([{"namespace": ns, "value": "RETIRE",
                        "host": "macbook",
                        "ts": "2026-12-25T04:30:00+00:00"}])
    assert api._read_register()["markers"][ns]["value"] == "PURGE"


def test_local_markers_backfill_from_store_presence(fake):
    fake.data[("snackbar/marksmith/env/mistral-api-key"
               "/rotated-2026-12-24", "marksmith")] = "rotated"
    fake.data[("snackbar/wp-operations/github-oauth/decision",
               "wp-operations")] = "NONE-FOUND"
    markers = {m["namespace"]: m for m in api.local_markers()}
    assert markers["snackbar/marksmith/env/mistral-api-key"]["value"] \
        == "rotated"
    decision = markers["snackbar/wp-operations/github-oauth/decision"]
    assert decision["value"] == "NONE-FOUND"
    assert decision["evidence"] == "local-store-backfill"
    assert decision["ts"] is None


def test_sync_markers_offline_peer_queues(fake, monkeypatch):
    monkeypatch.setenv("MARKSMITH_MARKER_PEERS",
                       "https://macbook.example:8443,"
                       "https://dell-mint.example:8443")

    def fetch(base):
        if "dell" in base:
            raise OSError("offline")
        return [{"namespace": "snackbar/marksmith/github/token",
                 "value": "rotated", "host": "macbook",
                 "ts": "2026-12-25T04:00:00+00:00"}]

    result = api.sync_markers(fetch=fetch)
    assert result["peers"]["https://macbook.example:8443"]["applied"] == 1
    assert not result["peers"]["https://dell-mint.example:8443"]["ok"]
    assert any(m["namespace"] == "snackbar/marksmith/github/token"
               for m in result["markers"])


def test_github_token_card_follows_this_device_secret_store(fake, monkeypatch):
    monkeypatch.setattr(api.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(api.platform, "node", lambda: "FreddyiMac.local")
    api.merge_markers([{
        "namespace": "snackbar/marksmith/github/token",
        "value": "rotated", "host": "macbook",
        "ts": "2026-12-25T04:00:00+00:00", "evidence": "in-page",
    }])
    labels = next(s for s in api.outstanding()
                  if s["id"] == "home-network-secrets")["missingSteps"]
    assert "Copy the GitHub token onto this device" in labels
    fake.store("snackbar/marksmith/github/token", "marksmith", "ghp_local_only")
    labels = next(s for s in api.outstanding()
                  if s["id"] == "home-network-secrets")["missingSteps"]
    assert "Copy the GitHub token onto this device" not in labels


def test_store_github_token_uses_local_gh_and_hides_value(fake, monkeypatch):
    monkeypatch.setattr(api, "_local_github_token", lambda: "ghp_hidden_value")
    result = api.store_github_token()
    assert result["ok"] and result["stored"] == "snackbar/marksmith/github/token"
    assert "ghp_hidden_value" not in str(result)
    assert fake.data[("snackbar/marksmith/github/token", "marksmith")] == "ghp_hidden_value"


def test_clearing_shared_step_records_marker_without_secret(fake):
    result = api.save_story_secret(
        "exposed-keys-rotation",
        "snackbar/marksmith/env/deepseek-api-key", "new-secret-value")
    assert result["ok"]
    register = api._read_register()
    record = register["markers"]["snackbar/marksmith/env/deepseek-api-key"]
    assert record["value"] == "rotated" and record["ts"]
    assert "new-secret-value" not in str(register)


def test_catalogue_is_small_plain_and_per_device():
    # Fred, 2026-12-27: bloated/confusing. Guard the simplified shape.
    # 2027 strip: FeedMaster/CogSend space stories are gone (13 / 41).
    assert len(api.all_stories()) == 13
    steps = [(story, req) for story in api.all_stories()
             for req in story["requires"]]
    assert len(steps) == 41
    for story, req in steps:
        meta = req[4] if len(req) > 4 else {}
        assert meta.get("devices"), (story["id"], req[2])
        assert set(meta["devices"]) <= {
            "everland", "agentdigital", "wonderland"}
        detail = meta.get("detail", "")
        assert detail and len(detail) <= 220, (story["id"], req[2], detail)
        assert "SnackMachine Secret Store" not in detail
        assert "dell-mint" not in detail and "Dell" not in detail
    # Only deliberate duplicate namespace: GitHub token rotation
    # (shared) vs copy onto this device (per-device store).
    from collections import Counter
    dupes = [ns for ns, n in Counter(req[0] for _, req in steps).items()
             if n > 1]
    assert dupes == ["snackbar/marksmith/github/token"]


def test_parked_story_named_not_counted(monkeypatch):
    monkeypatch.setattr(api.platform, "system", lambda: "Linux")
    monkeypatch.setattr(api, "_story_parked",
                        lambda story: story["id"] == "exposed-keys-rotation")
    parked = api.parked_stories()
    assert [(p["id"], p["stepCount"]) for p in parked] == [
        ("exposed-keys-rotation", 6)]  # wonderland re-audit excluded
    assert parked[0].get("parkedUntil") is None  # rotation done, unparked


def test_everland_home_ssh_is_reconcile_only(monkeypatch, tmp_path):
    ssh_dir = tmp_path / ".ssh"
    ssh_dir.mkdir()
    (ssh_dir / "id_rsa").write_text("")
    (ssh_dir / "github_ed25519").write_text("")
    monkeypatch.setattr(api.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(api.platform, "system", lambda: "Linux")
    monkeypatch.setattr(api, "_present", lambda ns, client: False)
    items = {s["id"]: s for s in api.outstanding()}
    assert items["home-ssh-mesh"]["missingSteps"] == [
        "Check every device can log in"]
    assert items["home-network-secrets"]["missingSteps"].count(
        "Encrypt everland's SSH keys") == 1


def test_catalogue_fingerprint_is_template_only():
    fp = api.catalogue_fingerprint()
    assert len(fp) == 12 and fp == api.catalogue_fingerprint()
    # No device state or key material in the git template.
    import inspect
    source = inspect.getsource(api)
    assert "AAAAC3NzaC1lZDI1NTE5" not in source


def test_device_state_counts_and_labels_only(monkeypatch):
    monkeypatch.setattr(api.platform, "system", lambda: "Linux")
    monkeypatch.setattr(api, "_present", lambda ns, client: False)
    state = api.device_state()
    assert state["device"] == "everland"
    assert state["catalogue"] == api.catalogue_fingerprint()
    assert state["steps"] == sum(
        len(row["steps"]) for row in state["outstanding"])
    blob = str(state)
    assert "ssh-ed25519" not in blob and "cog_" not in blob


def test_peer_state_sync_local_and_alignment(monkeypatch, tmp_path):
    monkeypatch.setattr(api.platform, "system", lambda: "Linux")
    monkeypatch.setenv("MARKSMITH_SETUP_PEERS",
                       str(tmp_path / "setup-peers.json"))
    # Unknown before first sync; self never listed as a peer.
    summaries = {row["device"]: row for row in api.peer_summaries()}
    assert set(summaries) == {"agentdigital", "wonderland"}
    assert not any(row["known"] for row in summaries.values())
    # Aligned peer (same template) and drifted peer (older template).
    api.record_peer_state({
        "device": "wonderland", "catalogue": api.catalogue_fingerprint(),
        "stories": 0, "steps": 0, "outstanding": [],
        "secretValue": "must-not-be-stored"})
    api.record_peer_state({
        "host": "agentdigital.local", "catalogue": "oldtemplate1",
        "stories": 4, "steps": 5,
        "outstanding": [{"id": "x", "title": "X", "steps": ["Do x"]}]})
    summaries = {row["device"]: row for row in api.peer_summaries()}
    assert summaries["wonderland"]["aligned"] is True
    assert summaries["wonderland"]["steps"] == 0
    assert summaries["agentdigital"]["aligned"] is False
    assert summaries["agentdigital"]["steps"] == 5
    stored = (tmp_path / "setup-peers.json").read_text()
    assert "must-not-be-stored" not in stored
    # Self / unknown devices are refused.
    assert api.record_peer_state(
        {"device": "everland", "stories": 1, "steps": 1}) is None
    assert api.record_peer_state(
        {"device": "elsewhere", "stories": 1, "steps": 1}) is None


def test_peer_summaries_omit_feedmachine_stories(monkeypatch, tmp_path):
    import json

    monkeypatch.setattr(api.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(api.platform, "node", lambda: "agentdigital.local")
    monkeypatch.setenv("MARKSMITH_SETUP_PEERS",
                       str(tmp_path / "setup-peers.json"))
    recorded = api.record_peer_state({
        "device": "everland", "catalogue": api.catalogue_fingerprint(),
        "stories": 2, "steps": 3,
        "outstanding": [
            {"id": "feedmachine-fredporter", "title": "FeedMaster",
             "steps": ["Add the Cloudflare account API token"]},
            {"id": "network-routing", "title": "Network",
             "steps": ["LAN first", "Tailscale away"]},
        ]})
    assert [row["id"] for row in recorded["outstanding"]] == ["network-routing"]
    # Stale cache written before the strip still lists FeedMaster.
    path = tmp_path / "setup-peers.json"
    data = json.loads(path.read_text())
    data["peers"]["everland"]["outstanding"].insert(0, {
        "id": "feedmachine-fredporter",
        "title": "FeedMaster / Cloudflare",
        "steps": ["Add the Cloudflare account API token"],
    })
    data["peers"]["everland"]["stories"] = 2
    data["peers"]["everland"]["steps"] = 3
    path.write_text(json.dumps(data))
    summaries = {row["device"]: row for row in api.peer_summaries()}
    ids = [row["id"] for row in summaries["everland"]["outstanding"]]
    assert ids == ["network-routing"]
    assert summaries["everland"]["stories"] == 1
    assert summaries["everland"]["steps"] == 2


def test_sync_pulls_state_with_markers(monkeypatch, tmp_path):
    monkeypatch.setattr(api.platform, "system", lambda: "Linux")
    monkeypatch.setenv("MARKSMITH_SETUP_PEERS",
                       str(tmp_path / "setup-peers.json"))
    monkeypatch.setenv(
        "MARKSMITH_MARKER_PEERS",
        "https://wonderland.example:8443,https://agentdigital.example:8443")

    def fetch(base):
        if "wonderland" in base:
            return {"markers": [], "state": {
                "device": "wonderland",
                "catalogue": api.catalogue_fingerprint(),
                "stories": 1, "steps": 2, "outstanding": []}}
        return []  # older build: bare marker list still accepted

    result = api.sync_markers(fetch=fetch)
    assert result["device"] == "everland"
    peers = {row["device"]: row for row in result["peerState"]}
    assert peers["wonderland"]["known"] and peers["wonderland"]["aligned"]
    assert peers["wonderland"]["steps"] == 2
    assert not peers["agentdigital"]["known"]


def test_marker_peers_exclude_self_by_device(monkeypatch):
    monkeypatch.delenv("MARKSMITH_MARKER_PEERS", raising=False)
    monkeypatch.setattr(api.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(api.platform, "node", lambda: "agentdigital.local")
    peers = api.marker_peers()
    assert not any("agentdigital" in peer for peer in peers)
    assert any("everland" in peer for peer in peers)
    assert any("wonderland" in peer for peer in peers)
    assert api.device_for_host("macbook") == "wonderland"
    assert api.device_for_host("freddy-imac") == "agentdigital"
    assert api.device_for_host("dell-mint") == "everland"
