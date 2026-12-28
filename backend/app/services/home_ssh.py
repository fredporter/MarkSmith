"""Home-network login SSH: publish public keys, authorize peers, Linux reconciles.

Private keys never leave the host that owns them. Public keys travel over
the existing tailnet MarkSmith Serve URLs. everland coordinates the mesh
when it is reachable; each device still authorizes keys locally.
"""
from __future__ import annotations

import getpass
import json
import os
import platform
import re
import socket
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

DEVICES = ("wonderland", "agentdigital", "everland")
# Mac Setup proves the other Mac. everland join is Linux Setup/reconcile.
MAC_LOGIN_PEERS = {
    "wonderland": ("agentdigital",),
    "agentdigital": ("wonderland",),
    "everland": ("wonderland", "agentdigital"),
}
SERVE_PORT = 8443
PUBKEY_RE = re.compile(
    r"^(ssh-(?:ed25519|rsa)|ecdsa-sha2-nistp256) [A-Za-z0-9+/=]+(?: .*)?$"
)


def required_login_peers(device: str | None = None) -> tuple[str, ...]:
    return MAC_LOGIN_PEERS[device or live_device()]


def live_device() -> str:
    if platform.system() == "Linux":
        return "everland"
    node = re.sub(r"[^a-z0-9]", "", platform.node().lower())
    if node.startswith(("freddyimac", "agentdigital")) or "imac" in node:
        return "agentdigital"
    return "wonderland"


def peer_base(device: str) -> str:
    override = os.environ.get("MARKSMITH_HOME_SSH_PEERS", "").strip()
    if override:
        mapping = {}
        for item in override.split(","):
            if "=" in item:
                name, url = item.split("=", 1)
                mapping[name.strip()] = url.strip().rstrip("/")
        if device in mapping:
            return mapping[device]
    return f"https://{device}.tailc7bdeb.ts.net:{SERVE_PORT}"


def login_key_paths(home: Path | None = None) -> tuple[Path, Path]:
    root = (home or Path.home()) / ".ssh"
    private = root / "id_ed25519"
    if not private.is_file():
        private = root / "id_rsa"
    return private, Path(str(private) + ".pub")


def read_login_pubkey(home: Path | None = None) -> str:
    _private, public = login_key_paths(home)
    if not public.is_file():
        raise RuntimeError("This device has no login public key to publish.")
    line = public.read_text(encoding="utf-8").strip().splitlines()[0].strip()
    return normalize_pubkey(line)


def normalize_pubkey(value: str) -> str:
    line = " ".join((value or "").strip().split())
    if "PRIVATE KEY" in line or not PUBKEY_RE.match(line):
        raise ValueError("only a single SSH public key is accepted")
    parts = line.split()
    return f"{parts[0]} {parts[1]}" + (f" {' '.join(parts[2:])}" if len(parts) > 2 else "")


def pubkey_blob(value: str) -> str:
    return normalize_pubkey(value).split()[1]


def sshd_listening(port: int = 22) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=1.5):
            return True
    except OSError:
        return False


def identity(home: Path | None = None) -> dict:
    pubkey = None
    error = None
    try:
        pubkey = read_login_pubkey(home)
    except Exception as exc:
        error = str(exc)
    return {
        "ok": pubkey is not None,
        "device": live_device(),
        "user": getpass.getuser(),
        "hostname": platform.node(),
        "pubkey": pubkey,
        "sshd": sshd_listening(),
        "error": error,
    }


def authorized_keys_path(home: Path | None = None) -> Path:
    return (home or Path.home()) / ".ssh" / "authorized_keys"


def authorize_keys(keys: list[str], home: Path | None = None) -> dict:
    """Add peer public keys to this account. Never removes existing keys."""
    cleaned = [normalize_pubkey(key) for key in keys]
    ssh_dir = (home or Path.home()) / ".ssh"
    ssh_dir.mkdir(mode=0o700, exist_ok=True)
    path = authorized_keys_path(home)
    existing = path.read_text(encoding="utf-8") if path.is_file() else ""
    blobs = {pubkey_blob(line) for line in existing.splitlines()
             if line.strip() and not line.strip().startswith("#")
             and PUBKEY_RE.match(" ".join(line.split()))}
    added = []
    lines = existing.splitlines()
    for key in cleaned:
        blob = pubkey_blob(key)
        if blob in blobs:
            continue
        lines.append(key)
        blobs.add(blob)
        added.append(blob[-12:])
    text = "\n".join(lines).rstrip() + ("\n" if lines else "")
    path.write_text(text, encoding="utf-8")
    os.chmod(ssh_dir, 0o700)
    os.chmod(path, 0o600)
    stored = path.read_text(encoding="utf-8")
    missing = [pubkey_blob(key)[-12:] for key in cleaned
               if pubkey_blob(key) not in stored]
    if missing:
        raise RuntimeError("authorized_keys did not keep a peer public key")
    return {"ok": True, "added": len(added), "kept": len(cleaned) - len(added),
            "device": live_device(), "user": getpass.getuser()}


def fetch_json(url: str, payload: dict | None = None, timeout: int = 8) -> dict:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url, data=data,
        headers={"Accept": "application/json",
                 **({"Content-Type": "application/json"} if data else {})},
        method="GET" if data is None else "POST")
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_peer_identity(device: str) -> dict:
    try:
        payload = fetch_json(peer_base(device) + "/api/home-ssh/identity")
    except urllib.error.HTTPError as exc:
        raise RuntimeError(
            f"{device} MarkSmith has no home-ssh identity yet "
            f"(HTTP {exc.code}). Open Setup on {device} after that "
            "machine is running this MarkSmith build.") from exc
    except Exception as exc:
        raise RuntimeError(f"Could not read {device} home-ssh identity: {exc}") from exc
    if not payload.get("pubkey"):
        raise RuntimeError(f"{device} published no login public key")
    payload["pubkey"] = normalize_pubkey(str(payload["pubkey"]))
    return payload


