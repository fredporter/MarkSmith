"""Setup Steps: one short step at a time, done in this page.

A step shows only on the device that must do it, and only while it is
not done. Three kinds, labelled in the page: one click (the backend
does or checks it), paste a value (straight to the SnackMachine Secret
Store, never shown back), or manual (copy the Terminal command, do
it, mark done). No step offers two ways to do the same thing.
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import tempfile
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

from aiohttp import web

ROOT = Path(__file__).resolve().parents[3]

# Story categories (Fred, 2026-12-24): System setup (host/install/
# secrets/keys) stays separate from Vault, Maintenance (cleanup/
# reclaim, e.g. Photos Takeout) and User (workspace/social/publish).
CATEGORIES = ("system", "vault", "maintenance", "user")
CATEGORY_LABELS = {"system": "System", "vault": "Vault",
                   "maintenance": "Maintenance", "user": "User"}

# id, title, workspace, category, required namespaces as
# (namespace, client, step label when missing, step kind).
# Simplified 2026-12-27 (Fred: bloated/confusing): 16 stories / 56
# steps -> 14 / 42. Retired agent-shells (installed and proven; its
# Grok step duplicated grok-shell) and cmmint-usb-restart-test
# (gate-1 passed; boot/try now lives in cmmint-installer). Merged
# each device's two SSH-encrypt steps into one (the action always
# encrypted both keys). everland no longer gets a home-SSH authorize
# step: reconcile authorizes everland itself. Details are one or two
# plain sentences; namespaces/clients are unchanged so completed
# steps stay completed.
# FeedMaster/CogSend space stories are GENERATED from the registry
# (all_stories below) — every space incl. pending/new, never hand-listed.
STORIES = [
    {
        "id": "publishsmith-wordpress",
        "title": "PublishSmith — WordPress",
        "workspace": "wizard", "category": "user", "hosts": ["Linux"],
        "requires": [
            ("snackbar/publishsmith/media-studio/user",
             "publishsmith", "WordPress username", "secret",
             {"devices": ["everland"],
              "detail": "Paste the WordPress username for the "
              "media library. It goes straight to SnackMachine.",
              "action": "peer-fetch-secret",
              "actionLabel": "Fetch from a peer",
              "secretFallback": True}),
            ("snackbar/publishsmith/media-studio/app-password",
             "publishsmith", "WordPress application password", "secret",
             {"devices": ["everland"],
              "detail": "In WordPress, Users, Profile, Application "
              "Passwords: create one for PublishSmith, paste it "
              "here. Not your login password.",
              "action": "peer-fetch-secret",
              "actionLabel": "Fetch from a peer",
              "secretFallback": True}),
        ],
    },
    {
        # Exposed keys (auditor 2026-12-24): Fred rotated them
        # 2026-12-26, fresh keys added on wonderland; rotation
        # markers sync locally, secret values stay per-device.
        "id": "exposed-keys-rotation",
        "title": "Exposed keys — replace them",
        "workspace": "wizard", "category": "system",
        "requires": [
            ("snackbar/marksmith/env/openrouter-api-key", "marksmith",
             "Replace the OpenRouter key", "rotate-secret",
             {"devices": ["everland", "agentdigital", "wonderland"],
              "detail": "The old key was in shared files. Delete it "
              "in OpenRouter, make a new one, paste it here.",
              "action": "peer-fetch-secret",
              "actionLabel": "Fetch fresh key from a peer",
              "secretFallback": True,
              "linkLabel": "Open OpenRouter Keys",
              "link": "https://openrouter.ai/settings/keys"}),
            ("snackbar/marksmith/env/deepseek-api-key", "marksmith",
             "Replace the DeepSeek key", "rotate-secret",
             {"devices": ["everland", "agentdigital", "wonderland"],
              "detail": "The old key was in shared files. Delete it "
              "in DeepSeek, make a new one, paste it here.",
              "action": "peer-fetch-secret",
              "actionLabel": "Fetch fresh key from a peer",
              "secretFallback": True,
              "linkLabel": "Open DeepSeek API keys",
              "link": "https://platform.deepseek.com/api_keys"}),
            ("snackbar/marksmith/env/mistral-api-key", "marksmith",
             "Replace the Mistral key", "rotate-secret",
             {"devices": ["everland", "agentdigital", "wonderland"],
              "detail": "The old key was in shared files. Delete it "
              "in Mistral, make a new one, paste it here.",
              "action": "peer-fetch-secret",
              "actionLabel": "Fetch fresh key from a peer",
              "secretFallback": True,
              "linkLabel": "Open Mistral API keys",
              "link": "https://console.mistral.ai/api-keys/"}),
            ("snackbar/marksmith/github/token", "marksmith",
             "Replace the GitHub token", "rotate-secret",
             {"devices": ["everland", "agentdigital", "wonderland"],
              "detail": "Delete old classic token (21 scopes). New "
              "fine-grained, family repos: Contents, Pull requests, "
              "Issues read/write; Metadata read-only; 90-day expiry. "
              "Paste it, or fetch fresh from a peer.",
              "linkLabel": "Open GitHub token settings",
              "link": "https://github.com/settings/tokens",
              "action": "peer-fetch-secret",
              "actionLabel": "Fetch fresh token from a peer",
              "secretFallback": True}),
            ("snackbar/wp-operations/github-oauth/decision",
             "wp-operations",
             "Check for a GitHub OAuth app for agentdigital.co",
             "secret",
             {"devices": ["everland", "agentdigital", "wonderland"],
              "detail": "Look for an app with callback "
              "https://agentdigital.co/callback. Delete it if it "
              "exists; nothing uses it. Then pick an answer below.",
              "linkLabel": "Open GitHub Developer settings",
              "link": "https://github.com/settings/developers",
              "choices": [
                  {"value": "DELETED", "label": "Deleted the app"},
                  {"value": "NONE-FOUND", "label": "No such app"},
              ]}),
            ("snackbar/marksmith/security/ecosystem-decision", "marksmith",
             "Old ecosystem folders: retire or purge?", "secret",
             {"devices": ["everland", "agentdigital", "wonderland"],
              "detail": "Retire the old ecosystem and Apps folders, "
              "or keep them and purge the secret files from "
              "history. Picking only records the choice.",
              "choices": [
                  {"value": "RETIRE", "label": "Retire them"},
                  {"value": "PURGE", "label": "Keep, purge history"},
              ]}),
            ("snackbar/marksmith/security/macbook-reaudit", "marksmith",
             "Re-check wonderland for exposed secrets", "secret",
             {"devices": ["wonderland"],
              "detail": "One click. Scans this Mac for exposed "
              "secrets and loose permissions. Names only, never "
              "values. Safe to redo.",
              "action": "macbook-reaudit",
              "actionLabel": "Run the check"}),
        ],
    },
    {
        "id": "marksmith-direct-gemini",
        "title": "Copilot — direct Gemini key",
        "workspace": "wizard", "category": "system",
        "hosts": ["Darwin"],
        "requires": [
            ("snackbar/marksmith/env/gemini-api-key", "marksmith",
             "Add a direct Gemini API key for Copilot", "secret",
             {"devices": ["wonderland", "agentdigital"],
              "detail": "One click fetches it from a peer device, "
              "age-encrypted. Or make a key in Google AI Studio "
              "and paste it here. Optional: Gemini via OpenRouter "
              "already works without it.",
              "linkLabel": "Open Google AI Studio",
              "link": "https://aistudio.google.com/app/apikey",
              "action": "peer-fetch-secret",
              "actionLabel": "Fetch from a peer",
              "secretFallback": True}),
        ],
    },
    {
        # Samba password lives only in Samba on everland, never in
        # SnackMachine or chat; these steps record DONE markers only.
        "id": "homenook-samba-kodak",
        "title": "KODAK Share — set up access",
        "workspace": "wizard", "category": "system",
        "requires": [
            ("snackbar/homenook/samba/wizard-password-set", "homenook",
             "Set the Share password on everland", "secret",
             {"devices": ["everland"],
              "detail": "Copy the command into Terminal on "
              "everland and type a new Share password twice. "
              "Typing stays hidden. Then mark done.",
              "copyText": "sudo smbpasswd -a wizard"}),
            ("snackbar/homenook/samba/share-verified", "homenook",
             "Check the Share opens", "secret",
             {"devices": ["everland"],
              "detail": "Copy the command into Terminal on "
              "everland and enter the Share password. A file "
              "listing means it works. Then mark done.",
              "copyText": "smbclient //localhost/Share -U wizard -c 'ls'"}),
        ],
    },
    {
        "id": "photos-takeout",
        "title": "Google Photos — reclaim space",
        "workspace": "wizard", "category": "maintenance",
        "hosts": ["Linux"],
        "parkedUntil": "2026-12-28",
        "parkedNote": "Fred will do this tomorrow (28 Dec).",
        "requires": [
            ("snackbar/homenook/photos-takeout/export-created", "homenook",
             "Start the Photos export", "secret",
             {"devices": ["everland"],
              "detail": "Open Takeout as hello@agentdigital.com.au. "
              "Tick Google Photos only, export to Drive as 50GB "
              "zip parts. Google emails when ready.",
              "linkLabel": "Open Google Takeout",
              "link": "https://takeout.google.com/"}),
            ("snackbar/homenook/photos-takeout/export-on-dell", "homenook",
             "Tell Agent Digital it is ready", "secret",
             {"devices": ["everland"],
              "detail": "When the email arrives, say \"takeout "
              "ready\". The copy on everland is checked by hash "
              "before anything is deleted."}),
            ("snackbar/homenook/photos-takeout/tranche-deleted", "homenook",
             "Delete the first checked batch", "secret",
             {"devices": ["everland"],
              "detail": "Delete only the list Agent Digital gives "
              "you, in Google Photos. Deleted items stay in "
              "Photos trash for 60 days.",
              "linkLabel": "Open Google Photos",
              "link": "https://photos.google.com/"}),
        ],
    },
    {
        # One click checks what is already true on everland and
        # records it; only the office/media choice needs Fred.
        "id": "linux-desktop-apps",
        "title": "everland desktop — standard apps",
        "workspace": "wizard", "category": "system", "hosts": ["Linux"],
        "requires": [
            ("snackbar/linux-desktop/steam-connected", "homenook",
             "Steam signed in", "secret",
             {"devices": ["everland"],
              "detail": "One click checks Steam is signed in on "
              "everland and records it.",
              "action": "verify-linux-desktop",
              "actionLabel": "Check this device"}),
            ("snackbar/linux-desktop/betterbird-accounts", "homenook",
             "Mail accounts set up", "secret",
             {"devices": ["everland"],
              "detail": "One click checks a mail profile exists on "
              "everland and records it.",
              "action": "verify-linux-desktop",
              "actionLabel": "Check this device"}),
            ("snackbar/linux-desktop/browser-default", "homenook",
             "Default browser set", "secret",
             {"devices": ["everland"],
              "detail": "One click checks the default browser "
              "(Chrome for daily use, Firefox as backup) and "
              "records it.",
              "action": "verify-linux-desktop",
              "actionLabel": "Check this device"}),
            ("snackbar/linux-desktop/office-media", "homenook",
             "Office and media apps: install or skip?", "secret",
             {"devices": ["everland"],
              "detail": "LibreOffice, VLC, GIMP and VS Code are not "
              "installed. Tell Agent Digital which you want, or "
              "skip them; the Macs cover office work.",
              "choices": [
                  {"value": "DONE", "label": "Sorted — mark done"},
              ]}),
        ],
    },
    {
        # CmMint USB + installer, merged. Hidden (later) until Fred
        # runs the bare-metal retest; never install over everland.
        "id": "cmmint-installer",
        "title": "CmMint — USB try and install",
        "workspace": "wizard", "category": "system", "hosts": ["Linux"],
        "later": True,
        "requires": [
            ("snackbar/cmmint/installer/boot-hero", "cmmint",
             "Boot the USB stick", "secret",
             {"devices": ["everland"],
              "detail": "Restart, tap F12, pick the UEFI USB entry. "
              "Never boot the MXT microSD (serial 150101v01); it "
              "corrupts the image. Success: the CmMint menu."}),
            ("snackbar/cmmint/installer/try-desktop", "cmmint",
             "Try the desktop — install nothing", "secret",
             {"devices": ["everland"],
              "detail": "Pick Classic Modern Mint, then Start Linux "
              "Mint. Check display, Wi-Fi and Files. On everland "
              "stop here; never install over it."}),
            ("snackbar/cmmint/installer/theme-pack", "cmmint",
             "Choose the theme", "secret",
             {"devices": ["everland"],
              "detail": "Classic Modern (System 7 look) is the "
              "default. Flat Modern is the plain alternative.",
              "choices": [
                  {"value": "CLASSIC", "label": "Classic Modern"},
                  {"value": "FLAT", "label": "Flat Modern"},
              ]}),
            ("snackbar/cmmint/installer/install-target", "cmmint",
             "Install — target machine only", "secret",
             {"devices": ["everland"],
              "detail": "Target machine only, backup first. This "
              "erases the disk you pick, so pick deliberately. "
              "Success: install finishes and offers restart."}),
            ("snackbar/cmmint/installer/first-run", "cmmint",
             "First run, then check it worked", "secret",
             {"devices": ["everland"],
              "detail": "Copy the command into Terminal in the "
              "unpacked capsule (use flat if you chose Flat). "
              "Success: hero wallpaper, Diamond and Popcorn ready.",
              "copyText": "bash INSTALL.sh --apply --theme-pack classic"}),
        ],
    },
    {
        # Fred deleted every GitHub SSH key on 25 Dec 2026, so each
        # device re-registers its existing public key (no new keys).
        # The step shows only on that device and clears only when
        # GitHub accepts the login. Public keys below were collected
        # No key material in git: each device serves its own
        # live public key locally when the step is shown.
        "id": "imac-github-ssh",
        "title": "GitHub SSH — this device",
        "workspace": "wizard", "category": "system",
        "requires": [
            ("snackbar/marksmith/github/imac-ssh-verified", "marksmith",
             "Re-register the agentdigital GitHub SSH key", "secret",
             {"devices": ["agentdigital"], "proof": "github-ssh",
              "detail": "Copy the public key below. In GitHub, add "
              "it as a new SSH key titled agentdigital github. "
              "Then tap Verify. Never paste a private key.",
              "linkLabel": "Open GitHub new SSH key",
              "link": "https://github.com/settings/ssh/new",
              "action": "verify-github-ssh",
              "actionLabel": "Verify GitHub SSH"}),
            ("snackbar/marksmith/github/dell-ssh-verified", "marksmith",
             "Re-register the everland GitHub SSH key", "secret",
             {"devices": ["everland"], "proof": "github-ssh",
              "detail": "Copy the public key below. In GitHub, add "
              "it as a new SSH key titled everland github. Then "
              "tap Verify. Never paste a private key.",
              "linkLabel": "Open GitHub new SSH key",
              "link": "https://github.com/settings/ssh/new",
              "action": "verify-github-ssh",
              "actionLabel": "Verify GitHub SSH"}),
            ("snackbar/marksmith/github/macbook-ssh-verified", "marksmith",
             "Re-register the wonderland GitHub SSH key", "secret",
             {"devices": ["wonderland"], "proof": "github-ssh",
              "detail": "Copy the public key below. In GitHub, add "
              "it as a new SSH key titled wonderland github. Then "
              "tap Verify. Never paste a private key.",
              "linkLabel": "Open GitHub new SSH key",
              "link": "https://github.com/settings/ssh/new",
              "action": "verify-github-ssh",
              "actionLabel": "Verify GitHub SSH"}),
        ],
    },
    {
        "id": "tailscale-ssh",
        "title": "Tailscale SSH — everland",
        "workspace": "wizard", "category": "system", "hosts": ["Linux"],
        "requires": [
            ("snackbar/marksmith/ssh/tailscale-ssh", "marksmith",
             "Turn on Tailscale SSH on everland", "secret",
             {"devices": ["everland"], "proof": "tailscale-ssh",
              "detail": "Copy the command into Terminal on "
              "everland, approve sudo if asked, then tap Verify. "
              "This lets the Macs log in over Tailscale.",
              "copyText": "sudo tailscale set --ssh",
              "action": "verify-tailscale-ssh",
              "actionLabel": "Verify Tailscale SSH"}),
        ],
    },
    {
        # Network routing per device (Fred, 2026-12-27): LAN-direct
        # tunnel at home, Tailscale fallback away. One click probes
        # both routes from this device; the step clears only when a
        # peer answers on one of them. Server > Network shows it live.
        "id": "network-routing",
        "title": "Network — LAN first, Tailscale away",
        "workspace": "wizard", "category": "system",
        "requires": [
            ("snackbar/marksmith/network/everland-routing-verified",
             "marksmith",
             "Prove everland reaches the other devices", "secret",
             {"devices": ["everland"],
              "detail": "One click probes the LAN tunnel and the "
              "Tailscale fallback from everland. It clears when a "
              "peer answers. See Server, Network tab.",
              "action": "verify-network-routing",
              "actionLabel": "Probe routes"}),
            ("snackbar/marksmith/network/agentdigital-routing-verified",
             "marksmith",
             "Prove agentdigital reaches the other devices", "secret",
             {"devices": ["agentdigital"],
              "detail": "One click probes the LAN tunnel and the "
              "Tailscale fallback from agentdigital. It clears when "
              "a peer answers. See Server, Network tab.",
              "action": "verify-network-routing",
              "actionLabel": "Probe routes"}),
            ("snackbar/marksmith/network/wonderland-routing-verified",
             "marksmith",
             "Prove wonderland reaches the other devices", "secret",
             {"devices": ["wonderland"],
              "detail": "One click probes the LAN tunnel and the "
              "Tailscale fallback from wonderland. Away from home, "
              "Tailscale alone clears it. See Server, Network tab.",
              "action": "verify-network-routing",
              "actionLabel": "Probe routes"}),
        ],
    },
    {
        # Per-device secrets: each device holds its own copies.
        "id": "home-network-secrets",
        "title": "Secrets on this device",
        "workspace": "wizard", "category": "system",
        "requires": [
            ("snackbar/ssh/wonderland/id-passphrase", "ssh",
             "Encrypt wonderland's SSH keys", "secret",
             {"devices": ["wonderland"],
              "keys": [".ssh/id_ed25519", ".ssh/github_ed25519"],
              "alsoNamespaces": ["snackbar/ssh/wonderland/github-passphrase"],
              "detail": "One click encrypts both SSH keys on "
              "wonderland. Passphrases go to SnackMachine and are "
              "never shown. Safe to redo.",
              "action": "encrypt-local-ssh-keys",
              "actionLabel": "Encrypt SSH keys"}),
            ("snackbar/ssh/agentdigital/id-passphrase", "ssh",
             "Encrypt agentdigital's SSH keys", "secret",
             {"devices": ["agentdigital"],
              "keys": [".ssh/id_ed25519", ".ssh/github_ed25519"],
              "alsoNamespaces": ["snackbar/ssh/agentdigital/github-passphrase"],
              "detail": "One click encrypts both SSH keys on "
              "agentdigital. Passphrases go to SnackMachine and are "
              "never shown. Safe to redo.",
              "action": "encrypt-local-ssh-keys",
              "actionLabel": "Encrypt SSH keys"}),
            ("snackbar/ssh/everland/id-passphrase", "ssh",
             "Encrypt everland's SSH keys", "secret",
             {"devices": ["everland"],
              "keys": [".ssh/id_rsa", ".ssh/github_ed25519",
                       ".ssh/everland_ed25519"],
              "alsoNamespaces": ["snackbar/ssh/everland/github-passphrase",
                                 "snackbar/ssh/everland/device-passphrase"],
              "detail": "One click encrypts every SSH key on "
              "everland, including the device login key, and wires "
              "the askpass helper and peer agent so git and mesh "
              "logins keep working. Passphrases go to SnackMachine and "
              "are never shown. Safe to redo.",
              "action": "encrypt-local-ssh-keys",
              "actionLabel": "Encrypt SSH keys"}),
            ("snackbar/marksmith/mcp/token", "marksmith",
             "Create this device's MCP token", "secret",
             {"devices": ["everland", "agentdigital", "wonderland"],
              "detail": "One click creates the token on this "
              "device and stores it in SnackMachine. It is never "
              "shown. Restart the MCP listener afterwards.",
              "action": "generate-mcp-token",
              "actionLabel": "Create MCP token"}),
            ("snackbar/marksmith/github/token", "marksmith",
             "Copy the GitHub token onto this device", "secret",
             {"devices": ["everland", "agentdigital", "wonderland"],
              "detail": "One click copies the token from this "
              "device's GitHub login into SnackMachine, never shown. "
              "No login here? Paste the token instead.",
              "linkLabel": "Open GitHub token settings",
              "link": "https://github.com/settings/tokens",
              "action": "store-github-token",
              "actionLabel": "Copy from GitHub login",
              "secretFallback": True}),
            ("snackbar/snackbar/bridge/token", "snackbar",
             "Add the SnackMachine bridge token here", "secret",
             {"devices": ["everland", "agentdigital", "wonderland"],
              "detail": "One click fetches it from agentdigital or "
              "wonderland, age-encrypted, straight into SnackMachine. "
              "No peer awake? Paste it here, not into chat.",
              "action": "peer-fetch-secret",
              "actionLabel": "Fetch from a peer",
              "secretFallback": True}),
        ],
    },
    {
        # Macs authorize once; everland reconciles the mesh itself,
        # so everland gets only the reconcile step.
        "id": "home-ssh-mesh",
        "title": "Home SSH — devices log in to each other",
        "workspace": "wizard", "category": "system",
        "requires": [
            ("snackbar/marksmith/ssh/home-authorized", "marksmith",
             "Let the other devices log in here", "secret",
             {"devices": ["wonderland", "agentdigital"],
              "detail": "One click. This Mac accepts the other "
              "devices' login keys. Private keys never leave "
              "their own machine. Safe to redo.",
              "action": "authorize-home-ssh",
              "actionLabel": "Allow home logins"}),
            ("snackbar/marksmith/ssh/home-mesh-verified", "marksmith",
             "Check every device can log in", "secret",
             {"devices": ["everland"],
              "detail": "One click. everland sets up its side and "
              "proves login to each Mac. The step clears only "
              "when those logins work.",
              "action": "reconcile-home-ssh",
              "actionLabel": "Check home logins"}),
            ("snackbar/marksmith/ssh/agentdigital-login-verified",
             "marksmith",
             "Check this Mac can log in to the other Mac", "secret",
             {"devices": ["wonderland", "agentdigital"],
              "detail": "One click. This Mac logs in to the other "
              "Mac to prove it works. Safe to redo.",
              "action": "verify-home-ssh",
              "actionLabel": "Check the login"}),
        ],
    },
    {
        "id": "grok-shell",
        "title": "Grok — sign in on wonderland",
        "workspace": "wizard", "category": "system", "hosts": ["Darwin"],
        "requires": [
            ("snackbar/marksmith/agent-shells/grok-ready", "marksmith",
             "Sign in to Grok", "secret",
             {"devices": ["wonderland"],
              "detail": "Copy the command into Terminal on "
              "wonderland and finish the browser sign-in. Then "
              "tap Verify.",
              "copyText": "grok login",
              "action": "verify-grok-ready",
              "actionLabel": "Verify Grok sign-in"}),
        ],
    },
]

def _registry_spaces() -> list[dict]:
    import tomllib
    path = Path.home() / "Code" / "FeedMaster" / "workspaces.toml"
    try:
        rows = tomllib.loads(path.read_text(encoding="utf-8")).get("workspace", [])
    except (OSError, tomllib.TOMLDecodeError):
        rows = []
    spaces = [r for r in rows if isinstance(r, dict)
              and r.get("kind", "social") == "social" and r.get("id")]
    return spaces or [
        {"id": slug, "display_name": name,
         "cloudflare": {"worker_url": url}}
        for slug, name, url in (
            ("fredporter", "Fred Porter",
             "https://usocial.fredporter.workers.dev"),
            ("fitzroysttheatre", "Fitzroy St Theatre",
             "https://usocial.fitzroysttheatre.workers.dev"),
            ("grindr-musical", "Grindr Musical", ""),
            ("baby-shark", "Baby Shark", ""))]


def cogsend_stories() -> list[dict]:
    """One Setup Story per registry space, pending included."""
    stories = []
    for row in _registry_spaces():
        slug = str(row["id"])
        cf = row.get("cloudflare") or {}
        live = bool(cf.get("worker_url"))
        requires = [
            (f"snackbar/feedmachine/{slug}/cloudflare-api-token",
             "feedmachine", "Add the Cloudflare account API token",
             "secret",
             {"devices": ["everland"],
              "detail": "Wizard Cloudflare step: template link creates "
              "a scoped account token (Workers Scripts/D1/R2 Edit, "
              "Account Settings Read, set expiry); paste it here, "
              "then Verify in the wizard. Never wrangler login."}),
            (f"snackbar/feedmachine/{slug}/app-encryption-key",
             "feedmachine",
             "Move the encryption key into SnackMachine" if live
             else "Generate/store the app encryption key",
             "migrate-encryption-key" if live else "secret",
             {"devices": ["everland"],
              "detail": "Never rotate a live key (reconnects every "
              "account). New space: wizard generates and stores it."}),
            (f"snackbar/feedmachine/{slug}/api-token",
             "feedmachine", "Add the CogSend API key", "cogsend-api-key",
             {"devices": ["everland"],
              "detail": "After deploy (Fred tap): CogSend Settings, "
              "API & MCP, Read + write key, paste here. Shown once; "
              "the key cannot connect social accounts."}),
        ]
        if not live:
            requires += [
                (f"snackbar/feedmachine/{slug}/setup/cloudflare-account",
                 "feedmachine", "Choose the Cloudflare account for this space",
                 "secret",
                 {"devices": ["everland"], "choices": [
                     {"value": "DONE", "label": "Account chosen — mark done"}],
                  "detail": "One Cloudflare account per space. Then "
                  "provision dry-run in the wizard; deploy only on "
                  "your explicit tap (Mac proxy blocks deploy)."}),
                (f"snackbar/feedmachine/{slug}/setup/social-connect",
                 "feedmachine", "Register platform apps and connect accounts",
                 "secret",
                 {"devices": ["everland"], "choices": [
                     {"value": "DONE", "label": "Connected — mark done"}],
                  "detail": "One Meta app (Facebook/Instagram/Threads "
                  "separate connections), LinkedIn (+ Community "
                  "Management app for Pages), X with credits. Exact "
                  "redirect URIs and checklist in the wizard / "
                  "docs/COGSEND-SETUP.md. TikTok manual."}),
                (f"snackbar/feedmachine/{slug}/setup/feed-toggle",
                 "feedmachine", "Decide publish-to-feed for this space",
                 "secret",
                 {"devices": ["everland"], "choices": [
                     {"value": "DONE", "label": "Decided — mark done"}],
                  "detail": "Preview RSS/JSON in the wizard. Drafts "
                  "excluded; only approved/published, carousel max 12. "
                  "Toggle stays off until you turn it on."}),
            ]
        stories.append({
            "id": f"feedmachine-{slug}",
            "title": f"FeedMaster — {row.get('display_name') or slug} Space",
            "workspace": slug, "category": "user", "hosts": ["Linux"],
            "requires": requires})
    return stories


def all_stories() -> list[dict]:
    return cogsend_stories() + STORIES



def _marker(namespace: str) -> str:
    """Rotated-marker namespace: presence proves rotation, not an old copy."""
    return namespace + "/rotated-2026-12-24"


# In-page decision steps accept only these exact entries.
STEP_VALUES = {
    "snackbar/wp-operations/github-oauth/decision": {"DELETED", "NONE-FOUND"},
    "snackbar/marksmith/agent-shells/grok-ready": {"DONE"},
    "snackbar/marksmith/security/ecosystem-decision": {"RETIRE", "PURGE"},
    "snackbar/marksmith/security/macbook-reaudit": {"DONE"},
    # Samba story markers: DONE only, the password itself is never entered.
    "snackbar/homenook/samba/wizard-password-set": {"DONE"},
    "snackbar/homenook/samba/share-verified": {"DONE"},
    "snackbar/homenook/samba/finder-connected": {"DONE"},
    "snackbar/marksmith/github/dell-ssh-verified": {"DONE"},
    "snackbar/marksmith/github/macbook-ssh-verified": {"DONE"},
    "snackbar/marksmith/ssh/agentdigital-login-authorized": {"DONE"},
    "snackbar/marksmith/ssh/agentdigital-login-verified": {"DONE"},
    "snackbar/marksmith/ssh/home-authorized": {"DONE"},
    "snackbar/marksmith/ssh/home-mesh-verified": {"DONE"},
    "snackbar/marksmith/ssh/tailscale-ssh": {"DONE"},
    # Photos Takeout markers: DONE only.
    "snackbar/homenook/photos-takeout/export-created": {"DONE"},
    "snackbar/homenook/photos-takeout/export-on-dell": {"DONE"},
    "snackbar/homenook/photos-takeout/tranche-deleted": {"DONE"},

    # Linux desktop markers: DONE only.
    "snackbar/linux-desktop/steam-connected": {"DONE"},
    "snackbar/linux-desktop/betterbird-accounts": {"DONE"},
    "snackbar/linux-desktop/thunderbird-accounts": {"DONE"},
    "snackbar/linux-desktop/browser-default": {"DONE"},
    "snackbar/linux-desktop/office-media": {"DONE"},
    # CmMint installer hero markers: DONE, theme pack exact choice.
    "snackbar/cmmint/installer/boot-hero": {"DONE"},
    "snackbar/cmmint/installer/try-desktop": {"DONE"},
    "snackbar/cmmint/installer/theme-pack": {"CLASSIC", "FLAT"},
    "snackbar/cmmint/installer/install-target": {"DONE"},
    "snackbar/cmmint/installer/first-run": {"DONE"},
}


def _legacy_encryption_key(ws):
    return f"snackbar/marksmith/env/usocial-{ws}-app-encryption-key"


def _canonical_encryption_key(ws):
    return f"snackbar/feedmachine/{ws}/app-encryption-key"


def _cogsend_api_key(ws):
    return f"snackbar/feedmachine/{ws}/api-token"


LEGACY_ENCRYPTION_KEY = _legacy_encryption_key("fitzroysttheatre")
CANONICAL_ENCRYPTION_KEY = _canonical_encryption_key("fitzroysttheatre")
COGSEND_API_KEY = _cogsend_api_key("fitzroysttheatre")
FEEDMACHINE_MIGRATED_MARKER = "snackbar/feedmachine/migrated-to-dell-mint"


def _secrets():
    from snackbar import secrets
    return secrets


_LEGACY_STEP_NAMESPACES = {
    "snackbar/linux-desktop/betterbird-accounts":
        "snackbar/linux-desktop/thunderbird-accounts",
    # Land rename 2026-12-25: existing passphrases under the old host
    # names count as complete; never orphan/rotate them for a rename.
    "snackbar/ssh/agentdigital/id-passphrase":
        "snackbar/ssh/freddy-imac/id-passphrase",
    "snackbar/ssh/agentdigital/github-passphrase":
        "snackbar/ssh/freddy-imac/github-passphrase",
    "snackbar/ssh/wonderland/id-passphrase":
        "snackbar/ssh/macbook/id-passphrase",
    "snackbar/ssh/wonderland/github-passphrase":
        "snackbar/ssh/macbook/github-passphrase",
    "snackbar/ssh/everland/id-passphrase":
        "snackbar/ssh/dell-mint/id-passphrase",
    "snackbar/ssh/everland/github-passphrase":
        "snackbar/ssh/dell-mint/github-passphrase",
}


def _present(namespace: str, client: str) -> bool:
    """Metadata only via SnackMachine broker: age store on Linux, Keychain on macOS."""
    try:
        if _secrets().exists(namespace, client):
            return True
        legacy = _LEGACY_STEP_NAMESPACES.get(namespace)
        return bool(legacy and _secrets().exists(legacy, client))
    except Exception:
        return False


def _ssh_private_unencrypted(path: Path) -> bool:
    """True when the live key is not proven encrypted.

    Empty-passphrase unlock is unencrypted. An incorrect-passphrase
    failure means the key is locked. Permission or read failures keep
    the encrypt step outstanding instead of treating the key as done.
    """
    try:
        result = subprocess.run(
            ["ssh-keygen", "-y", "-P", "", "-f", str(path)],
            capture_output=True, text=True, timeout=15)
    except Exception:
        return True
    if result.returncode == 0:
        return True
    detail = f"{result.stdout}\n{result.stderr}".lower()
    return "incorrect passphrase" not in detail


def _local_ssh_key_for_step(key_rel: str) -> Path | None:
    key_path = Path.home() / key_rel
    if key_path.is_file():
        return key_path
    if key_rel.endswith(("id_ed25519", "id_rsa")):
        ssh_dir = Path.home() / ".ssh"
        for name in ("id_ed25519", "id_rsa"):
            candidate = ssh_dir / name
            if candidate.is_file():
                return candidate
    return None


# --- Synced setup markers (Fred, 2026-12-25) -------------------------
# Decision and rotation-completion markers are estate facts, not
# device facts: clearing one on the MacBook must not leave the same
# step nagging on the iMac. Markers only ever sync — step namespace,
# canonical decision value (or "rotated"), host, timestamp, evidence
# type. Secret values never leave the host that received them.
# One home, mirrors: each host keeps a register mirror at
# ~/.udos/runtime/setup-markers.json; peers reconcile over the
# tailnet MarkSmith API (Tailscale Serve :8443, the existing estate
# transport). Pull on Setup fetch (throttled) and on demand, push
# best-effort when a shared step clears in-page; an offline host
# catches up on its next sync. Conflict rule: latest timestamp
# wins, superseded records kept in history; a record with no
# timestamp (pre-sync backfill) never beats a timestamped one.
# Device-bound steps stay per-device and never sync: MacBook
# re-audit (scans that Mac), iMac GitHub SSH (that key), PublishSmith
# password and CogSend keys (the secret itself), Samba/Photos/
# CmMint/Linux-desktop DONE markers (that host's state), Collections.
SHARED_MARKER_STEPS = {
    req[0]: {"story": story["id"], "client": req[1],
             "kind": "rotation" if req[3] == "rotate-secret" else "decision",
             "values": {"rotated"} if req[3] == "rotate-secret"
             else STEP_VALUES.get(req[0], set())}
    for story in all_stories() if story["id"] == "exposed-keys-rotation"
    for req in story["requires"]
    if req[0] != "snackbar/marksmith/security/macbook-reaudit"
}
# Canonical device names everywhere; legacy host ids from older
# builds are accepted on import and normalised to the device.
DEVICES = ("everland", "agentdigital", "wonderland")
LEGACY_HOST_DEVICE = {
    "macbook": "wonderland", "wonderland.local": "wonderland",
    "freddy-imac": "agentdigital", "agentdigital.local": "agentdigital",
    "dell-mint": "everland", "linux": "everland",
}


def device_for_host(host: str) -> str:
    host = str(host or "").strip().lower()
    if host in DEVICES:
        return host
    return LEGACY_HOST_DEVICE.get(host, host or "unknown")


def _live_product_device() -> str:
    """wonderland, agentdigital, or everland for this process."""
    if platform.system() == "Linux":
        return "everland"
    node = re.sub(r"[^a-z0-9]", "", platform.node().lower())
    if node.startswith(("freddyimac", "agentdigital")) or "imac" in node:
        return "agentdigital"
    return "wonderland"


def _host_id() -> str:
    node = re.sub(r"[^a-z0-9]", "", platform.node().lower())
    if node.startswith("freddyimac"):
        return "freddy-imac"
    if node.startswith("macbook"):
        return "macbook"
    if node.startswith(("dell", "linux")):
        return "dell-mint"
    return platform.node().lower() or "unknown"


def _register_path() -> Path:
    override = os.environ.get("MARKSMITH_SETUP_MARKERS")
    if override:
        return Path(override).expanduser()
    return Path.home() / "Code" / ".udos" / "runtime" / "setup-markers.json"


def _read_register() -> dict:
    try:
        data = json.loads(_register_path().read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("markers"), dict):
            data.setdefault("history", [])
            return data
    except Exception:
        pass
    return {"schema": 1, "markers": {}, "history": []}


def _write_register(register: dict) -> None:
    path = _register_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = tempfile.NamedTemporaryFile(
        "w", dir=path.parent, delete=False, encoding="utf-8")
    try:
        handle.write(json.dumps(register, indent=1, sort_keys=True) + "\n")
        handle.close()
        os.chmod(handle.name, 0o600)
        os.replace(handle.name, path)
    except Exception:
        try:
            os.unlink(handle.name)
        except OSError:
            pass
        raise


def _valid_marker(record) -> dict | None:
    """Allowlist gate: shared steps only, canonical values only."""
    if not isinstance(record, dict):
        return None
    namespace = str(record.get("namespace") or "")
    spec = SHARED_MARKER_STEPS.get(namespace)
    if spec is None:
        return None
    value = str(record.get("value") or "")
    if value not in spec["values"]:
        return None
    ts = record.get("ts")
    if ts is not None:
        try:
            datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
        except ValueError:
            return None
        ts = str(ts)
    host = str(record.get("host") or record.get("device")
               or "unknown")[:64]
    return {"namespace": namespace, "story": spec["story"],
            "kind": spec["kind"], "value": value,
            "host": host, "device": device_for_host(host),
            "ts": ts,
            "evidence": str(record.get("evidence") or "peer-sync")[:64]}


def _marker_ts(record: dict) -> datetime:
    if not record.get("ts"):
        return datetime.min.replace(tzinfo=UTC)
    stamp = datetime.fromisoformat(str(record["ts"]).replace("Z", "+00:00"))
    return stamp if stamp.tzinfo else stamp.replace(tzinfo=UTC)


def _apply_marker_locally(record: dict) -> bool:
    """Mirror a winning marker into the local Secret Store (marker only)."""
    spec = SHARED_MARKER_STEPS[record["namespace"]]
    target = (_marker(record["namespace"]) if spec["kind"] == "rotation"
              else record["namespace"])
    try:
        _store_verified(target, spec["client"], record["value"])
        return True
    except Exception:
        return False


def merge_markers(records) -> dict:
    """Merge peer/local marker records; latest wins, history kept."""
    register = _read_register()
    applied, conflicts, rejected = [], [], 0
    for raw in records or []:
        record = _valid_marker(raw)
        if record is None:
            rejected += 1
            continue
        current = register["markers"].get(record["namespace"])
        if current == record:
            continue
        if current is None or _marker_ts(record) > _marker_ts(current):
            if current is not None and current["value"] != record["value"]:
                conflicts.append({"namespace": record["namespace"],
                                  "kept": record["value"],
                                  "superseded": current["value"]})
                register["history"].append(current)
            register["markers"][record["namespace"]] = record
            record = dict(record)
            record["storedLocally"] = _apply_marker_locally(record)
            applied.append(record)
        elif current["value"] != record["value"]:
            # Older conflicting decision: history only, never applied.
            if record not in register["history"]:
                register["history"].append(record)
            conflicts.append({"namespace": record["namespace"],
                              "kept": current["value"],
                              "superseded": record["value"]})
    if applied or conflicts:
        _write_register(register)
    return {"applied": applied, "conflicts": conflicts,
            "rejected": rejected}


def local_markers() -> list[dict]:
    """Shared markers evidenced on this host; backfills the register.

    Presence in the local store is evidence; decision values are read
    back only to name the canonical choice (never a secret), rotation
    markers export as the literal "rotated".
    """
    register = _read_register()
    out, changed = [], False
    for namespace, spec in SHARED_MARKER_STEPS.items():
        target = (_marker(namespace) if spec["kind"] == "rotation"
                  else namespace)
        if not _present(target, spec["client"]):
            if namespace in register["markers"]:
                out.append(register["markers"][namespace])
            continue
        known = register["markers"].get(namespace)
        if known is not None:
            out.append(known)
            continue
        value = "rotated"
        if spec["kind"] == "decision":
            try:
                value = str(_secrets().use(namespace, spec["client"]))
            except Exception:
                continue  # fail closed: unreadable decision, no export
            if value not in spec["values"]:
                continue
        record = {"namespace": namespace, "story": spec["story"],
                  "kind": spec["kind"], "value": value,
                  "host": _host_id(), "ts": None,
                  "evidence": "local-store-backfill"}
        register["markers"][namespace] = record
        changed = True
        out.append(record)
    if changed:
        _write_register(register)
    return out


def record_local_marker(namespace: str, value: str) -> dict | None:
    """Record a shared step cleared in-page here, with a real timestamp."""
    record = _valid_marker({
        "namespace": namespace, "value": value, "host": _host_id(),
        "ts": datetime.now(UTC).isoformat(), "evidence": "in-page"})
    if record is None:
        return None
    merge_markers([record])
    return record


def catalogue_fingerprint() -> str:
    """Fingerprint of the story template in code (not of any state).

    Peers compare fingerprints over the tailnet: same fingerprint,
    same setup list. A mismatch means that device runs an older
    template; its steps still work, but alignment is flagged.
    """
    template = []
    for story in all_stories():
        steps = []
        for req in story["requires"]:
            meta = req[4] if len(req) > 4 else {}
            steps.append([req[0], req[2], req[3],
                          sorted(meta.get("devices") or [])])
        template.append([story["id"], story["title"],
                         story.get("category"), steps])
    blob = json.dumps(template, sort_keys=True).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()[:12]


def device_state(items: list[dict] | None = None) -> dict:
    """This device's setup state for peers: counts and labels only.

    Transported locally over the tailnet, stored locally by peers,
    never in git. No secret values, no namespaces with values, no
    key material: story titles and outstanding step labels only.
    """
    items = outstanding() if items is None else items
    return {
        "device": _live_product_device(),
        "catalogue": catalogue_fingerprint(),
        "stories": len(items),
        "steps": sum(len(i["missingSteps"]) for i in items),
        "parked": parked_stories(),
        "outstanding": [{"id": i["id"], "title": i["title"],
                         "steps": list(i["missingSteps"])}
                        for i in items],
    }


def _peers_path() -> Path:
    override = os.environ.get("MARKSMITH_SETUP_PEERS")
    if override:
        return Path(override).expanduser()
    return Path.home() / "Code" / ".udos" / "runtime" / "setup-peers.json"


def _read_peers() -> dict:
    try:
        data = json.loads(_peers_path().read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("peers"), dict):
            return data
    except Exception:
        pass
    return {"schema": 1, "peers": {}}


def record_peer_state(state) -> dict | None:
    """Store one peer's state snapshot locally; allowlisted fields only."""
    if not isinstance(state, dict):
        return None
    device = device_for_host(str(state.get("device")
                                 or state.get("host") or ""))
    if device not in DEVICES or device == _live_product_device():
        return None
    try:
        steps = int(state.get("steps"))
        stories = int(state.get("stories"))
    except (TypeError, ValueError):
        return None
    snapshot = {
        "device": device,
        "catalogue": str(state.get("catalogue") or "")[:32],
        "stories": stories, "steps": steps,
        "outstanding": [
            {"id": str(row.get("id") or "")[:64],
             "title": str(row.get("title") or "")[:120],
             "steps": [str(label)[:120]
                       for label in (row.get("steps") or [])[:20]]}
            for row in (state.get("outstanding") or [])[:20]
            if isinstance(row, dict)],
        "syncedAt": datetime.now(UTC).isoformat(),
    }
    data = _read_peers()
    data["peers"][device] = snapshot
    path = _peers_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = tempfile.NamedTemporaryFile(
        "w", dir=path.parent, delete=False, encoding="utf-8")
    try:
        handle.write(json.dumps(data, indent=1, sort_keys=True) + "\n")
        handle.close()
        os.chmod(handle.name, 0o600)
        os.replace(handle.name, path)
    except Exception:
        try:
            os.unlink(handle.name)
        except OSError:
            pass
        raise
    return snapshot


