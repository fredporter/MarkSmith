"""Peer secret fetch: age-encrypted, authenticated, ciphertext only.

Fred, 2026-12-27: Setup Stories must auto-clear via a peer device
instead of manual paste, and provider keys / the bridge token move
device-to-device as ciphertext only. Design, minimal and sturdy:

- Allowlist only. A namespace is fetchable iff it is a real secret
  step in the Setup Stories catalogue (kind secret / rotate-secret /
  cogsend-api-key / migrate-encryption-key) or a provider key from
  the Secret Store matrix. Decision markers (STEP_VALUES), SSH key
  passphrases (per-device, ``snackbar/ssh/*``) and the per-device MCP
  token are never transferable.
- Authenticated with the existing shared Snackbar bridge token
  secret (``snackbar/snackbar/bridge/token``), fail closed: a host
  without the token neither serves nor fetches. The token itself
  never travels: the requester sends an HMAC-SHA256 proof over
  ``namespace|recipient|timestamp|nonce`` (a Bearer header is also
  accepted for tunnel/MCP callers). Stale timestamps and replayed
  nonces are refused.
- Age-encrypted to a fresh ephemeral recipient per fetch. The peer
  encrypts the value to the requester's recipient and returns
  ciphertext only; the requester decrypts in memory and stores into
  its own Snackbar store (Keychain on Macs, age store on everland),
  hash-verified. The age format here is the real v1 X25519 format,
  interoperable with the ``age`` CLI (proven in tests); no age binary
  is needed on the Macs.
- LAN-direct first, Tailscale fallback: the LAN leg is an SSH
  tunnel to the peer's LAN address (``-L`` to its loopback backend,
  host key verified against the known tailnet name via
  HostKeyAlias; backends stay loopback-only), then the tailnet
  Serve URL ``https://<device>.tailc7bdeb.ts.net:8443``. HMAC
  proof + age ciphertext keep every leg token- and plaintext-free.
- Audit metadata only (namespace, devices, route, recipient
  fingerprint, result) appended to the Snackbar secret audit log.
  Values, tokens and ciphertext never enter logs or responses.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import platform
import re
import secrets as _pysecrets
import socket
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

BRIDGE_NAMESPACE = "snackbar/snackbar/bridge/token"
BRIDGE_CLIENT = "snackbar"
DEVICES = ("everland", "agentdigital", "wonderland")
TAILNET_SUFFIX = "tailc7bdeb.ts.net"
SERVE_PORT = 8443
BACKEND_PORT = 8484
DEVICE_USERS = {"everland": "wizard", "agentdigital": "fredporter",
                "wonderland": "fredbook"}
LAN_HOSTS = {
    "everland": ("everland.local", "linux.local"),
    "agentdigital": ("agentdigital.local",),
    "wonderland": ("wonderland.local",),
}
# Per-device secrets: fetchable from nobody, ever.
NEVER_TRANSFER = frozenset({"snackbar/marksmith/mcp/token"})
PROOF_WINDOW_SECONDS = 120
AUDIT_FILE = Path.home() / "Code/.udos/runtime/secret-audit.log"

_seen_nonces: dict[str, float] = {}


# ---------------------------------------------------------------- age
# Real age v1 X25519 recipient format (filippo.io/age), implemented
# on `cryptography` so Macs need no age binary. Interop with the age
# CLI is covered by tests where the binary exists.
_BECH32 = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"


def _bech32_polymod(values) -> int:
    chk = 1
    for v in values:
        b = chk >> 25
        chk = (chk & 0x1FFFFFF) << 5 ^ v
        for i, gen in enumerate(
                (0x3B6A57B2, 0x26508E6D, 0x1EA119FA, 0x3D4233DD, 0x2A1462B3)):
            if (b >> i) & 1:
                chk ^= gen
    return chk


def _hrp_expand(hrp: str) -> list[int]:
    return [ord(c) >> 5 for c in hrp] + [0] + [ord(c) & 31 for c in hrp]


def _convertbits(data, frm: int, to: int, pad: bool = True):
    acc = bits = 0
    out = []
    maxv = (1 << to) - 1
    for v in data:
        acc = (acc << frm) | v
        bits += frm
        while bits >= to:
            bits -= to
            out.append((acc >> bits) & maxv)
    if pad:
        if bits:
            out.append((acc << (to - bits)) & maxv)
    elif bits >= frm or ((acc << (to - bits)) & maxv):
        return None
    return out


def _bech32_encode(hrp: str, payload: bytes) -> str:
    data = _convertbits(payload, 8, 5)
    polymod = _bech32_polymod(_hrp_expand(hrp) + data + [0] * 6) ^ 1
    checksum = [(polymod >> 5 * (5 - i)) & 31 for i in range(6)]
    return hrp + "1" + "".join(_BECH32[d] for d in data + checksum)


def _bech32_decode(expected_hrp: str, text: str) -> bytes:
    text = text.strip()
    if text.lower() != text and text.upper() != text:
        raise ValueError("mixed-case bech32")
    lowered = text.lower()
    pos = lowered.rfind("1")
    if pos < 1 or lowered[:pos] != expected_hrp:
        raise ValueError("unexpected bech32 prefix")
    try:
        data = [_BECH32.index(c) for c in lowered[pos + 1:]]
    except ValueError:
        raise ValueError("bad bech32 character") from None
    if _bech32_polymod(_hrp_expand(expected_hrp) + data) != 1:
        raise ValueError("bech32 checksum mismatch")
    payload = _convertbits(data[:-6], 5, 8, pad=False)
    if payload is None:
        raise ValueError("bad bech32 payload")
    return bytes(payload)


def _b64(raw: bytes) -> str:
    return base64.b64encode(raw).decode().rstrip("=")


def _unb64(text: str) -> bytes:
    return base64.b64decode(text + "=" * (-len(text) % 4), validate=True)


def _hkdf(ikm: bytes, salt: bytes, info: bytes) -> bytes:
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=salt,
                info=info).derive(ikm)


def new_age_identity() -> tuple[str, str]:
    """Ephemeral (identity, recipient); identity never leaves memory."""
    from cryptography.hazmat.primitives.asymmetric.x25519 import (
        X25519PrivateKey)
    priv = X25519PrivateKey.generate()
    recipient = _bech32_encode("age", priv.public_key().public_bytes_raw())
    identity = _bech32_encode(
        "age-secret-key-", priv.private_bytes_raw()).upper()
    return identity, recipient


def recipient_fingerprint(recipient: str) -> str:
    return hashlib.sha256(recipient.encode()).hexdigest()[:12]


def age_encrypt(recipient: str, plaintext: bytes) -> bytes:
    from cryptography.hazmat.primitives.asymmetric.x25519 import (
        X25519PrivateKey, X25519PublicKey)
    from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
    pub = _bech32_decode("age", recipient)
    if len(pub) != 32:
        raise ValueError("age recipient must be 32 bytes")
    file_key = os.urandom(16)
    ephemeral = X25519PrivateKey.generate()
    share = ephemeral.public_key().public_bytes_raw()
    shared = ephemeral.exchange(X25519PublicKey.from_public_bytes(pub))
    wrap_key = _hkdf(shared, share + pub, b"age-encryption.org/v1/X25519")
    enc_file_key = ChaCha20Poly1305(wrap_key).encrypt(
        b"\x00" * 12, file_key, None)
    header = (f"age-encryption.org/v1\n-> X25519 {_b64(share)}\n"
              f"{_b64(enc_file_key)}\n---")
    mac = hmac.new(_hkdf(file_key, b"", b"header"), header.encode(),
                   hashlib.sha256).digest()
    nonce = os.urandom(16)
    payload_key = _hkdf(file_key, nonce, b"payload")
    # STREAM: 64KiB chunks, nonce = 11-byte counter + last-chunk flag.
    chunks = [plaintext[i:i + 65536]
              for i in range(0, len(plaintext), 65536)] or [b""]
    body = bytearray(nonce)
    for index, chunk in enumerate(chunks):
        last = b"\x01" if index == len(chunks) - 1 else b"\x00"
        body += ChaCha20Poly1305(payload_key).encrypt(
            index.to_bytes(11, "big") + last, chunk, None)
    return f"{header} {_b64(mac)}\n".encode() + bytes(body)


def age_decrypt(identity: str, ciphertext: bytes) -> bytes:
    from cryptography.hazmat.primitives.asymmetric.x25519 import (
        X25519PrivateKey, X25519PublicKey)
    from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
    secret = _bech32_decode("age-secret-key-", identity)
    if len(secret) != 32:
        raise ValueError("age identity must be 32 bytes")
    priv = X25519PrivateKey.from_private_bytes(secret)
    pub = priv.public_key().public_bytes_raw()
    head, sep, body = ciphertext.partition(b"\n--- ")
    if not sep:
        raise ValueError("not an age file")
    mac_line, _, payload = body.partition(b"\n")
    lines = head.decode().splitlines()
    if not lines or lines[0] != "age-encryption.org/v1":
        raise ValueError("unsupported age version")
    file_key = None
    for i, line in enumerate(lines):
        if line.startswith("-> X25519 ") and i + 1 < len(lines):
            share = _unb64(line[len("-> X25519 "):].strip())
            shared = priv.exchange(X25519PublicKey.from_public_bytes(share))
            wrap_key = _hkdf(shared, share + pub,
                             b"age-encryption.org/v1/X25519")
            try:
                file_key = ChaCha20Poly1305(wrap_key).decrypt(
                    b"\x00" * 12, _unb64(lines[i + 1].strip()), None)
                break
            except Exception:
                continue
    if file_key is None:
        raise ValueError("age identity does not match any recipient")
    header = head.decode() + "\n---"
    expected = hmac.new(_hkdf(file_key, b"", b"header"), header.encode(),
                        hashlib.sha256).digest()
    if not hmac.compare_digest(expected, _unb64(mac_line.decode().strip())):
        raise ValueError("age header MAC mismatch")
    nonce, stream = payload[:16], payload[16:]
    payload_key = _hkdf(file_key, nonce, b"payload")
    out = bytearray()
    index = 0
    while stream:
        chunk, stream = stream[:65536 + 16], stream[65536 + 16:]
        last = b"\x01" if not stream else b"\x00"
        out += ChaCha20Poly1305(payload_key).decrypt(
            index.to_bytes(11, "big") + last, chunk, None)
        index += 1
    if index == 0:
        raise ValueError("age payload empty")
    return bytes(out)


# ------------------------------------------------------------ allowlist
def _story_allowlist() -> dict[str, str]:
    """namespace -> client, from Setup Stories real-secret steps."""
    from app.api.setup_stories_api import STEP_VALUES, STORIES
    allowed: dict[str, str] = {}
    for story in STORIES:
        for req in story["requires"]:
            namespace, client, _label, kind = req[:4]
            if kind not in ("secret", "rotate-secret", "cogsend-api-key",
                            "migrate-encryption-key"):
                continue
            if namespace in STEP_VALUES:  # decision marker, not a secret
                continue
            meta = req[4] if len(req) > 4 else {}
            action = str(meta.get("action") or "")
            if kind == "secret" and action and action not in (
                    "peer-fetch-secret", "store-github-token"):
                continue  # proof/DONE-marker step, not a transferable secret
            allowed[namespace] = client
    return allowed


def provider_namespaces() -> dict[str, str]:
    """Provider key namespaces from the Secret Store matrix."""
    from app.api.secret_store_api import PROVIDER_SECRET_KEYS
    from app.secret.store import namespace_for
    return {namespace_for(name): "marksmith"
            for name in PROVIDER_SECRET_KEYS}


def allowlist() -> dict[str, str]:
    allowed = {**provider_namespaces(), **_story_allowlist()}
    for namespace in list(allowed):
        if namespace in NEVER_TRANSFER or namespace.startswith(
                "snackbar/ssh/"):
            del allowed[namespace]
    return allowed


def client_for(namespace: str) -> str | None:
    return allowlist().get(namespace)


# ---------------------------------------------------------------- audit
def _audit(action: str, namespace: str, **meta) -> None:
    """Metadata only: never a value, token or ciphertext."""
    try:
        AUDIT_FILE.parent.mkdir(parents=True, exist_ok=True)
        record = {"ts": time.time(), "action": action,
                  "namespace": namespace, "client": "peer-secrets", **meta}
        with AUDIT_FILE.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record) + "\n")
    except OSError:
        pass  # audit sink must never break the transfer path


def recent_audit(limit: int = 20) -> list[dict]:
    try:
        lines = AUDIT_FILE.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    out = []
    for line in reversed(lines):
        if len(out) >= limit:
            break
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict) and event.get("client") == "peer-secrets":
            out.append(event)
    return out


# ----------------------------------------------------------------- auth
def _secrets():
    from snackbar import secrets
    return secrets


def bridge_token() -> str:
    """Shared bridge token from this host's store; '' when absent.

    Env override is tests/dev only (same rule as snackbar.bridge).
    On Linux the age store's bridge-token.age is the canonical copy.
    """
    override = os.environ.get("SNACKBAR_BRIDGE_TOKEN", "").strip()
    if override:
        return override
    try:
        token = _secrets().use(BRIDGE_NAMESPACE, BRIDGE_CLIENT).strip()
        if token:
            return token
    except Exception:
        pass
    if platform.system() == "Linux":
        try:
            from snackbar import linux_secret_store
            return linux_secret_store.load_bridge_token().strip()
        except Exception:
            pass
    return ""


def _proof_message(namespace: str, recipient: str, timestamp: str,
                   nonce: str) -> bytes:
    return f"{namespace}|{recipient}|{timestamp}|{nonce}".encode()


def make_proof(token: str, namespace: str, recipient: str,
               timestamp: str, nonce: str) -> str:
    return hmac.new(token.encode(),
                    _proof_message(namespace, recipient, timestamp, nonce),
                    hashlib.sha256).hexdigest()


def _authorised(headers: dict, namespace: str, recipient: str,
                token: str) -> bool:
    """HMAC proof (preferred) or Bearer; fail closed without a token."""
    if not token:
        return False
    lowered = {k.lower(): v for k, v in headers.items()}
    bearer = lowered.get("authorization", "")
    if bearer and hmac.compare_digest(bearer, f"Bearer {token}"):
        return True
    timestamp = lowered.get("x-peer-timestamp", "")
    nonce = lowered.get("x-peer-nonce", "")
    proof = lowered.get("x-peer-proof", "")
    if not (timestamp and nonce and proof):
        return False
    try:
        if abs(time.time() - float(timestamp)) > PROOF_WINDOW_SECONDS:
            return False
    except ValueError:
        return False
    now = time.time()
    for old, seen_at in list(_seen_nonces.items()):
        if now - seen_at > PROOF_WINDOW_SECONDS * 2:
            del _seen_nonces[old]
    if nonce in _seen_nonces:
        return False
    expected = make_proof(token, namespace, recipient, timestamp, nonce)
    if not hmac.compare_digest(proof, expected):
        return False
    _seen_nonces[nonce] = now
    return True


def live_device() -> str:
    if platform.system() == "Linux":
        return "everland"
    node = re.sub(r"[^a-z0-9]", "", platform.node().lower())
    if node.startswith(("freddyimac", "agentdigital")) or "imac" in node:
        return "agentdigital"
    return "wonderland"


# ---------------------------------------------------------------- serve
def serve(namespace: str, recipient: str, headers: dict,
          requester: str = "") -> tuple[int, dict]:
    """Peer endpoint core: ciphertext only, or a refusal. No values out."""
    requester = (requester or "unknown")[:32]
    fingerprint = recipient_fingerprint(recipient or "")
    client = client_for(namespace)
    if client is None:
        _audit("peer-serve-refused", namespace, requester=requester,
               reason="not-allowlisted")
        return 403, {"ok": False, "error": "namespace is not peer-fetchable"}
    token = bridge_token()
    if not token:
        _audit("peer-serve-refused", namespace, requester=requester,
               reason="bridge-token-missing")
        return 503, {"ok": False, "fail_closed": True,
                     "error": "bridge token missing on this device; "
                              "refusing to serve peer secrets"}
    if not _authorised(headers, namespace, recipient, token):
        _audit("peer-serve-refused", namespace, requester=requester,
               reason="unauthorised", recipient=fingerprint)
        return 401, {"ok": False, "error": "unauthorised"}
    try:
        _bech32_decode("age", recipient)
    except ValueError:
        return 400, {"ok": False, "error": "invalid age recipient"}
    try:
        value = _secrets().use(namespace, client)
    except Exception:
        _audit("peer-serve-missing", namespace, requester=requester,
               recipient=fingerprint)
        return 404, {"ok": False, "error": "secret not on this device",
                     "device": live_device()}
    if not value:
        return 404, {"ok": False, "error": "secret empty on this device",
                     "device": live_device()}
    ciphertext = age_encrypt(recipient, value.encode())
    _audit("peer-serve", namespace, requester=requester,
           recipient=fingerprint, ciphertext_bytes=len(ciphertext))
    return 200, {"ok": True, "namespace": namespace,
                 "device": live_device(),
                 "ciphertext": base64.b64encode(ciphertext).decode()}


# ---------------------------------------------------------------- fetch
def peer_bases(device: str) -> list[tuple[str, str]]:
    """(route, base) LAN-direct first, then tailnet Serve."""
    override = os.environ.get("MARKSMITH_PEER_SECRET_PEERS", "").strip()
    if override:
        mapping = {}
        for item in override.split(","):
            if "=" in item:
                name, url = item.split("=", 1)
                mapping.setdefault(name.strip(), []).append(
                    ("override", url.strip().rstrip("/")))
        if device in mapping:
            return mapping[device]
    bases = [("lan-direct", f"http://{host}:{BACKEND_PORT}")
             for host in LAN_HOSTS.get(device, ())]
    bases.append(("tailscale",
                  f"https://{device}.{TAILNET_SUFFIX}:{SERVE_PORT}"))
    return bases


def _post_serve(base: str, namespace: str, recipient: str, token: str,
                timeout: float = 6) -> tuple[int, dict]:
    timestamp = str(int(time.time()))
    nonce = _pysecrets.token_hex(16)
    body = json.dumps({"namespace": namespace, "recipient": recipient,
                       "requester": live_device()}).encode()
    request = urllib.request.Request(
        base + "/api/peer-secrets/serve", data=body, method="POST",
        headers={"Content-Type": "application/json",
                 "Accept": "application/json",
                 "X-Peer-Device": live_device(),
                 "X-Peer-Timestamp": timestamp,
                 "X-Peer-Nonce": nonce,
                 "X-Peer-Proof": make_proof(
                     token, namespace, recipient, timestamp, nonce)})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, json.loads(
                response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        try:
            return exc.code, json.loads(exc.read().decode("utf-8"))
        except Exception:
            return exc.code, {}


def _lan_tunnel_post(device: str, lan_host: str, namespace: str,
                     recipient: str, token: str,
                     timeout: float = 6) -> tuple[int, dict]:
    """LAN-direct leg: SSH tunnel to the peer LAN IP, backend loopback.

    The peer backend binds 127.0.0.1 only, so LAN-direct means an
    SSH ``-L`` tunnel over the LAN (no relay), host key checked
    against the already-known tailnet name. Any failure raises and
    the caller falls back to the tailnet Serve URL.
    """
    ip = socket.gethostbyname(lan_host)
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        local_port = probe.getsockname()[1]
    env = dict(os.environ)
    agent_sock = Path.home() / ".ssh" / "agent.sock"
    if not env.get("SSH_AUTH_SOCK") and agent_sock.exists():
        env["SSH_AUTH_SOCK"] = str(agent_sock)
    proc = subprocess.Popen(
        ["ssh", "-N", "-o", "BatchMode=yes", "-o", "ConnectTimeout=4",
         "-o", "ExitOnForwardFailure=yes",
         "-o", f"HostKeyAlias={device}.{TAILNET_SUFFIX}",
         "-L", f"127.0.0.1:{local_port}:127.0.0.1:{BACKEND_PORT}",
         f"{DEVICE_USERS[device]}@{ip}"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
    try:
        deadline = time.time() + timeout
        while time.time() < deadline:
            if proc.poll() is not None:
                raise ConnectionError("LAN SSH tunnel refused")
            try:
                with socket.create_connection(
                        ("127.0.0.1", local_port), timeout=1):
                    break
            except OSError:
                time.sleep(0.15)
        else:
            raise ConnectionError("LAN SSH tunnel timed out")
        return _post_serve(f"http://127.0.0.1:{local_port}",
                           namespace, recipient, token, timeout=timeout)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()


def _store_verified(namespace: str, client: str, value: str) -> None:
    secrets = _secrets()
    secrets.store(namespace, client, value)
    check = secrets.use(namespace, client)
    if hashlib.sha256(check.encode()).digest() != \
            hashlib.sha256(value.encode()).digest():
        raise RuntimeError("Snackbar verification mismatch after peer fetch")


def fetch(namespace: str, *, force: bool = False, peers=None,
          transport=None) -> dict:
    """Fetch one allowlisted secret from a peer into this store.

    Tries LAN-direct then tailnet per peer device. Returns metadata
    only; the value is decrypted in memory and never returned.
    """
    client = client_for(namespace)
    if client is None:
        raise ValueError("namespace is not peer-fetchable")
    if not force:
        try:
            if _secrets().exists(namespace, client):
                return {"ok": True, "namespace": namespace,
                        "already_present": True, "device": live_device()}
        except Exception:
            pass
    token = bridge_token()
    if not token:
        _audit("peer-fetch-refused", namespace, reason="bridge-token-missing")
        raise RuntimeError(
            "Bridge token missing on this device, so peer fetch cannot "
            "authenticate. Add it once (Setup: Secrets on this device), "
            "then peer fetch keeps every other secret in sync.")
    identity, recipient = new_age_identity()
    devices = peers or [d for d in DEVICES if d != live_device()]
    attempts = []
    # LAN-direct on every peer before any tailnet leg.
    legs = [(device, route, base) for device in devices
            for route, base in peer_bases(device)]
    legs.sort(key=lambda leg: 0 if leg[1] == "lan-direct" else 1)
    for device, route, base in legs:
        if True:
            try:
                if transport is not None:
                    status, payload = transport(
                        base, namespace, recipient, token)
                elif route == "lan-direct":
                    lan_host = base.split("://", 1)[1].rsplit(":", 1)[0]
                    status, payload = _lan_tunnel_post(
                        device, lan_host, namespace, recipient, token)
                else:
                    status, payload = _post_serve(
                        base, namespace, recipient, token)
            except Exception as exc:  # offline peer / route: try next
                attempts.append({"device": device, "route": route,
                                 "error": type(exc).__name__})
                continue
            if status != 200 or not payload.get("ciphertext"):
                attempts.append({"device": device, "route": route,
                                 "status": status,
                                 "error": str(payload.get("error", ""))[:80]})
                continue
            value = age_decrypt(
                identity,
                base64.b64decode(payload["ciphertext"])).decode()
            if not value.strip():
                attempts.append({"device": device, "route": route,
                                 "error": "empty value"})
                continue
            _store_verified(namespace, client, value)
            _audit("peer-fetch", namespace, peer=device, route=route,
                   recipient=recipient_fingerprint(recipient))
            return {"ok": True, "namespace": namespace, "stored": True,
                    "peer": device, "route": route,
                    "device": live_device(), "attempts": attempts}
    _audit("peer-fetch-failed", namespace,
           attempts=[f"{a['device']}/{a['route']}" for a in attempts])
    raise RuntimeError(
        "No peer could serve " + namespace + " ("
        + "; ".join(f"{a['device']} {a['route']}: "
                    f"{a.get('status', a.get('error', ''))}"
                    for a in attempts) + ")")


def fetch_provider_keys(*, force: bool = False) -> dict:
    """Fill missing provider keys from peers; names only in the report."""
    fetched, present, unavailable = [], [], []
    for namespace in sorted(provider_namespaces()):
        client = client_for(namespace)
        try:
            if not force and _secrets().exists(namespace, client):
                present.append(namespace)
                continue
        except Exception:
            pass
        try:
            result = fetch(namespace, force=force)
            (present if result.get("already_present")
             else fetched).append(namespace)
        except Exception:
            unavailable.append(namespace)
    return {"ok": True, "fetched": fetched, "already_present": present,
            "unavailable": unavailable, "device": live_device()}


def status() -> dict:
    """Metadata for Server/Setup surfaces: presence, peers, audit."""
    rows = []
    for namespace, client in sorted(allowlist().items()):
        try:
            present = bool(_secrets().exists(namespace, client))
        except Exception:
            present = False
        rows.append({"namespace": namespace, "client": client,
                     "present": present})
    return {"ok": True, "device": live_device(),
            "bridge_token_present": bool(bridge_token()),
            "peers": {d: [base for _route, base in peer_bases(d)]
                      for d in DEVICES if d != live_device()},
            "allowlist": rows, "audit": recent_audit()}
