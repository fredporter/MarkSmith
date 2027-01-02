"""Peer secret fetch: age ciphertext only, HMAC auth, fail closed."""
import base64
import shutil
import subprocess
import time

import pytest

from app.services import peer_secrets as peer

BRIDGE = peer.BRIDGE_NAMESPACE
PROVIDER = "snackbar/marksmith/env/openrouter-api-key"
TOKEN = "-".join(["test", "bridge", "token", "not", "real"])
VALUE = "-".join(["test", "value", "never", "logged"])


class FakeSecrets:
    def __init__(self, data=None):
        self.data = dict(data or {})

    def exists(self, ns, client):
        return (ns, client) in self.data

    def use(self, ns, client):
        return self.data[(ns, client)]

    def store(self, ns, client, value):
        self.data[(ns, client)] = value


@pytest.fixture
def fake(monkeypatch, tmp_path):
    store = FakeSecrets({
        (BRIDGE, "snackbar"): TOKEN,
        (PROVIDER, "marksmith"): VALUE,
    })
    monkeypatch.setattr(peer, "_secrets", lambda: store)
    monkeypatch.setattr(peer, "AUDIT_FILE", tmp_path / "secret-audit.log")
    monkeypatch.delenv("SNACKBAR_BRIDGE_TOKEN", raising=False)
    peer._seen_nonces.clear()
    return store


def proof_headers(namespace, recipient, token=TOKEN, ts=None, nonce="n1"):
    ts = str(int(time.time()) if ts is None else ts)
    return {"X-Peer-Timestamp": ts, "X-Peer-Nonce": nonce,
            "X-Peer-Proof": peer.make_proof(
                token, namespace, recipient, ts, nonce)}


# ------------------------------------------------------------------ age
def test_age_roundtrip_and_recipient_format():
    identity, recipient = peer.new_age_identity()
    assert recipient.startswith("age1")
    assert identity.startswith("AGE-SECRET-KEY-1")
    ciphertext = peer.age_encrypt(recipient, VALUE.encode())
    assert VALUE.encode() not in ciphertext
    assert peer.age_decrypt(identity, ciphertext).decode() == VALUE
    other_identity, _ = peer.new_age_identity()
    with pytest.raises(Exception):
        peer.age_decrypt(other_identity, ciphertext)