def peer_summaries() -> list[dict]:
    """Last locally-synced state of the other devices, alignment flagged."""
    mine = catalogue_fingerprint()
    out = []
    peers = _read_peers()["peers"]
    for device in DEVICES:
        if device == _live_product_device():
            continue
        snap = peers.get(device)
        if not snap:
            out.append({"device": device, "known": False})
            continue
        out.append({
            "device": device, "known": True,
            "stories": snap.get("stories"), "steps": snap.get("steps"),
            "catalogue": snap.get("catalogue"),
            "aligned": snap.get("catalogue") == mine,
            "syncedAt": snap.get("syncedAt"),
            "outstanding": snap.get("outstanding") or [],
        })
    return out


def marker_peers() -> list[str]:
    override = os.environ.get("MARKSMITH_MARKER_PEERS", "").strip()
    if override:
        return [p.strip().rstrip("/") for p in override.split(",")
                if p.strip()]
    return [f"https://{device}.tailc7bdeb.ts.net:8443"
            for device in DEVICES if device != _live_product_device()]


def _fetch_peer(base: str) -> dict:
    """One local tailnet pull: shared markers + device state summary."""
    request = urllib.request.Request(
        base + "/api/setup-stories/markers",
        headers={"Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=5) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if not isinstance(payload.get("markers"), list):
        raise ValueError("peer returned no marker list")
    if not payload.get("state"):
        # Older build: no state in the sync payload. Read its setup
        # counts locally so drift is visible before it updates;
        # catalogue stays empty, so alignment reads as older list.
        try:
            request = urllib.request.Request(
                base + "/api/setup-stories",
                headers={"Accept": "application/json"})
            with urllib.request.urlopen(request, timeout=5) as response:
                setup = json.loads(response.read().decode("utf-8"))
            host = urllib.parse.urlparse(base).hostname or ""
            payload["state"] = {
                "device": setup.get("device") or host.split(".")[0],
                "catalogue": setup.get("catalogue") or "",
                "stories": setup.get("count"),
                "steps": setup.get("stepCount"),
                "outstanding": [
                    {"id": row.get("id"), "title": row.get("title"),
                     "steps": row.get("missingSteps") or []}
                    for row in setup.get("outstanding") or []],
            }
        except Exception:
            pass  # markers already pulled; state catches up later
    return payload


def _fetch_peer_markers(base: str) -> list[dict]:
    return _fetch_peer(base)["markers"]


def sync_markers(fetch=None) -> dict:
    """Pull markers + state from every peer over the local tailnet.

    Nothing here travels via git: shared markers and per-device
    state summaries move device-to-device and are stored locally.
    Offline peers queue silently and catch up on their next sync.
    A fetch returning a bare marker list (older builds, tests) is
    still accepted; state is recorded when the peer sends it.
    """
    fetch = fetch or _fetch_peer
    peers, applied, conflicts = {}, [], []
    for base in marker_peers():
        try:
            payload = fetch(base)
            if isinstance(payload, dict):
                markers = payload.get("markers") or []
                state = payload.get("state")
                if not state and payload.get("device"):
                    state = payload
            else:
                markers, state = payload, None
            result = merge_markers(markers)
            snapshot = record_peer_state(state) if state else None
            peers[base] = {"ok": True, "applied": len(result["applied"]),
                           "rejected": result["rejected"],
                           "device": (snapshot or {}).get("device"),
                           "aligned": bool(snapshot) and
                           snapshot.get("catalogue")
                           == catalogue_fingerprint()}
            applied += result["applied"]
            conflicts += result["conflicts"]
        except Exception as exc:  # offline host catches up next sync
            peers[base] = {"ok": False, "error": type(exc).__name__}
    return {"ok": True, "host": _host_id(),
            "device": _live_product_device(),
            "catalogue": catalogue_fingerprint(),
            "peers": peers, "peerState": peer_summaries(),
            "applied": applied, "conflicts": conflicts,
            "markers": local_markers()}


def push_marker(record: dict) -> None:
    """Best-effort push of one freshly cleared marker to online peers."""
    body = json.dumps({"markers": [record]}).encode("utf-8")
    for base in marker_peers():
        try:
            request = urllib.request.Request(
                base + "/api/setup-stories/markers/import", data=body,
                headers={"Content-Type": "application/json"}, method="POST")
            urllib.request.urlopen(request, timeout=5).read()
        except Exception:
            pass  # peer pulls on its next sync instead


SETUP_STEP_CLI = 'python3 "$HOME/Code/MarkSmith/scripts/setup_step.py"'


def _step_key(step: dict) -> str:
    return str(step.get("namespace") or step.get("kind") or "")


def setup_step_command(story_id: str, step: dict) -> str:
    """Local Terminal command for one outstanding step. Never a secret."""
    key = _step_key(step)
    return f"{SETUP_STEP_CLI} {story_id} {key}".strip()


def _github_identity_pubkey_path() -> Path:
    """Public key for the github.com IdentityFile in ~/.ssh/config.

    wonderland's github.com key is wonderland_ed25519, not
    github_ed25519 (that one is WPMU DEV), so the config wins.
    Falls back to github_ed25519.pub. Never a private key path
    beyond appending .pub to the configured identity name.
    """
    fallback = Path.home() / ".ssh" / "github_ed25519.pub"
    try:
        lines = (Path.home() / ".ssh" / "config").read_text(
            encoding="utf-8", errors="ignore").splitlines()
    except OSError:
        return fallback
    in_github = False
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(None, 1)
        key = parts[0].lower()
        value = parts[1].strip() if len(parts) > 1 else ""
        if key == "host":
            in_github = "github.com" in value.split()
        elif in_github and key == "identityfile" and value:
            if value == "~" or value.startswith("~/"):
                identity = Path.home() / value[2:]
            else:
                identity = Path(value)
            if not identity.is_absolute():
                identity = Path.home() / identity
            return Path(str(identity) + ".pub")
    return fallback


def _local_github_pubkey() -> str:
    """This host's GitHub public key, or empty. Never a private key."""
    for path in (_github_identity_pubkey_path(),
                 Path.home() / ".ssh" / "github_ed25519.pub"):
        try:
            text = path.read_text(encoding="utf-8").strip()
        except OSError:
            continue
        if text.startswith(("ssh-ed25519 ", "ssh-rsa ",
                            "ecdsa-sha2-nistp256 ")):
            return text
    return ""


def step_mode(step: dict) -> str:
    """How Fred does this step: one-click, paste, or manual.

    Exactly one way per step. A Terminal command block appears only
    for manual steps (copyText); one-click and paste steps happen
    in the page and show no command.
    """
    if step.get("action") or step.get("choices"):
        return "one-click"
    if step.get("doneOnly"):
        return "manual"
    if step.get("kind") in ("migrate-encryption-key",) or str(
            step.get("kind", "")).startswith("collections-"):
        return "one-click"
    if step.get("copyText"):
        return "manual"
    return "paste"


def decorate_setup_step(story_id: str, step: dict) -> dict:
    """Label the step with its device and its one way to do it."""
    out = dict(step)
    namespace = str(out.get("namespace") or "")
    allowed = STEP_VALUES.get(namespace) or set()
    if allowed and not out.get("choices") and not out.get("action"):
        if allowed == {"DONE"}:
            out["doneOnly"] = True
            out.setdefault("actionLabel", "Mark done")
        elif len(allowed) > 1:
            out["choices"] = [
                {"value": value, "label": value}
                for value in sorted(allowed)
            ]
    # A single DONE choice is just Mark done, not a choice list.
    choices = out.get("choices") or []
    if len(choices) == 1 and choices[0].get("value") == "DONE" \
            and not out.get("action"):
        out["doneOnly"] = True
        out["actionLabel"] = choices[0].get("label") or "Mark done"
        out.pop("choices", None)
    if out.get("proof") == "github-ssh":
        # Live local public key wins over the embedded collected
        # copy, so a future key rotation never serves a stale key.
        pubkey = _local_github_pubkey()
        if pubkey:
            out["copyText"] = pubkey
    out.setdefault("devices", [_live_product_device()])
    out["device"] = _live_product_device()
    out["mode"] = step_mode(out)
    # Manual steps carry their exact command as copyText. The old
    # every-step setup_step.py block is gone from the page; the CLI
    # itself still works for anyone who wants it.
    out.pop("command", None)
    return out


def _story_parked(story: dict) -> bool:
    until = str(story.get("parkedUntil") or "").strip()
    if not until:
        return False
    today = datetime.now(UTC).date().isoformat()
    return today < until


def parked_stories() -> list[dict]:
    """Parked stories for this device: named, not counted, not nagging."""
    out = []
    for story in all_stories():
        if not _story_parked(story) or story.get("later"):
            continue
        if story.get("hosts") and platform.system() not in story["hosts"]:
            continue
        local = _live_product_device()
        steps = [req for req in story["requires"]
                 if not (req[4].get("devices") if len(req) > 4 else None)
                 or local in req[4]["devices"]]
        if steps:
            out.append({"id": story["id"], "title": story["title"],
                        "category": story.get("category"),
                        "parkedUntil": story.get("parkedUntil"),
                        "parkedNote": story.get("parkedNote"),
                        "stepCount": len(steps)})
    return out


def outstanding() -> list[dict]:
    out = []
    for story in all_stories():
        if story.get("later") or _story_parked(story):
            continue
        if story.get("hosts") and platform.system() not in story["hosts"]:
            continue
        # Device-specific stories (e.g. iMac SSH key) only nag on
        # that device, never on the MacBook badge.
        wanted = story.get("device")
        if wanted:
            prefixes = wanted if isinstance(wanted, tuple) else (wanted,)
            node = re.sub(r"[^a-z0-9]", "", platform.node().lower())
            if not node.startswith(prefixes):
                continue
        synced = _read_register()["markers"]
        local_device = _live_product_device()
        steps = []
        for req in story["requires"]:
            ns, client, label, kind = req[:4]
            meta = req[4] if len(req) > 4 else {}
            wanted = meta.get("devices")
            if wanted and local_device not in wanted:
                continue
            key_rels = meta.get("keys") or (
                [meta["key"]] if meta.get("key") else [])
            key_paths = [path for rel in key_rels
                         if (path := _local_ssh_key_for_step(rel))]
            if key_rels and not key_paths:
                continue
            # Shared decision/rotation markers cleared on any host
            # clear here too; device-bound steps need local presence.
            # A legacy Thunderbird DONE marker still clears Betterbird.
            # Home-network secrets stay outstanding until THIS device's
            # Secret Store holds the value. A peer rotation marker is
            # not a local secret.
            if story["id"] == "home-network-secrets":
                missing_secret = not _present(ns, client)
            else:
                missing_secret = ns not in synced \
                        and _LEGACY_STEP_NAMESPACES.get(ns) not in synced \
                        and not _present(
                        _marker(ns) if kind == "rotate-secret" else ns, client)
            also = meta.get("alsoNamespaces") or []
            # A passphrase namespace is only required for a key that
            # exists on this device: agentdigital has no separate
            # github_ed25519 (GitHub uses id_ed25519), so demanding
            # github-passphrase made its encrypt step unclearable —
            # the action encrypts existing keys only, idempotently.
            def _also_key_exists(ns2):
                names = {path.name for path in key_paths}
                if "github-passphrase" in ns2:
                    return "github_ed25519" in names
                if "device-passphrase" in ns2:
                    return any(name.endswith("_ed25519")
                               and name not in ("id_ed25519",
                                                "github_ed25519")
                               for name in names)
                return True
            also = [ns2 for ns2 in also if _also_key_exists(ns2)]
            if also and any(not _present(ns2, client) for ns2 in also):
                missing_secret = True
            unencrypted = any(_ssh_private_unencrypted(path)
                              for path in key_paths)
            proof = meta.get("proof")
            live_unproven = (
                (proof == "github-ssh" and not _github_ssh_ok())
                or (proof == "tailscale-ssh" and not _tailscale_ssh_on())
            )
            if proof:
                outstanding_step = live_unproven
            else:
                outstanding_step = missing_secret or unencrypted
            if outstanding_step:
                steps.append(decorate_setup_step(
                    story["id"],
                    {"label": label, "kind": kind, "namespace": ns, **meta}))
        if steps:
            entry = {k: story[k] for k in ("id", "title", "workspace",
                                           "category")}
            for meta in ("parkedUntil", "parkedNote"):
                if story.get(meta):
                    entry[meta] = story[meta]
            out.append(entry
                       | {"missingSteps": [s["label"] for s in steps],
                          "steps": steps})
    if platform.system() == "Darwin":
        collections = collections_story()
        if collections:
            out.append(collections)
        # MacBook holds FeedMaster secret copies until migration to
        # Dell; never ask for local FeedMaster secrets here. The
        # step clears on a migrated marker, not on key absence: the
        # migration keeps MacBook originals, so presence alone made
        # this step unclearable.
        if _present(_cogsend_api_key("fitzroysttheatre"), "feedmachine") \
                and not _present(FEEDMACHINE_MIGRATED_MARKER, "feedmachine"):
            label = "Migrate FeedMaster secrets to dell-mint"
            out.append({"id": "feedmachine-on-dell-mint",
                        "title": "FeedMaster — hosted on everland",
                        "workspace": "fitzroysttheatre",
                        "category": "system",
                        "missingSteps": [label],
                        "steps": [decorate_setup_step(
                                   "feedmachine-on-dell-mint",
                                   {"label": label, "kind": "host-action",
                                    "namespace": "",
                                    "action": "feedmachine-migrate-to-dell",
                                    "actionLabel": "Move secrets to everland",
                                    "detail": "One click copies the "
                                    "FeedMaster secrets from this Mac to "
                                    "everland, checked by hash. Originals "
                                    "stay here. Safe to redo."})]})
    return out


# --- Collections Setup Story: disposable FST pilot -------------------
# Outstanding while the fst binder collection is disabled in SnackMachine
# collections.toml. Each step is verified live against the Apple app
# (container + pilot item) only when Fred clicks Verify in the page;
# the badge/outstanding read stays a cheap file check, no JXA.
COLLECTIONS_STEPS = [
    ("Create the FST Reminders list", "collections-reminders"),
    ("Create the FST Contacts group", "collections-contacts"),
    ("Create the FST Notes folder", "collections-notes"),
    ("Enable the FST collection", "collections-enable"),
]
COLLECTIONS_APPS = {
    "collections-reminders": "Reminders",
    "collections-contacts": "Contacts",
    "collections-notes": "Notes",
}


def _fst_collection() -> dict:
    from app.services.device_sync_points import read_collections
    row = next((r for r in read_collections() if r["slug"] == "fst"), None)
    return row or {"slug": "fst", "reminders_list": "FST",
                   "contacts_group": "FST", "notes_folder": "FST",
                   "enabled": False}


def _verified_path() -> Path:
    override = os.environ.get("SNACKBAR_COLLECTIONS_VERIFIED")
    if override:
        return Path(override).expanduser()
    return (Path.home() / "Code" / ".udos" / "runtime"
            / "collections-verified.json")


def _verified_kinds() -> set:
    try:
        data = json.loads(_verified_path().read_text(encoding="utf-8"))
        return {k for k in data.get("verified", []) if k in _VERIFY_SCRIPTS}
    except Exception:
        return set()


def _record_verified(kind: str, verified: bool) -> None:
    kinds = _verified_kinds()
    if verified:
        kinds.add(kind)
    else:
        kinds.discard(kind)
    path = _verified_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"verified": sorted(kinds)}) + "\n",
                    encoding="utf-8")


