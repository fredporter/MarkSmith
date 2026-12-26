"""Home SSH mesh publishes public keys only and authorizes peers idempotently."""
from app.services import home_ssh


PUB_A = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA wonderland"
PUB_B = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB agentdigital"


def test_normalize_rejects_private_key():
    try:
        home_ssh.normalize_pubkey("-----BEGIN OPENSSH PRIVATE KEY-----")
        raise AssertionError("private key must be rejected")
    except ValueError as exc:
        assert "public key" in str(exc)


def test_authorize_keys_is_idempotent(tmp_path):
    first = home_ssh.authorize_keys([PUB_A, PUB_B], home=tmp_path)
    second = home_ssh.authorize_keys([PUB_A], home=tmp_path)
    text = (tmp_path / ".ssh" / "authorized_keys").read_text()
    assert first["added"] == 2
    assert second["added"] == 0 and second["kept"] == 1
    assert text.count(PUB_A.split()[1]) == 1
    assert PUB_B.split()[1] in text


def test_reconcile_refuses_to_run_off_everland(monkeypatch):
    monkeypatch.setattr(home_ssh, "live_device", lambda: "wonderland")
    try:
        home_ssh.reconcile()
        raise AssertionError("Macs must not reconcile the mesh")
    except RuntimeError as exc:
        assert "everland" in str(exc)


def test_status_reports_secret_presence_without_values(monkeypatch):
    monkeypatch.setattr(home_ssh, "live_device", lambda: "wonderland")
    monkeypatch.setattr(home_ssh, "identity", lambda home=None: {
        "ok": True, "device": "wonderland", "user": "fredbook",
        "pubkey": PUB_A, "sshd": True,
    })
    monkeypatch.setattr(home_ssh, "secret_presence", lambda: {
        "mcp_token": True, "github_token": True,
        "bridge_token": False, "home_authorized": False,
    })
    monkeypatch.setattr(home_ssh, "fetch_peer_identity", lambda device: {
        "device": device, "user": "peer", "pubkey": PUB_B, "sshd": True, "ok": True,
    })
    report = home_ssh.status()
    assert "pubkey" not in report["local"]
    assert report["local"]["secrets"]["bridge_token"] is False
    assert all("pubkey" not in peer for peer in report["peers"])
    assert "token_value" not in str(report)


def test_mac_setup_requires_the_other_mac_not_everland():
    assert home_ssh.required_login_peers("wonderland") == ("agentdigital",)
    assert home_ssh.required_login_peers("agentdigital") == ("wonderland",)
    assert home_ssh.required_login_peers("everland") == ("wonderland", "agentdigital")


def test_identity_reads_local_public_key(tmp_path, monkeypatch):
    ssh = tmp_path / ".ssh"
    ssh.mkdir()
    (ssh / "id_ed25519.pub").write_text(PUB_A + "\n")
    (ssh / "id_ed25519").write_text("not-a-real-private-key\n")
    monkeypatch.setattr(home_ssh, "sshd_listening", lambda port=22: True)
    row = home_ssh.identity(home=tmp_path)
    assert row["ok"] is True
    assert row["pubkey"].startswith("ssh-ed25519 ")
    assert "PRIVATE" not in str(row)
