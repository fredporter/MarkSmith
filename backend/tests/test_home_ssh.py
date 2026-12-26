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