def collections_story() -> dict | None:
    if _fst_collection()["enabled"]:
        return None
    done = _verified_kinds()
    steps = [decorate_setup_step(
                "collections-fst",
                {"label": label, "kind": kind, "namespace": ""})
             for label, kind in COLLECTIONS_STEPS if kind not in done]
    return {"id": "collections-fst",
            "title": "FST lists — Reminders, Contacts, Notes",
            "workspace": "fitzroysttheatre", "category": "vault",
            "missingSteps": [s["label"] for s in steps], "steps": steps}


def _jxa(script: str, timeout: int = 30) -> dict:
    if platform.system() != "Darwin":
        raise RuntimeError("Apple collections require macOS")
    handle = tempfile.NamedTemporaryFile(
        "w", suffix=".js", delete=False, encoding="utf-8")
    try:
        handle.write(script)
        handle.close()
        result = subprocess.run(
            ["osascript", "-l", "JavaScript", handle.name],
            capture_output=True, text=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(
            "Apple app did not answer in time; check the Automation "
            "permission prompt, then Verify again") from exc
    finally:
        os.unlink(handle.name)
    if result.returncode:
        raise RuntimeError(
            "Apple Automation permission is required, or the app is "
            "unavailable")
    return json.loads(result.stdout or "{}")


_VERIFY_SCRIPTS = {
    "collections-reminders": """
const a=Application("Reminders"); let found=null;
for(const l of a.lists()){ if(String(l.name())==="FST") found=l; }
let pilot=0; if(found){ for(const r of found.reminders()){
  if(String(r.name()).includes("K04 pilot")) pilot++; } }
JSON.stringify({container:Boolean(found), pilot:pilot,
  detail:found?("FST list found, "+pilot+" pilot reminder(s)"):"No FST list yet"});
""",
    "collections-contacts": """
const a=Application("Contacts"); let found=null;
for(const g of a.groups()){ if(String(g.name())==="FST") found=g; }
const members=found?found.people().length:0;
JSON.stringify({container:Boolean(found), pilot:members,
  detail:found?("FST group found, "+members+" contact(s)"):"No FST group yet"});
""",
    "collections-notes": """
const a=Application("Notes"); let found=null;
for(const f of a.folders()){ if(String(f.name())==="FST") found=f; }
let pilot=0; if(found){ for(const n of found.notes()){
  if(String(n.name()).includes("K04 pilot")) pilot++; } }
JSON.stringify({container:Boolean(found), pilot:pilot,
  detail:found?("FST folder found, "+pilot+" pilot note(s)"):"No FST folder yet"});
""",
}


def verify_collections_step(kind: str) -> dict:
    if kind not in _VERIFY_SCRIPTS:
        raise ValueError("Unknown collections step")
    result = _jxa(_VERIFY_SCRIPTS[kind])
    verified = bool(result.get("container")) and int(result.get("pilot", 0)) >= 1
    # A verified step drops out of the outstanding story (badge count
    # falls); a later failed verify puts it back. No JXA on badge reads.
    try:
        _record_verified(kind, verified)
    except OSError:
        pass
    return {"ok": True, "kind": kind, "verified": verified,
            "detail": str(result.get("detail", ""))}


def enable_fst_collection(profile: str = "default") -> dict:
    """Enable only after every Apple container verifies live."""
    checks = {kind: verify_collections_step(kind)
              for kind in _VERIFY_SCRIPTS}
    missing = [k for k, v in checks.items() if not v["verified"]]
    if missing:
        return {"ok": False, "enabled": False, "checks": checks,
                "error": "Not verified yet: " + ", ".join(
                    COLLECTIONS_APPS[k] for k in missing)}
    from app.services.device_sync_points import update_collection
    row = update_collection("fst", {
        "reminders_list": "FST", "contacts_group": "FST",
        "notes_folder": "FST", "enabled": True})
    from app.services.device_sync_points import ensure_apple_scopes
    wired = ensure_apple_scopes(profile, "fst")
    return {"ok": True, "enabled": True, "collection": row, "checks": checks,
            "apple_scopes": wired}


def open_collections_app(kind: str) -> dict:
    app = COLLECTIONS_APPS.get(kind)
    if not app:
        raise ValueError("Unknown collections app")
    _jxa(f'Application({json.dumps(app)}).activate(); '
         'JSON.stringify({opened:true});', timeout=15)
    return {"ok": True, "opened": app}


def _store_verified(namespace: str, client: str, value: str) -> None:
    secrets = _secrets()
    secrets.store(namespace, client, value)
    check = secrets.use(namespace, client)
    if hashlib.sha256(check.encode()).digest() != \
            hashlib.sha256(value.encode()).digest():
        raise RuntimeError("SnackMachine verification mismatch")


def migrate_encryption_key(workspace: str = "fitzroysttheatre") -> dict:
    """Legacy MarkSmith namespace -> canonical FeedMaster namespace.

    On Dell/Linux the legacy key lives only in the MacBook Keychain, so
    this raises with the exact GUI migration command; secrets are never
    deleted on the MacBook before Dell copies hash-verify.
    """
    secrets = _secrets()
    canonical = _canonical_encryption_key(workspace)
    if secrets.exists(canonical, "feedmachine"):
        return {"ok": True, "already_in_snackbar": True, "stored": canonical}
    try:
        value = secrets.use(_legacy_encryption_key(workspace), "marksmith")
    except Exception as exc:
        raise RuntimeError(
            "Encryption key not on this host. In Terminal on the MacBook run: "
            "python3 ~/Code/Feedmachine/social/scripts/"
            "migrate_secrets_to_dell.py — hash-verified into the Dell age "
            "store, MacBook originals kept, never rotated") from exc
    if not value:
        raise RuntimeError("Existing encryption key is empty; nothing migrated")
    _store_verified(canonical, "feedmachine", value)
    return {"ok": True, "migrated": True, "verified": True,
            "original_kept": True, "stored": canonical}


def save_cogsend_api_key(value: str, workspace: str = "fitzroysttheatre") -> dict:
    value = (value or "").strip()
    if not value.startswith("cog_"):
        raise ValueError("CogSend API key must start with cog_")
    namespace = _cogsend_api_key(workspace)
    _store_verified(namespace, "feedmachine", value)
    return {"ok": True, "stored": namespace}


def save_story_secret(story_id: str, namespace: str, value: str) -> dict:
    """Generic in-page secret entry, allowlisted to declared steps."""
    value = (value or "").strip()
    if not value:
        raise ValueError("value is required")
    for story in all_stories():
        if story["id"] != story_id:
            continue
        for req in story["requires"]:
            ns, client, _label, kind = req[:4]
            legacy = _LEGACY_STEP_NAMESPACES.get(ns)
            if (ns == namespace or legacy == namespace) and kind in (
                    "secret", "rotate-secret"):
                namespace = ns
                allowed = STEP_VALUES.get(ns) or (
                    {"DONE"} if "/setup/" in ns else None)
                if allowed:
                    # Decision entries are not secrets: accept any
                    # case, store the canonical value.
                    value = value.upper()
                    if value not in allowed:
                        raise ValueError(
                            "choose one of: " + ", ".join(sorted(allowed)))
                _store_verified(ns, client, value)
                if kind == "rotate-secret":
                    _store_verified(_marker(ns), client, "rotated")
                if ns in SHARED_MARKER_STEPS:
                    # Marker only syncs; the secret value stays here.
                    record = record_local_marker(
                        ns, "rotated" if kind == "rotate-secret" else value)
                    if record is not None:
                        import threading
                        threading.Thread(target=push_marker,
                                         args=(record,),
                                         daemon=True).start()
                return {"ok": True, "stored": ns}
    raise ValueError("namespace is not a declared setup step")


def grouped(items: list[dict]) -> dict:
    """Outstanding stories grouped by category, with per-category counts."""
    groups = {}
    for category in CATEGORIES:
        stories = [i for i in items if i.get("category") == category]
        groups[category] = {
            "label": CATEGORY_LABELS[category],
            "stories": stories,
            "storyCount": len(stories),
            "stepCount": sum(len(i["missingSteps"]) for i in stories),
        }
    return groups


_last_marker_sync = 0.0


async def handle_setup_stories(request):
    # Opportunistic marker pull, throttled: an offline host catches
    # up here on wake without blocking the badge read.
    global _last_marker_sync
    import time
    if time.monotonic() - _last_marker_sync > 60:
        _last_marker_sync = time.monotonic()
        import asyncio
        asyncio.get_running_loop().run_in_executor(None, sync_markers)
    items = outstanding()
    groups = grouped(items)
    return web.json_response({
        "device": _live_product_device(),
        "catalogue": catalogue_fingerprint(),
        "peers": peer_summaries(),
        "outstanding": items, "count": len(items),
        "stepCount": sum(len(i["missingSteps"]) for i in items),
        "parked": parked_stories(),
        "categories": list(CATEGORIES), "groups": groups,
        "categoryCounts": {c: g["stepCount"] for c, g in groups.items()}})


def _story_for_step(request, kind: str):
    """Story declaring a step of ``kind``, or None (route 404s).

    Routes are story-generic: every FeedMaster Space story
    (fitzroysttheatre, fredporter, ...) posts to
    /api/setup-stories/{story_id}/<kind>. Hardcoding one story id
    here 404'd the other Spaces' CogSend steps on everland.
    """
    story_id = request.match_info.get("story_id", "")
    for story in all_stories():
        if story["id"] != story_id:
            continue
        if any(req[3] == kind for req in story["requires"]):
            return story
        return None
    return None


async def handle_migrate_encryption_key(request):
    story = _story_for_step(request, "migrate-encryption-key")
    if story is None:
        return web.json_response(
            {"ok": False, "error": "Unknown setup story step"},
            status=404)
    try:
        return web.json_response(
            migrate_encryption_key(story["workspace"]))
    except Exception as exc:
        return web.json_response({"ok": False, "error": str(exc)}, status=500)


async def handle_cogsend_api_key(request):
    story = _story_for_step(request, "cogsend-api-key")
    if story is None:
        return web.json_response(
            {"ok": False, "error": "Unknown setup story step"},
            status=404)
    try:
        body = await request.json()
    except Exception:
        return web.json_response({"ok": False, "error": "Invalid JSON body"},
                                 status=400)
    try:
        return web.json_response(save_cogsend_api_key(
            body.get("value", ""), story["workspace"]))
    except ValueError as exc:
        return web.json_response({"ok": False, "error": str(exc)}, status=400)
    except Exception as exc:
        return web.json_response({"ok": False, "error": str(exc)}, status=500)


async def handle_story_secret(request):
    try:
        body = await request.json()
    except Exception:
        return web.json_response({"ok": False, "error": "Invalid JSON body"},
                                 status=400)
    try:
        return web.json_response(save_story_secret(
            request.match_info["story_id"],
            body.get("namespace", ""), body.get("value", "")))
    except ValueError as exc:
        return web.json_response({"ok": False, "error": str(exc)}, status=400)
    except Exception as exc:
        return web.json_response({"ok": False, "error": str(exc)}, status=500)


async def handle_collections_verify(request):
    try:
        body = await request.json()
    except Exception:
        body = {}
    try:
        import asyncio
        return web.json_response(await asyncio.to_thread(
            verify_collections_step, str(body.get("kind", ""))))
    except ValueError as exc:
        return web.json_response({"ok": False, "error": str(exc)}, status=400)
    except Exception as exc:
        return web.json_response({"ok": False, "error": str(exc)}, status=500)


async def handle_collections_enable(request):
    try:
        import asyncio

        from app.api.connections_api import profile as owner_profile
        result = await asyncio.to_thread(enable_fst_collection, owner_profile(request))
        return web.json_response(result, status=200 if result["ok"] else 409)
    except Exception as exc:
        return web.json_response({"ok": False, "error": str(exc)}, status=500)


async def handle_collections_open_app(request):
    try:
        body = await request.json()
    except Exception:
        body = {}
    try:
        import asyncio
        return web.json_response(await asyncio.to_thread(
            open_collections_app, str(body.get("kind", ""))))
    except ValueError as exc:
        return web.json_response({"ok": False, "error": str(exc)}, status=400)
    except Exception as exc:
        return web.json_response({"ok": False, "error": str(exc)}, status=500)


# --- In-page actions: run from the slide, output inside the slide ---
_SECRET_LITERAL = re.compile(
    r"(?i)(client_secret|api[_-]?key|access_token|auth[_-]?token|"
    r"private[_-]?key|password|passwd|secret)\s*[:=]\s*"
    r"[\"']([A-Za-z0-9_\-./+]{20,})[\"']")
_PROVIDER_LITERAL = re.compile(
    r"-----BEGIN (?:RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----|"
    r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}\b|"
    r"\bgithub_pat_[A-Za-z0-9_]{30,}\b|\bAKIA[0-9A-Z]{16}\b|"
    r"\bAIza[0-9A-Za-z_\-]{35}\b|\bxox[baprs]-[A-Za-z0-9\-]{20,}\b|"
    r"\bsk-ant-[A-Za-z0-9_\-]{30,}\b|\bsk-(?:proj-)?[A-Za-z0-9_\-]{32,}\b")