@pytest.mark.skipif(not shutil.which("age"), reason="age CLI not installed")
def test_age_interop_with_cli(tmp_path):
    identity, recipient = peer.new_age_identity()
    ciphertext = peer.age_encrypt(recipient, VALUE.encode())
    blob = tmp_path / "secret.age"
    blob.write_bytes(ciphertext)
    key = tmp_path / "identity.txt"
    key.write_text(identity + "\n")
    out = subprocess.run(
        ["age", "--decrypt", "--identity", str(key), str(blob)],
        capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    assert out.stdout == VALUE
    # And the CLI's ciphertext decrypts here.
    enc = subprocess.run(
        ["age", "--encrypt", "--recipient", recipient],
        input=VALUE.encode(), capture_output=True, timeout=30)
    assert enc.returncode == 0
    assert peer.age_decrypt(identity, enc.stdout).decode() == VALUE


# ------------------------------------------------------------- allowlist
def test_allowlist_from_stories_and_providers_excludes_per_device():
    allowed = peer.allowlist()
    assert allowed[BRIDGE] == "snackbar"
    assert allowed[PROVIDER] == "marksmith"
    assert allowed["snackbar/marksmith/github/token"] == "marksmith"
    assert allowed["snackbar/feedmachine/fitzroysttheatre/api-token"] \
        == "feedmachine"
    # Per-device / marker namespaces never transfer.
    assert "snackbar/marksmith/mcp/token" not in allowed
    assert not any(ns.startswith("snackbar/ssh/") for ns in allowed)
    assert "snackbar/marksmith/security/ecosystem-decision" not in allowed
    assert "snackbar/homenook/samba/wizard-password-set" not in allowed
    assert "snackbar/marksmith/network/everland-routing-verified" \
        not in allowed
    assert "snackbar/marksmith/github/imac-ssh-verified" not in allowed


# ----------------------------------------------------------------- serve
def test_serve_returns_ciphertext_only(fake):
    identity, recipient = peer.new_age_identity()
    status, payload = peer.serve(
        PROVIDER, recipient, proof_headers(PROVIDER, recipient),
        requester="everland")
    assert status == 200
    assert VALUE not in str(payload)
    assert TOKEN not in str(payload)
    decrypted = peer.age_decrypt(
        identity, base64.b64decode(payload["ciphertext"]))
    assert decrypted.decode() == VALUE
    audit = peer.AUDIT_FILE.read_text()
    assert VALUE not in audit and TOKEN not in audit
    assert "peer-serve" in audit and PROVIDER in audit


def test_serve_fails_closed(fake, monkeypatch):
    _identity, recipient = peer.new_age_identity()
    # Bad proof, stale proof, replayed nonce, non-allowlisted.
    assert peer.serve(PROVIDER, recipient,
                      proof_headers(PROVIDER, recipient, token="wrong"))[0] \
        == 401
    stale = proof_headers(PROVIDER, recipient,
                          ts=int(time.time()) - 3600, nonce="stale")
    assert peer.serve(PROVIDER, recipient, stale)[0] == 401
    good = proof_headers(PROVIDER, recipient, nonce="replay-me")
    assert peer.serve(PROVIDER, recipient, good)[0] == 200
    assert peer.serve(PROVIDER, recipient, good)[0] == 401
    ssh_ns = "snackbar/ssh/everland/id-passphrase"
    assert peer.serve(ssh_ns, recipient,
                      proof_headers(ssh_ns, recipient, nonce="ssh"))[0] == 403
    # No bridge token on this host: refuse even a well-formed request.
    del fake.data[(BRIDGE, "snackbar")]
    monkeypatch.setattr(peer.platform, "system", lambda: "Darwin")
    assert peer.serve(PROVIDER, recipient,
                      proof_headers(PROVIDER, recipient, nonce="x"))[0] == 503
    # Bearer with the shared token also authenticates (tunnel/MCP).
    fake.data[(BRIDGE, "snackbar")] = TOKEN
    assert peer.serve(PROVIDER, recipient,
                      {"Authorization": f"Bearer {TOKEN}"})[0] == 200
    # Missing secret on this peer is a clean 404 for the next peer.
    assert peer.serve("snackbar/marksmith/env/gemini-api-key", recipient,
                      {"Authorization": f"Bearer {TOKEN}"})[0] == 404


# ----------------------------------------------------------------- fetch
def test_fetch_lan_first_stores_verified(fake, monkeypatch):
    del fake.data[(PROVIDER, "marksmith")]
    monkeypatch.setattr(peer, "live_device", lambda: "everland")
    calls = []

    def transport(base, namespace, recipient, token):
        calls.append(base)
        assert token == TOKEN
        if "wonderland.local" in base:
            raise ConnectionError("LAN asleep")
        # Simulate the peer serving ciphertext for our recipient.
        ciphertext = peer.age_encrypt(recipient, VALUE.encode())
        return 200, {"ok": True, "ciphertext":
                     base64.b64encode(ciphertext).decode()}

    result = peer.fetch(PROVIDER, peers=["wonderland"],
                        transport=transport)
    assert result["stored"] and result["peer"] == "wonderland"
    assert result["route"] == "tailscale"  # LAN tried first, fell back
    assert calls[0] == "http://wonderland.local:8484"
    assert fake.data[(PROVIDER, "marksmith")] == VALUE
    assert VALUE not in str(result)
    assert VALUE not in peer.AUDIT_FILE.read_text()
    # Second fetch is a no-op while present.
    again = peer.fetch(PROVIDER, peers=["wonderland"],
                       transport=transport)
    assert again["already_present"]


def test_fetch_refuses_without_bridge_token(fake, monkeypatch):
    del fake.data[(BRIDGE, "snackbar")]
    del fake.data[(PROVIDER, "marksmith")]
    monkeypatch.setattr(peer.platform, "system", lambda: "Darwin")
    with pytest.raises(RuntimeError, match="Bridge token missing"):
        peer.fetch(PROVIDER, peers=["wonderland"],
                   transport=lambda *a: (200, {}))
    with pytest.raises(ValueError):
        peer.fetch("snackbar/ssh/everland/id-passphrase")


def test_peer_bases_lan_before_tailnet():
    bases = peer.peer_bases("agentdigital")
    assert bases[0] == ("lan-direct", "http://agentdigital.local:8484")
    assert bases[-1][0] == "tailscale"
    assert bases[-1][1].endswith(".tailc7bdeb.ts.net:8443")


def test_fetch_provider_keys_reports_names_only(fake, monkeypatch):
    monkeypatch.setattr(peer, "live_device", lambda: "everland")

    def fake_fetch(namespace, force=False):
        if namespace == PROVIDER:
            return {"ok": True, "stored": True}
        raise RuntimeError("no peer")

    monkeypatch.setattr(peer, "fetch", fake_fetch)
    # Provider present locally except openrouter (deleted below).
    for ns in peer.provider_namespaces():
        fake.data[(ns, "marksmith")] = "present"
    del fake.data[(PROVIDER, "marksmith")]
    result = peer.fetch_provider_keys()
    assert result["fetched"] == [PROVIDER]
    assert result["unavailable"] == []
    assert VALUE not in str(result)


@pytest.mark.asyncio
async def test_peer_routes(fake):
    from aiohttp import web
    from aiohttp.test_utils import TestClient, TestServer

    from app.api.peer_secrets_api import register_peer_secrets_routes
    app = web.Application()
    register_peer_secrets_routes(app)
    identity, recipient = peer.new_age_identity()
    async with TestClient(TestServer(app)) as client:
        unauth = await client.post("/api/peer-secrets/serve", json={
            "namespace": PROVIDER, "recipient": recipient})
        assert unauth.status == 401
        ok = await client.post(
            "/api/peer-secrets/serve",
            json={"namespace": PROVIDER, "recipient": recipient,
                  "requester": "everland"},
            headers=proof_headers(PROVIDER, recipient, nonce="route"))
        assert ok.status == 200
        payload = await ok.json()
        assert VALUE not in str(payload)
        assert peer.age_decrypt(
            identity,
            base64.b64decode(payload["ciphertext"])).decode() == VALUE
        status = await client.get("/api/peer-secrets/status")
        body = await status.json()
        assert body["bridge_token_present"] is True
        assert VALUE not in str(body) and TOKEN not in str(body)