def local_authorize_from_peers(home: Path | None = None) -> dict:
    """On this device, fetch peer public keys and authorize them locally."""
    local = live_device()
    keys = []
    missing = []
    peers = []
    for device in DEVICES:
        if device == local:
            continue
        try:
            ident = fetch_peer_identity(device)
            keys.append(ident["pubkey"])
            peers.append({"device": device, "user": ident.get("user"),
                          "ok": True})
        except Exception as exc:
            missing.append({"device": device, "error": str(exc)})
            peers.append({"device": device, "ok": False, "error": str(exc)})
    result = authorize_keys(keys, home=home) if keys else {
        "ok": False, "added": 0, "kept": 0, "device": local,
        "user": getpass.getuser()}
    result["peers"] = peers
    result["missing"] = missing
    if missing and not keys:
        raise RuntimeError(
            "No peer login keys were published. " +
            "; ".join(f"{row['device']}: {row['error']}" for row in missing))
    result["ok"] = not missing
    return result


def secret_presence() -> dict:
    """Boolean Secret Store presence only. Never reads a value."""
    try:
        from snackbar import secrets
    except Exception:
        return {"mcp_token": False, "github_token": False,
                "bridge_token": False, "home_authorized": False}

    def present(namespace: str, client: str) -> bool:
        try:
            return bool(secrets.exists(namespace, client))
        except Exception:
            return False

    return {
        "mcp_token": present("snackbar/marksmith/mcp/token", "marksmith"),
        "github_token": present("snackbar/marksmith/github/token", "marksmith"),
        "bridge_token": present("snackbar/snackbar/bridge/token", "snackbar"),
        "home_authorized": present(
            "snackbar/marksmith/ssh/home-authorized", "marksmith"),
    }


def ensure_local_mcp_token() -> dict:
    """Create this Linux host's MCP token when it is missing. Never returns it."""
    if live_device() != "everland":
        raise RuntimeError("Only everland creates its MCP token during reconcile.")
    presence = secret_presence()
    if presence["mcp_token"]:
        return {"created": False, "present": True}
    import secrets as pysecrets

    from snackbar import secrets

    token = pysecrets.token_urlsafe(32)
    secrets.store("snackbar/marksmith/mcp/token", "marksmith", token)
    if not secrets.exists("snackbar/marksmith/mcp/token", "marksmith"):
        raise RuntimeError("everland MCP token was not stored.")
    return {"created": True, "present": True}


def ssh_whoami(user: str, device: str) -> str:
    result = subprocess.run(
        ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8",
         "-o", "StrictHostKeyChecking=accept-new",
         f"{user}@{device}", "whoami"],
        capture_output=True, text=True, timeout=20, check=False)
    output = (result.stdout + result.stderr).strip()
    if result.returncode == 0 and output.splitlines()[-1:] == [user]:
        return user
    last = output.splitlines()[-1] if output else f"exit {result.returncode}"
    raise RuntimeError(f"{user}@{device}: {last}")


def reconcile(home: Path | None = None) -> dict:
    """everland publishes the mesh, authorizes peers on itself, then proves SSH.

    Macs keep the authorized_keys write as a local Setup tap. Linux does not
    push keys onto another machine.
    """
    if live_device() != "everland":
        raise RuntimeError("Home SSH reconcile runs on everland.")
    identities = {live_device(): identity(home)}
    errors = []
    waiting = []
    for device in DEVICES:
        if device == live_device():
            continue
        try:
            identities[device] = fetch_peer_identity(device)
        except Exception as exc:
            errors.append(str(exc))
            waiting.append(device)
    mcp = ensure_local_mcp_token()
    authorized = []
    local_peer_keys = [row["pubkey"] for device, row in identities.items()
                       if device != live_device() and row.get("pubkey")]
    if local_peer_keys:
        written = authorize_keys(local_peer_keys, home=home)
        authorized.append(written)
        from snackbar import secrets
        secrets.store("snackbar/marksmith/ssh/home-authorized", "marksmith", "DONE")
    probes = []
    for device, row in identities.items():
        if device == live_device() or not row.get("user"):
            continue
        try:
            ssh_whoami(str(row["user"]), device)
            probes.append({"device": device, "ok": True, "user": row["user"]})
        except Exception as exc:
            probes.append({"device": device, "ok": False, "error": str(exc)})
            waiting.append(device)
            errors.append(str(exc))
    ok = not errors and all(item.get("ok", True) for item in probes)
    return {"ok": ok, "coordinator": "everland",
            "identities": {device: {"user": row.get("user"),
                                    "sshd": row.get("sshd"),
                                    "published": bool(row.get("pubkey"))}
                           for device, row in identities.items()},
            "authorized": authorized, "probes": probes,
            "waiting_on_device_setup": sorted(set(waiting)),
            "mcp_token": mcp, "errors": errors}


def status(home: Path | None = None) -> dict:
    local = identity(home)
    local["secrets"] = secret_presence()
    peers = []
    waiting = []
    for device in DEVICES:
        if device == live_device():
            continue
        try:
            peer = fetch_peer_identity(device)
            peer.pop("pubkey", None)
            peers.append(peer)
        except Exception as exc:
            peers.append({"device": device, "ok": False, "error": str(exc)})
            waiting.append(device)
    local_view = dict(local)
    local_view.pop("pubkey", None)
    return {"ok": True, "local": local_view, "peers": peers,
            "coordinator": "everland",
            "waiting_on_device_setup": waiting}