_SCAN_SKIP = re.compile(r"(?i)(test|fixture|example|sample|mock|lock)")
_SCAN_PRUNE = {"node_modules", ".venv", "venv", "__pycache__", "dist",
               "build", ".git", "Depot"}
_BINARY_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".pdf",
               ".zip", ".gz", ".tar", ".mp4", ".mov", ".mp3", ".woff",
               ".woff2", ".ttf", ".otf", ".db", ".sqlite", ".pyc"}


def _secret_hits(text: str) -> int:
    """Live-shaped literal count; values never leave this helper.

    Namespace references (``snackbar/.../api-key``) and placeholders are
    not credentials, so slash-bearing generic values do not count.
    """
    hits = len(_PROVIDER_LITERAL.findall(text))
    for match in _SECRET_LITERAL.finditer(text):
        value = match.group(2)
        if "/" in value or re.search(
                r"(?i)(example|placeholder|your|xxxx|test|dummy|fake|"
                r"sample|redacted|changeme)", value):
            continue
        hits += 1
    return hits


def _scan_file(path: Path) -> int | None:
    try:
        if path.suffix.lower() in _BINARY_EXT or \
                path.stat().st_size > 524288:
            return None
        data = path.read_bytes()
    except OSError:
        return None
    if b"\0" in data[:8192]:
        return None
    return _secret_hits(data.decode(errors="ignore"))


def _loose(path: Path) -> bool:
    try:
        return bool(path.stat().st_mode & 0o077)
    except OSError:
        return False


def macbook_reaudit(code_root: Path | None = None,
                    vault_root: Path | None = None,
                    clipboard_dir: Path | None = None) -> dict:
    """Metadata-only secret re-audit beyond tracked files.

    Scans tracked + untracked repo text and Vault text for live-shaped
    literals, flags embedded remote credentials, loose .env/auth/key
    files, loose .udos secret-adjacent paths and clipboard stores.
    Only paths and counts leave this function, never values. Git
    history is a separate deep sweep (too slow for a slide button).
    Clears the story step only when every check is clean.
    """
    root = code_root or (Path.home() / "Code")
    if vault_root is None and code_root is None:
        vault_root = Path.home() / "Documents" / "Vault"
    if clipboard_dir is None and code_root is None:
        clipboard_dir = (Path.home() / "Library" / "Application Support"
                         / "SnackMachine")
    findings, repos, tracked, untracked = [], 0, 0, 0
    vault_files = embedded_remotes = env_auth_files = 0
    permission_checks = 0
    for repo in sorted(root.iterdir()) if root.exists() else []:
        if not (repo / ".git").exists():
            continue
        repos += 1
        for args, is_untracked in ((["ls-files", "-z"], False),
                                   (["ls-files", "--others",
                                     "--exclude-standard", "-z"], True)):
            out = subprocess.run(
                ["git", "-C", str(repo), *args],
                capture_output=True, timeout=60, check=False).stdout
            for rel in out.decode(errors="ignore").split("\0"):
                if not rel:
                    continue
                if is_untracked:
                    untracked += 1
                else:
                    tracked += 1
                if _SCAN_SKIP.search(rel):
                    continue
                hits = _scan_file(repo / rel)
                if hits:
                    findings.append({"path": f"{repo.name}/{rel}",
                                     "hits": hits})
        remotes = subprocess.run(
            ["git", "-C", str(repo), "remote"], capture_output=True,
            text=True, timeout=30, check=False).stdout.splitlines()
        for remote in remotes:
            url = subprocess.run(
                ["git", "-C", str(repo), "remote", "get-url", remote],
                capture_output=True, text=True, timeout=30,
                check=False).stdout.strip()
            if re.match(r"https?://[^/@]+:[^/@]+@", url):
                embedded_remotes += 1
                findings.append(
                    {"path": f"{repo.name} remote {remote}", "hits": 1})
        for dirpath, dirnames, filenames in os.walk(repo):
            dirnames[:] = [d for d in dirnames if d not in _SCAN_PRUNE]
            for name in filenames:
                low = name.lower()
                if not (low == ".env" or low.startswith(".env.") or
                        low in {"auth.txt", "auth.json", "credentials",
                                "credentials.json", ".netrc"} or
                        low.endswith((".pem", ".key", ".p12"))):
                    continue
                if _SCAN_SKIP.search(name) or low.endswith(
                        (".example", ".sample")):
                    continue
                env_auth_files += 1
                path = Path(dirpath) / name
                if _loose(path):
                    findings.append(
                        {"path": str(path.relative_to(root)), "hits": 1})
    if vault_root is not None and vault_root.exists():
        for dirpath, dirnames, filenames in os.walk(vault_root):
            dirnames[:] = [d for d in dirnames if d not in _SCAN_PRUNE]
            for name in filenames:
                path = Path(dirpath) / name
                hits = _scan_file(path)
                if hits is None:
                    continue
                vault_files += 1
                if hits:
                    findings.append(
                        {"path": f"Vault/{path.relative_to(vault_root)}",
                         "hits": hits})
    udos = root / ".udos"
    perm_targets = [udos, udos / "secrets" / "secrets.audit.jsonl",
                    udos / "runtime" / "secret-audit.log",
                    udos / "config.yaml", udos / "workspaces.json"]
    secrets_dir = udos / "secrets"
    if secrets_dir.is_dir():
        perm_targets += [p for p in secrets_dir.iterdir() if p.is_file()]
    if clipboard_dir is not None:
        perm_targets += [clipboard_dir / "clipboard.db",
                         clipboard_dir / "clipboard.jsonl"]
    for path in dict.fromkeys(perm_targets):
        if not path.exists():
            continue
        permission_checks += 1
        if _loose(path):
            try:
                label = str(path.relative_to(root))
            except ValueError:
                label = f"Snackbar/{path.name}"
            findings.append({"path": label, "hits": 1})
    verified = not findings
    if verified:
        _store_verified("snackbar/marksmith/security/macbook-reaudit",
                        "marksmith", "DONE")
    return {"ok": True, "verified": verified, "repos": repos,
            "trackedFiles": tracked, "untrackedFiles": untracked,
            "vaultFiles": vault_files,
            "embeddedRemotes": embedded_remotes,
            "envAuthFiles": env_auth_files,
            "permissionChecks": permission_checks,
            "findings": findings[:20],
            "detail": (f"Scanned {tracked} tracked + {untracked} "
                       f"untracked files in {repos} repos and "
                       f"{vault_files} Vault text files on this Mac, "
                       f"plus remotes, .env/auth files and "
                       f"secret-adjacent permissions: "
                       + ("no live-shaped secrets or loose permissions "
                          "found." if verified else
                          f"{len(findings)} finding(s) by path — "
                          "rotate or tighten those, then re-run."))}


def feedmachine_migrate_to_dell() -> dict:
    """Run the hash-verified MacBook -> Dell secret migration in-page."""
    script = (Path.home() / "Code" / "FeedMaster" / "social"
              / "scripts" / "migrate_secrets_to_dell.py")
    if not script.exists():
        raise RuntimeError(f"Migration script not found: {script}")
    result = subprocess.run(
        ["python3", str(script)], capture_output=True, text=True,
        timeout=240, check=False)
    tail = [line for line in (result.stdout + result.stderr)
            .splitlines() if line.strip()][-6:]
    # Script prints namespaces/hashes only; still redact long tokens.
    tail = [re.sub(r"[A-Za-z0-9_\-]{32,}", "<redacted>", line)
            for line in tail]
    if result.returncode:
        raise RuntimeError(
            "Migration did not complete (exit "
            f"{result.returncode}): " + " | ".join(tail))
    _store_verified(FEEDMACHINE_MIGRATED_MARKER, "feedmachine", "DONE")
    return {"ok": True, "verified": True,
            "detail": "FeedMaster secrets migrated to dell-mint and "
                      "hash-verified; MacBook originals kept. "
                      + " | ".join(tail)}


def _github_ssh_output() -> str:
    """GitHub SSH verdict from this host. Never returns key material."""
    try:
        result = subprocess.run(
            ["ssh", "-T", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8",
             "-o", "StrictHostKeyChecking=accept-new", "git@github.com"],
            capture_output=True, text=True, timeout=15, check=False)
    except Exception as exc:
        return str(exc)
    return ((result.stdout or "") + (result.stderr or "")).strip()


def _github_ssh_ok() -> bool:
    return "successfully authenticated" in _github_ssh_output()


def _tailscale_bin() -> str:
    found = shutil.which("tailscale")
    if found:
        return found
    mac = Path("/Applications/Tailscale.app/Contents/MacOS/Tailscale")
    return str(mac) if mac.is_file() else ""


def _tailscale_ssh_on() -> bool:
    """True only when this host is advertising Tailscale SSH as a server."""
    binary = _tailscale_bin()
    if not binary:
        return False
    try:
        result = subprocess.run(
            [binary, "debug", "prefs"],
            capture_output=True, text=True, timeout=8, check=False)
        prefs = json.loads(result.stdout or "{}")
    except Exception:
        return False
    return bool(prefs.get("RunSSH"))


def verify_github_ssh() -> dict:
    """Prove GitHub SSH on this device. Never reads a private key."""
    output = _github_ssh_output()
    if "successfully authenticated" not in output:
        last = output.splitlines()[-1] if output else "no GitHub reply"
        raise RuntimeError(
            "GitHub SSH is not verified on this device yet: " + last
            + ". Register this device's public key at "
              "https://github.com/settings/keys, then verify again.")
    namespace = {
        "wonderland": "snackbar/marksmith/github/macbook-ssh-verified",
        "agentdigital": "snackbar/marksmith/github/imac-ssh-verified",
        "everland": "snackbar/marksmith/github/dell-ssh-verified",
    }[_live_product_device()]
    _store_verified(namespace, "marksmith", "DONE")
    return {"ok": True, "verified": True,
            "detail": "This device authenticated to GitHub over SSH."}


def imac_github_ssh() -> dict:
    """Compatibility alias: prove GitHub SSH on this device."""
    return verify_github_ssh()


def verify_tailscale_ssh() -> dict:
    """Clear the Tailscale SSH card only when this host advertises it."""
    if not _tailscale_ssh_on():
        raise RuntimeError(
            "Tailscale SSH is still off on this host. Run "
            "sudo tailscale set --ssh here, then verify again.")
    _store_verified("snackbar/marksmith/ssh/tailscale-ssh",
                    "marksmith", "DONE")
    return {"ok": True, "verified": True,
            "detail": "Tailscale SSH is on for this host."}


def verify_network_routing() -> dict:
    """Clear this device's Network step only on a live peer answer."""
    from app.services import network_probe

    report = network_probe.network_report(fresh=True)
    device = _live_product_device()
    peers = [row for row in report["devices"] if not row["is_self"]]
    reachable = [row for row in peers
                 if row["route"]["preferred"] != "unreachable"]
    if not reachable:
        raise RuntimeError(
            "No peer answered from " + device + " on LAN or Tailscale. "
            "Check Wi-Fi and the Tailscale app, then probe again. "
            "Server, Network tab shows each route.")
    _store_verified(
        f"snackbar/marksmith/network/{device}-routing-verified",
        "marksmith", "DONE")
    routes = ", ".join(
        f"{row['label']} via {row['route']['preferred']}"
        for row in reachable)
    return {"ok": True, "verified": True,
            "detail": f"Routes proven from {device}: {routes}."}


def _local_github_token() -> str:
    """Read a GitHub token from this host's gh login. Never print it."""
    gh = shutil.which("gh")
    if not gh:
        return ""
    try:
        result = subprocess.run(
            [gh, "auth", "token"],
            capture_output=True, text=True, timeout=10, check=False)
    except Exception:
        return ""
    if result.returncode != 0:
        return ""
    return (result.stdout or "").strip()


def store_github_token() -> dict:
    """Put a GitHub token into this device's Secret Store. Never return it."""
    namespace = "snackbar/marksmith/github/token"
    if _present(namespace, "marksmith"):
        return {"ok": True, "stored": namespace,
                "detail": "This device's Secret Store already has the GitHub token."}
    token = _local_github_token()
    if not token:
        raise RuntimeError(
            "This device's Secret Store has no GitHub token, and gh is "
            "not logged in here. Paste the token into this Setup step.")
    _store_verified(namespace, "marksmith", token)
    return {"ok": True, "stored": namespace,
            "detail": "GitHub token stored in this device's Secret Store."}


def encrypt_local_ssh_keys() -> dict:
    """Encrypt this host's unencrypted SSH keys; passphrases go to the store."""
    from snackbar import ssh_keys

    device = _live_product_device()
    # Land name is canonical; SnackMachine reuses a legacy-namespace
    # passphrase when one already exists (existing = complete).
    host = device
    home = Path.home()
    jobs = []
    login = home / ".ssh" / "id_ed25519"
    if not login.is_file():
        login = home / ".ssh" / "id_rsa"
    if login.is_file():
        jobs.append(("id", login))
    github = home / ".ssh" / "github_ed25519"
    if github.is_file():
        jobs.append(("github", github))
    # Device login key (<land>_ed25519) drives peer mesh logins; it
    # encrypts too, with the peer agent wired below so logins survive.
    device_key = home / ".ssh" / f"{device}_ed25519"
    if device_key.is_file():
        jobs.append(("device", device_key))
    if not jobs:
        raise RuntimeError("No local SSH private key found to encrypt")
    results = []
    for purpose, key in jobs:
        results.append(ssh_keys.encrypt_existing(home, host, purpose, key))
    # Encrypting breaks unattended ssh/git until the askpass helper
    # answers prompts from the Secret Store -- wire it in the same
    # click, every host, so no manual git config is ever needed.
    wiring = {"askpass": str(ssh_keys.install_askpass(home, host))}
    purposes = {purpose for purpose, _key in jobs}
    if "github" in purposes:
        wiring.update(ssh_keys.wire_git_ssh(home, host))
    if "device" in purposes:
        wiring.update(ssh_keys.wire_peer_agent(home, host, restart=True))
    return {"ok": True, "wiring": wiring, "encrypted": [
        {"purpose": purpose, "fingerprint": row.get("fingerprint"),
         "already_encrypted": bool(row.get("already_encrypted")),
         "namespace": row.get("namespace")}
        for (purpose, _key), row in zip(jobs, results)
    ]}


def generate_mcp_token() -> dict:
    """Create a local MCP token and store it. The value is never returned."""
    import secrets as pysecrets

    token = pysecrets.token_urlsafe(32)
    _store_verified("snackbar/marksmith/mcp/token", "marksmith", token)
    return {"ok": True, "stored": "snackbar/marksmith/mcp/token"}


def authorize_home_ssh() -> dict:
    """Fetch peer public keys over MarkSmith HTTPS and authorize them here."""
    from app.services import home_ssh

    result = home_ssh.local_authorize_from_peers()
    required = set(home_ssh.required_login_peers())
    missing_required = [row for row in result.get("missing") or []
                        if row.get("device") in required]
    if missing_required:
        raise RuntimeError(
            "Could not authorize the other Mac yet: "
            + "; ".join(f"{row['device']}: {row['error']}"
                        for row in missing_required))
    _store_verified("snackbar/marksmith/ssh/home-authorized",
                    "marksmith", "DONE")
    waiting = [row for row in result.get("missing") or []
               if row.get("device") not in required]
    detail = "This device now accepts the published home login keys."
    if waiting:
        detail += " Still waiting on: " + "; ".join(
            f"{row['device']}: {row['error']}" for row in waiting)
    return {"ok": True, "authorized": True, **result, "detail": detail}


def approve_wonderland_login_ssh() -> dict:
    """Compatibility alias: authorize the live home mesh on this device."""
    return authorize_home_ssh()


def _grok_bin() -> str:
    for candidate in (
            shutil.which("grok"),
            "/opt/homebrew/bin/grok",
            str(Path.home() / ".local" / "bin" / "grok")):
        if candidate and Path(candidate).exists():
            return candidate
    raise RuntimeError("Grok CLI is not installed on this Mac.")


def verify_grok_ready() -> dict:
    """Prove Grok is signed in and inspects the MarkSmith checkout."""
    if _live_product_device() != "wonderland":
        raise RuntimeError("Verify Grok sign-in on wonderland.")
    grok = _grok_bin()
    models = subprocess.run(
        [grok, "models"], capture_output=True, text=True, timeout=30,
        check=False)
    models_out = (models.stdout + models.stderr)
    if "not authenticated" in models_out.lower():
        raise RuntimeError(
            "Grok is not signed in yet. Run grok login in Terminal on "
            "this Mac, finish the browser sign-in, then verify again.")
    inspect = subprocess.run(
        [grok, "inspect"], capture_output=True, text=True, timeout=30,
        check=False, cwd=str(ROOT))
    report = inspect.stdout + inspect.stderr
    if inspect.returncode != 0:
        raise RuntimeError("grok inspect failed on this Mac.")
    missing = []
    if "Project trusted: yes" not in report:
        missing.append("project trust")
    if "Skills (None)" in report or "Skills (" not in report:
        missing.append("family skills")
    if "marksmith" not in report:
        missing.append("marksmith MCP")
    if "AGENTS.md" not in report and "Agents.md" not in report:
        missing.append("AGENTS.md")
    if missing:
        raise RuntimeError(
            "Grok inspect is missing: " + ", ".join(missing) + ".")
    _store_verified("snackbar/marksmith/agent-shells/grok-ready",
                    "marksmith", "DONE")
    return {"ok": True, "verified": True,
            "detail": "Grok is signed in and inspect sees MarkSmith."}


def reconcile_home_ssh() -> dict:
    from app.services import home_ssh

    if home_ssh.live_device() != "everland":
        try:
            pushed = home_ssh.fetch_json(
                home_ssh.peer_base("everland") + "/api/home-ssh/reconcile",
                {})
        except Exception as exc:
            raise RuntimeError(
                "everland could not reconcile home SSH yet: "
                f"{exc}. Open Setup on everland after it is running "
                "this MarkSmith build.") from exc
        if not pushed.get("ok"):
            raise RuntimeError(
                "everland reconcile is incomplete: "
                + "; ".join(pushed.get("errors") or ["login still refused"]))
        _store_verified("snackbar/marksmith/ssh/home-mesh-verified",
                        "marksmith", "DONE")
        return pushed
    result = home_ssh.reconcile()
    if not result.get("ok"):
        raise RuntimeError(
            "Home SSH mesh is incomplete: "
            + "; ".join(result.get("errors") or ["login still refused"]))
    _store_verified("snackbar/marksmith/ssh/home-mesh-verified",
                    "marksmith", "DONE")
    return result


def verify_home_ssh() -> dict:
    from app.services import home_ssh

    proved = []
    errors = []
    for device in home_ssh.required_login_peers():
        try:
            ident = home_ssh.fetch_peer_identity(device)
            home_ssh.ssh_whoami(str(ident["user"]), device)
            proved.append(device)
        except Exception as exc:
            errors.append(str(exc))
    if errors:
        raise RuntimeError(
            "Home SSH is still refused: " + "; ".join(errors))
    _store_verified("snackbar/marksmith/ssh/agentdigital-login-verified",
                    "marksmith", "DONE")
    return {"ok": True, "verified": True, "peers": proved,
            "detail": "Login SSH to the other Mac succeeded."}


def agentdigital_login_ssh() -> dict:
    """Compatibility alias: verify the live home SSH mesh from this Mac."""
    return verify_home_ssh()


def verify_linux_desktop() -> dict:
    """Check everland desktop basics live; record what already works.

    Read-only: Steam signed in (loginusers file), a mail profile
    (Betterbird or Thunderbird), and a default browser. Each proof
    stores its DONE marker; anything missing is named, not faked.
    """
    if platform.system() != "Linux":
        raise RuntimeError("This check runs on everland.")
    home = Path.home()
    checks = {
        "snackbar/linux-desktop/steam-connected": any(
            (home / rel).is_file() for rel in (
                ".steam/steam/config/loginusers.vdf",
                ".local/share/Steam/config/loginusers.vdf")),
        "snackbar/linux-desktop/betterbird-accounts": any(
            (home / rel).is_dir() for rel in (".betterbird", ".thunderbird")),
    }
    browser = ""
    try:
        result = subprocess.run(
            ["xdg-settings", "get", "default-web-browser"],
            capture_output=True, text=True, timeout=8, check=False)
        browser = (result.stdout or "").strip()
    except Exception:
        browser = ""
    checks["snackbar/linux-desktop/browser-default"] = bool(browser)
    done, missing = [], []
    for namespace, ok in checks.items():
        if ok:
            _store_verified(namespace, "homenook", "DONE")
            done.append(namespace.rsplit("/", 1)[-1])
        else:
            missing.append(namespace.rsplit("/", 1)[-1])
    if missing:
        raise RuntimeError(
            "Not ready yet: " + ", ".join(missing)
            + ". Set that up on everland, then check again.")
    return {"ok": True, "verified": True,
            "detail": f"Steam signed in, mail profile found, "
                      f"default browser is {browser}."}


STORY_ACTIONS = {
    "macbook-reaudit": macbook_reaudit,
    "feedmachine-migrate-to-dell": feedmachine_migrate_to_dell,
    "imac-github-ssh": imac_github_ssh,
    "verify-github-ssh": verify_github_ssh,
    "verify-tailscale-ssh": verify_tailscale_ssh,
    "verify-network-routing": verify_network_routing,
    "store-github-token": store_github_token,
    "encrypt-local-ssh-keys": encrypt_local_ssh_keys,
    "generate-mcp-token": generate_mcp_token,
    "agentdigital-login-ssh": agentdigital_login_ssh,
    "approve-wonderland-login-ssh": approve_wonderland_login_ssh,
    "authorize-home-ssh": authorize_home_ssh,
    "reconcile-home-ssh": reconcile_home_ssh,
    "verify-home-ssh": verify_home_ssh,
    "verify-grok-ready": verify_grok_ready,
    "verify-linux-desktop": verify_linux_desktop,
}


def peer_fetch_story_secret(story_id: str, namespace: str) -> dict:
    """Auto-clear a missing story secret via a peer (ciphertext only).

    The namespace must be a declared step of this story; the peer
    service enforces its own allowlist, HMAC auth and age encryption.
    Rotation steps also record the rotated marker, like paste does.
    """
    from app.services import peer_secrets
    for story in all_stories():
        if story["id"] != story_id:
            continue
        for req in story["requires"]:
            ns, client, _label, kind = req[:4]
            if ns != namespace:
                continue
            result = peer_secrets.fetch(ns)
            if kind == "rotate-secret" and not result.get(
                    "already_present"):
                _store_verified(_marker(ns), client, "rotated")
                record = record_local_marker(ns, "rotated")
                if record is not None:
                    import threading
                    threading.Thread(target=push_marker, args=(record,),
                                     daemon=True).start()
            peer = result.get("peer")
            result["detail"] = (
                f"Fetched from {peer} over {result.get('route')}, "
                "age-encrypted, stored in SnackMachine."
                if peer else "Already in SnackMachine on this device.")
            return result
    raise ValueError("namespace is not a declared setup step")


async def handle_story_action(request):
    try:
        body = await request.json()
    except Exception:
        body = {}
    if str(body.get("action", "")) == "peer-fetch-secret":
        try:
            import asyncio
            return web.json_response(await asyncio.to_thread(
                peer_fetch_story_secret,
                request.match_info.get("story_id", ""),
                str(body.get("namespace", ""))))
        except ValueError as exc:
            return web.json_response(
                {"ok": False, "error": str(exc)}, status=400)
        except Exception as exc:
            return web.json_response(
                {"ok": False, "error": str(exc)}, status=502)
    action = STORY_ACTIONS.get(str(body.get("action", "")))
    if action is None:
        return web.json_response(
            {"ok": False, "error": "Unknown setup action"}, status=400)
    try:
        import asyncio
        return web.json_response(await asyncio.to_thread(action))
    except Exception as exc:
        return web.json_response({"ok": False, "error": str(exc)},
                                 status=500)


async def handle_markers(request):
    """Local tailnet sync payload: shared markers + device state.

    Markers carry namespaces and canonical decision values only;
    state carries counts and step labels only. No secret values,
    no key material, nothing that belongs in git.
    """
    import asyncio
    markers = await asyncio.to_thread(local_markers)
    state = await asyncio.to_thread(device_state)
    return web.json_response({"ok": True, "host": _host_id(),
                              "device": _live_product_device(),
                              "catalogue": catalogue_fingerprint(),
                              "state": state, "markers": markers})


async def handle_markers_import(request):
    try:
        body = await request.json()
    except Exception:
        return web.json_response({"ok": False, "error": "Invalid JSON body"},
                                 status=400)
    import asyncio
    result = await asyncio.to_thread(
        merge_markers, body.get("markers") if isinstance(body, dict) else [])
    return web.json_response({"ok": True, **result})


async def handle_markers_sync(request):
    import asyncio
    return web.json_response(await asyncio.to_thread(sync_markers))


def register_setup_stories_routes(app):
    app.router.add_get("/api/setup-stories", handle_setup_stories)
    app.router.add_get("/api/setup-stories/markers", handle_markers)
    app.router.add_post("/api/setup-stories/markers/import",
                        handle_markers_import)
    app.router.add_post("/api/setup-stories/markers/sync",
                        handle_markers_sync)
    app.router.add_post(
        "/api/setup-stories/{story_id}/migrate-encryption-key",
        handle_migrate_encryption_key)
    app.router.add_post(
        "/api/setup-stories/{story_id}/cogsend-api-key",
        handle_cogsend_api_key)
    app.router.add_post("/api/setup-stories/{story_id}/secret",
                        handle_story_secret)
    app.router.add_post("/api/setup-stories/{story_id}/action",
                        handle_story_action)
    app.router.add_post("/api/setup-stories/collections-fst/verify",
                        handle_collections_verify)
    app.router.add_post("/api/setup-stories/collections-fst/enable",
                        handle_collections_enable)
    app.router.add_post("/api/setup-stories/collections-fst/open-app",
                        handle_collections_open_app)
