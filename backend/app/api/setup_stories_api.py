"""Outstanding Setup Steps, completed in-page; secrets in Snackbar.

A step is outstanding while its required Snackbar Secret Store namespace
is absent. Presence is metadata only; values are never returned. The
Feedmachine/CogSend steps run natively here: migrate the existing
encryption key from its legacy MarkSmith namespace into the canonical
Feedmachine namespace (hash-verified, original kept, never rotated), and
save a CogSend API key entered in the page. No terminal, no external
setup page. Secrets live in Snackbar; setups run as Stories.
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
import tempfile
from pathlib import Path

from aiohttp import web

# Story categories (Fred, 2026-12-24): System setup (host/install/
# secrets/keys) stays separate from Vault, Maintenance (cleanup/
# reclaim, e.g. Photos Takeout) and User (workspace/social/publish).
CATEGORIES = ("system", "vault", "maintenance", "user")
CATEGORY_LABELS = {"system": "System", "vault": "Vault",
                   "maintenance": "Maintenance", "user": "User"}

# id, title, workspace, category, required namespaces as
# (namespace, client, step label when missing, step kind).
STORIES = [
    {
        "id": "feedmachine-fitzroysttheatre",
        "title": "Feedmachine / CogSend — Fitzroy St Theatre",
        "workspace": "fitzroysttheatre", "category": "user", "hosts": ["Linux"],
        "requires": [
            ("snackbar/feedmachine/fitzroysttheatre/app-encryption-key",
             "feedmachine", "Migrate encryption key to Snackbar",
             "migrate-encryption-key"),
            ("snackbar/feedmachine/fitzroysttheatre/api-token",
             "feedmachine", "CogSend API key into Snackbar",
             "cogsend-api-key"),
        ],
    },
    {
        "id": "feedmachine-fredporter",
        "title": "Feedmachine / CogSend — Fred Porter",
        "workspace": "fredporter", "category": "user", "hosts": ["Linux"],
        "requires": [
            ("snackbar/feedmachine/fredporter/app-encryption-key",
             "feedmachine", "Migrate encryption key to Snackbar (Dell)",
             "migrate-encryption-key"),
            ("snackbar/feedmachine/fredporter/api-token",
             "feedmachine", "CogSend API key into Snackbar (Dell)",
             "cogsend-api-key"),
        ],
    },
    {
        "id": "publishsmith-wordpress",
        "title": "PublishSmith — WordPress",
        "workspace": "wizard", "category": "user",
        "requires": [
            ("snackbar/publishsmith/media-studio/user",
             "publishsmith", "WordPress username", "secret"),
            ("snackbar/publishsmith/media-studio/app-password",
             "publishsmith", "WordPress application password", "secret"),
        ],
    },
    {
        # Secret Auditor 2026-12-24 (S1/S3): live-shaped keys tracked and
        # pushed outside the Secret Store — iMac ecosystem secure.md +
        # config/openrouter.env + .continue/config.json, same in Dell
        # DevStudio history, GitHub OAuth client_secret in wpmudev-remote.
        # Providers identified by label/model metadata only, never values.
        # Rotation steps stay outstanding until a rotated-marker exists,
        # because an old copy may already sit in the canonical namespace
        # (MacBook); entering the NEW key stores it canonically and sets
        # the marker. Presence-only verification throughout.
        "id": "exposed-keys-rotation",
        "title": "Exposed keys — rotate into Snackbar",
        "workspace": "wizard", "category": "system",
        "requires": [
            ("snackbar/marksmith/env/openrouter-api-key", "marksmith",
             "Rotate OpenRouter key into Snackbar", "rotate-secret",
             {"detail": "Exposed in ecosystem secure.md (Open Router API "
              "Hivemind), config/openrouter.env and .continue/config.json, "
              "and DevStudio history. In OpenRouter Keys, delete the old "
              "key, create a new one, paste it here — it stores to "
              "snackbar/marksmith/env/openrouter-api-key. Deleting the "
              "files does not unpublish the old key; revoking does.",
              "linkLabel": "Open OpenRouter Keys",
              "link": "https://openrouter.ai/settings/keys"}),
            ("snackbar/marksmith/env/deepseek-api-key", "marksmith",
             "Rotate DeepSeek key into Snackbar", "rotate-secret",
             {"detail": "Exposed in ecosystem secure.md (Deep Seek API: "
              "DevStudio Wizard) and .continue/config.json (DeepSeek "
              "Chat). In DeepSeek API keys, delete the old key, create a "
              "new one, paste it here — it stores to "
              "snackbar/marksmith/env/deepseek-api-key.",
              "linkLabel": "Open DeepSeek API keys",
              "link": "https://platform.deepseek.com/api_keys"}),
            ("snackbar/marksmith/env/mistral-api-key", "marksmith",
             "Rotate Mistral key into Snackbar", "rotate-secret",
             {"detail": "Exposed in ecosystem secure.md (Mistral API) and "
              ".continue/config.json (Mistral). In Mistral API keys, "
              "delete the old key, create a new one, paste it here — it "
              "stores to snackbar/marksmith/env/mistral-api-key.",
              "linkLabel": "Open Mistral API keys",
              "link": "https://console.mistral.ai/api-keys/"}),
            ("snackbar/marksmith/github/token", "marksmith",
             "Rotate GitHub PAT into Snackbar", "rotate-secret",
             {"detail": "Exposed in ecosystem secure.md (Updated PAT full "
              "permissions); Dell gh audit 2026-12-24 found a classic "
              "PAT with 21 scopes, no expiry. In GitHub token settings, "
              "revoke/delete that old classic PAT. Create a fine-grained "
              "PAT for selected family repositories only: Contents "
              "read/write, Pull requests read/write, Issues read/write, "
              "Metadata read-only, Workflows read/write only if Actions "
              "edits are needed; 90-day expiry. Paste it here — it "
              "stores to snackbar/marksmith/github/token. Then replace "
              "the Dell gh keyring entry with it; iMac/MacBook stay "
              "read-only or no stored token (git uses SSH). Verify with "
              "gh auth status on each host that scopes are the "
              "fine-grained set, not the old 21.",
              "linkLabel": "Open GitHub token settings",
              "link": "https://github.com/settings/tokens"}),
            ("snackbar/wp-operations/github-oauth/client-secret",
             "wp-operations",
             "Rotate wpmudev GitHub OAuth secret into Snackbar",
             "rotate-secret",
             {"detail": "Exposed as a literal client_secret in tracked "
              "wpmudev-remote snippets/github-oauth-callback-handler."
              "code-snippets.json. In the GitHub OAuth app settings, "
              "generate a new client secret, paste it here — it stores "
              "to snackbar/wp-operations/github-oauth/client-secret — "
              "then update the WordPress snippet to read it from "
              "Snackbar, never a literal.",
              "linkLabel": "Open GitHub OAuth apps",
              "link": "https://github.com/settings/developers"}),
            ("snackbar/marksmith/security/ecosystem-decision", "marksmith",
             "Decide ecosystem and Apps: retire or purge history", "secret",
             {"detail": "After rotation: type RETIRE to retire the iMac "
              "ecosystem and Apps clones (superseded by DevStudio, "
              "MarkSmith, Snackbar), or PURGE to keep them and purge "
              "secure.md, openrouter.env and .continue from history "
              "with filter-repo. Either way the old keys stay revoked.",
              "linkLabel": "", "link": ""}),
            ("snackbar/marksmith/security/macbook-reaudit", "marksmith",
             "Confirm MacBook secret re-audit", "secret",
             {"detail": "The MacBook was offline for the 2026-12-24 "
              "Secret Auditor and held the historic .udos secrets "
              "material. Type DONE once the auditor has re-run against "
              "the MacBook and any findings are rotated the same way.",
              "linkLabel": "", "link": ""}),
        ],
    },
    {
        # KODAK Share (Samba audit 2026-12-24): authenticated drop on
        # dell-mint, wizard-only ACL, guest denied. Fred sets the Samba
        # password himself in a Dell GUI terminal; it lives only in the
        # Samba passdb, never in chat/logs/Snackbar. Steps store DONE
        # markers only (presence), never the password.
        "id": "homenook-samba-kodak",
        "title": "HomeNook — KODAK Share (Samba)",
        "workspace": "wizard", "category": "system", "hosts": ["Linux"],
        "requires": [
            ("snackbar/homenook/samba/wizard-password-set", "homenook",
             "Set the Samba password for wizard on dell-mint", "secret",
             {"detail": "In Terminal on dell-mint (GUI session) run: "
              "sudo smbpasswd -a wizard — type a new Samba password "
              "twice; typing is hidden and nothing is echoed. It can "
              "differ from the login password. Redoing this is safe: "
              "it just replaces the Samba password. The password lives "
              "only in Samba on dell-mint, never in Snackbar or chat. "
              "Then type DONE here.",
              "linkLabel": "", "link": ""}),
            ("snackbar/homenook/samba/share-verified", "homenook",
             "Verify the authenticated Share listing", "secret",
             {"detail": "In Terminal on dell-mint run: smbclient "
              "//localhost/Share -U wizard -c 'ls' — enter the Samba "
              "password when asked. Success is a directory listing, "
              "not NT_STATUS_ACCESS_DENIED (guest access stays "
              "denied). From the iMac the same check is: smbclient "
              "//dell-mint/Share -U wizard -c 'ls'. Then type DONE "
              "here.",
              "linkLabel": "", "link": ""}),
            ("snackbar/homenook/samba/finder-connected", "homenook",
             "Connect Share in Finder on the Mac", "secret",
             {"detail": "On the Mac, Finder > Go > Connect to Server, "
              "enter smb://dell-mint/Share, name wizard, and the "
              "Samba password. Success is the Share folder opening; "
              "drop a test file in and delete it to prove write "
              "access. Then type DONE here.",
              "linkLabel": "", "link": ""}),
        ],
    },
    {
        # Photos reclaim (Fred, 2026-12-24): Photos is ~277-297GB of the
        # hello@ quota with no full-library API; Takeout is the only route.
        # Steps store DONE markers only; export/scan/delete happen outside.
        "id": "photos-takeout",
        "title": "Google Photos — Takeout reclaim",
        "workspace": "wizard", "category": "maintenance", "hosts": ["Linux"],
        "requires": [
            ("snackbar/homenook/photos-takeout/export-created", "homenook",
             "Create the Photos-only Takeout export", "secret",
             {"detail": "Open takeout.google.com signed in as "
              "hello@agentdigital.com.au. Deselect all, then tick "
              "Google Photos only. Next step: export to Drive (or "
              "download link), file type .zip, size 50GB parts. "
              "Create export — Google emails when ready, it can take "
              "hours. Then type DONE here.",
              "linkLabel": "Open Google Takeout",
              "link": "https://takeout.google.com/"}),
            ("snackbar/homenook/photos-takeout/export-on-dell", "homenook",
             "Tell Agent Digital the export is ready", "secret",
             {"detail": "When the Takeout email arrives, tell Agent "
              "Digital \"takeout ready\". The parts land on dell-mint "
              "(rclone from Drive, or download), hashes verified, "
              "then HomeNook photos_takeout scans: large videos, "
              "duplicates, screenshots — plan only, nothing deleted. "
              "Then type DONE here.",
              "linkLabel": "", "link": ""}),
            ("snackbar/homenook/photos-takeout/tranche-deleted", "homenook",
             "Delete the first tranche in Photos", "secret",
             {"detail": "Agent Digital gives you a tranche list only "
              "after the Dell archive copy is hash-verified. Delete "
              "those items yourself in the Google Photos UI — they "
              "sit in Photos trash 60 days, recoverable. Never "
              "delete anything not on the verified list. Then type "
              "DONE here.",
              "linkLabel": "Open Google Photos",
              "link": "https://photos.google.com/"}),
        ],
    },
    {
        # CmMint gate-1 USB boot test (Fred, 2026-12-25): the MXT
        # microSD/reader (serial 150101v01) corrupted the ISO twice
        # (hash mismatch each copy) — never boot from it. This story is
        # the restart test Fred runs once a reliable stick is written
        # and hash-verified. DONE markers only.
        "id": "cmmint-usb-restart-test",
        "title": "CmMint — USB restart test",
        "workspace": "wizard", "category": "system", "hosts": ["Linux"],
        "requires": [
            ("snackbar/cmmint/usb-test/reliable-stick", "cmmint",
             "Plug in a reliable blank USB stick", "secret",
             {"detail": "Do NOT boot the MXT microSD stick (serial "
              "150101v01, still /dev/sdc): it corrupted the Mint ISO "
              "twice, different wrong hash each copy. Plug in a "
              "quality blank stick, 8GB minimum, 128GB for the "
              "reference layout. Tell Agent Digital \"stick in\" — "
              "it identifies the device by size/model/serial, "
              "distinct from the internal SSD and the KODAK HDD, and "
              "you confirm the exact wipe phrase before anything is "
              "written. Then type DONE here.",
              "linkLabel": "", "link": ""}),
            ("snackbar/cmmint/usb-test/write-verified", "cmmint",
             "Ventoy write hash-verified on-stick", "secret",
             {"detail": "Agent Digital writes Ventoy 1.1.19 + Mint "
              "22.3 ISO + CmMint capsule + GridCore Bootstrap theme, "
              "then reads the ISO back off the stick: sha256 must "
              "match a081ab202cfda17f6924128dbd2de8b63518ac0531bcfe3"
              "f1a1b88097c459bd4 exactly. Any mismatch means stop — "
              "do not boot, the stick is faulty. Type DONE only "
              "after Agent Digital reports the on-stick hash "
              "verified.",
              "linkLabel": "", "link": ""}),
            ("snackbar/cmmint/usb-test/boot-menu", "cmmint",
             "Restart and pick the USB in the boot menu", "secret",
             {"detail": "Save your work, restart the Dell, and tap "
              "F12 repeatedly as it powers on for the Dell boot "
              "menu. Choose the UEFI USB entry for the stick (not "
              "the internal SSD, not KODAK). Success is the "
              "GridCore Ventoy menu: teletext grid, PressStart2P "
              "font, Bootstrap colours. If Mint boots from the "
              "internal disk instead, nothing is harmed — restart "
              "and tap F12 earlier. Then type DONE here.",
              "linkLabel": "", "link": ""}),
            ("snackbar/cmmint/usb-test/try-inspect", "cmmint",
             "Try Mint and inspect — do not install", "secret",
             {"detail": "In the Ventoy menu pick the Classic Modern "
              "Mint entry (TRY / INSTALL / INSPECT). In Mint's own "
              "boot menu choose Start Linux Mint — that is Try "
              "mode. Do NOT choose Install: the Dell already runs "
              "Mint 22.3 and is the always-on host. Check the "
              "desktop loads, display and Wi-Fi work, and Files can "
              "see the internal disk untouched. Note anything odd. "
              "Then type DONE here.",
              "linkLabel": "", "link": ""}),
            ("snackbar/cmmint/usb-test/return-report", "cmmint",
             "Shut down, return, and report the result", "secret",
             {"detail": "Shut down from the Try desktop, remove the "
              "stick, and power on — the Dell boots its internal "
              "Mint as normal, services and all. Tell Agent "
              "Digital what you saw (menu, Try desktop, any "
              "errors); that records the gate-1 verdict for Sonic "
              "0.1.0. Then type DONE here.",
              "linkLabel": "", "link": ""}),
        ],
    },
    {
        # Standard Linux desktop (Fred, 2026-12-25): Steam connected
        # and Thunderbird accounts live on dell-mint; browser roles
        # and the office/media gaps are Fred's calls. DONE markers.
        "id": "linux-desktop-apps",
        "title": "Linux desktop — standard apps",
        "workspace": "wizard", "category": "system", "hosts": ["Linux"],
        "requires": [
            ("snackbar/linux-desktop/steam-connected", "homenook",
             "Steam connected on Linux", "secret",
             {"detail": "Steam is installed (/usr/games/steam), "
              "running, and signed in on dell-mint (loginusers "
              "present, verified 2026-12-25). Type DONE to record "
              "it; redoing is safe.",
              "linkLabel": "", "link": ""}),
            ("snackbar/linux-desktop/thunderbird-accounts", "homenook",
             "Thunderbird accounts live on Linux", "secret",
             {"detail": "Thunderbird 153.9.0esr is installed and "
              "the default mail handler, with 3 accounts in the "
              "profile (verified 2026-12-25). Type DONE to record "
              "it; redoing is safe.",
              "linkLabel": "", "link": ""}),
            ("snackbar/linux-desktop/browser-default", "homenook",
             "Confirm the browser split for daily ops", "secret",
             {"detail": "Recommended split, already the live "
              "default: Chrome 159 is the daily-ops default "
              "(xdg default-web-browser, Muse extension, Google "
              "services); Firefox 162 from the Mint repo (never "
              "snap) stays pinned as secondary for Feedmachine "
              "newsgroup parsing and fallback; Zen is the CmMint "
              "capsule browser, optional, not default. Type DONE "
              "to accept Chrome-default, or tell Agent Digital to "
              "make Firefox the default instead.",
              "linkLabel": "", "link": ""}),
            ("snackbar/linux-desktop/office-media", "homenook",
             "Decide the office and media gaps", "secret",
             {"detail": "Installed standard set: Nemo files, "
              "GNOME Terminal, Xed editor, Celluloid media, "
              "Obsidian, Steam, Thunderbird, Chrome + Firefox. "
              "Missing: LibreOffice, VLC, GIMP, VS Code — all "
              "available from apt (LibreOffice 24.2.7, VLC 3.0.20, "
              "GIMP 2.10.36). Tell Agent Digital which to install "
              "(or none — the Macs cover office), then type DONE.",
              "linkLabel": "", "link": ""}),
        ],
    },
    {
        # Installer hero (Fred, 2026-12-25): CmMint branding is the
        # hero through Try -> Install -> first run, GridCore block
        # styling like the Sonic/Ventoy skin. Assets in Sonic payload
        # src/installer-hero/ (wallpaper/splash/panels, Plymouth +
        # Ubiquity slideshow staged); stock ISO never modified.
        # DONE markers + exact CLASSIC/FLAT theme-pack choice.
        "id": "cmmint-installer",
        "title": "CmMint — installer hero (Try → Install → first run)",
        "workspace": "wizard", "category": "system", "hosts": ["Linux"],
        "requires": [
            ("snackbar/cmmint/installer/boot-hero", "cmmint",
             "Boot the GridCore hero menu", "secret",
             {"detail": "Tap F12 at power-on and pick the UEFI USB "
              "entry for the CmMint stick. Success is the GridCore "
              "Ventoy hero: teletext grid, Bootstrap colours, "
              "PressStart2P readable at 10 feet, alias TRY / INSTALL "
              "/ INSPECT — CLASSIC MODERN MINT. If the internal disk "
              "boots instead, nothing is harmed — restart and tap F12 "
              "earlier. Then type DONE here.",
              "linkLabel": "", "link": ""}),
            ("snackbar/cmmint/installer/try-desktop", "cmmint",
             "Try the desktop — install nothing yet", "secret",
             {"detail": "Pick the Classic Modern Mint entry, then "
              "Start Linux Mint. Success: the Try desktop loads with "
              "the CmMint hero wallpaper and panel, display and "
              "Wi-Fi work, and Files sees internal disks untouched. "
              "On the Dell always-on host stop here — never install "
              "over it. Note anything odd, then type DONE here.",
              "linkLabel": "", "link": ""}),
            ("snackbar/cmmint/installer/theme-pack", "cmmint",
             "Choose the theme pack", "secret",
             {"detail": "Enter exactly CLASSIC for Classic Modern "
              "(System 7, the default hero) or FLAT for Flat Modern "
              "(opt-in alternative). This choice must match the "
              "--theme-pack / --pack value used at first run. Safe "
              "to redo before first run.",
              "linkLabel": "", "link": ""}),
            ("snackbar/cmmint/installer/install-target", "cmmint",
             "Install on the target machine only", "secret",
             {"detail": "Target machine only, backup first — this "
              "is the destructive step. In the installer enter: "
              "language English, your keyboard layout, tick "
              "multimedia codecs, choose the disk layout "
              "deliberately (erase only a disk you mean to erase), "
              "then your name, computer name, username and "
              "password. Success: install completes and offers "
              "restart. Then type DONE here.",
              "linkLabel": "", "link": ""}),
            ("snackbar/cmmint/installer/hero-panels", "cmmint",
             "Installer hero panels on screen", "secret",
             {"detail": "Success: GridCore Try / Install / First "
              "run panels in the installer slideshow. If stock Mint "
              "slides showed instead, the live overlay did not "
              "stage ubiquity-slideshow/ before install — tell "
              "Agent Digital which you saw; the capsule still "
              "carries the branding and first run applies it. Then "
              "type DONE here.",
              "linkLabel": "", "link": ""}),
            ("snackbar/cmmint/installer/first-run", "cmmint",
             "First run from the capsule", "secret",
             {"detail": "From the unpacked capsule enter exactly: "
              "bash INSTALL.sh --apply --theme-pack classic (or "
              "flat, matching your choice), then bash "
              "scripts/apply-installer-hero.sh --apply --pack "
              "classic. Success: backup taken first, hero wallpaper "
              "set, Diamond dashboard and Popcorn panel present, "
              "Plymouth and slideshow staged user-local. Dry-run is "
              "the default and --apply is idempotent, so redoing is "
              "safe. Then type DONE here.",
              "linkLabel": "", "link": ""}),
            ("snackbar/cmmint/installer/proof", "cmmint",
             "Proof — hero live, Diamond and Popcorn ready", "secret",
             {"detail": "Enter exactly: gsettings get "
              "org.cinnamon.desktop.background picture-uri and ls "
              "~/.local/share/cmmint/installer-hero. Success: "
              "picture-uri names cmmint-hero-classic.png (or "
              "-flat), plymouth/ubiquity-slideshow/panels are "
              "staged, and Diamond opens as a large-icon dashboard "
              "with no sidebar. The system Plymouth splash stays "
              "the printed manual sudo step, never silent. Then "
              "type DONE here.",
              "linkLabel": "", "link": ""}),
        ],
    },
]


def _marker(namespace: str) -> str:
    """Rotated-marker namespace: presence proves rotation, not an old copy."""
    return namespace + "/rotated-2026-12-24"


# In-page decision steps accept only these exact entries.
STEP_VALUES = {
    "snackbar/marksmith/security/ecosystem-decision": {"RETIRE", "PURGE"},
    "snackbar/marksmith/security/macbook-reaudit": {"DONE"},
    # Samba story markers: DONE only, the password itself is never entered.
    "snackbar/homenook/samba/wizard-password-set": {"DONE"},
    "snackbar/homenook/samba/share-verified": {"DONE"},
    "snackbar/homenook/samba/finder-connected": {"DONE"},
    # Photos Takeout markers: DONE only.
    "snackbar/homenook/photos-takeout/export-created": {"DONE"},
    "snackbar/homenook/photos-takeout/export-on-dell": {"DONE"},
    "snackbar/homenook/photos-takeout/tranche-deleted": {"DONE"},

    # CmMint USB restart test + Linux desktop markers: DONE only.
    "snackbar/cmmint/usb-test/reliable-stick": {"DONE"},
    "snackbar/cmmint/usb-test/write-verified": {"DONE"},
    "snackbar/cmmint/usb-test/boot-menu": {"DONE"},
    "snackbar/cmmint/usb-test/try-inspect": {"DONE"},
    "snackbar/cmmint/usb-test/return-report": {"DONE"},
    "snackbar/linux-desktop/steam-connected": {"DONE"},
    "snackbar/linux-desktop/thunderbird-accounts": {"DONE"},
    "snackbar/linux-desktop/browser-default": {"DONE"},
    "snackbar/linux-desktop/office-media": {"DONE"},
    # CmMint installer hero markers: DONE, theme pack exact choice.
    "snackbar/cmmint/installer/boot-hero": {"DONE"},
    "snackbar/cmmint/installer/try-desktop": {"DONE"},
    "snackbar/cmmint/installer/theme-pack": {"CLASSIC", "FLAT"},
    "snackbar/cmmint/installer/install-target": {"DONE"},
    "snackbar/cmmint/installer/hero-panels": {"DONE"},
    "snackbar/cmmint/installer/first-run": {"DONE"},
    "snackbar/cmmint/installer/proof": {"DONE"},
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


def _secrets():
    from snackbar import secrets
    return secrets


def _present(namespace: str, client: str) -> bool:
    """Metadata only via Snackbar broker: age store on Linux, Keychain on macOS."""
    try:
        return bool(_secrets().exists(namespace, client))
    except Exception:
        return False


def outstanding() -> list[dict]:
    out = []
    for story in STORIES:
        if story.get("hosts") and platform.system() not in story["hosts"]:
            continue
        steps = [
            {"label": label, "kind": kind, "namespace": ns,
             **(req[4] if len(req) > 4 else {})}
            for req in story["requires"]
            for ns, client, label, kind in [req[:4]]
            if not _present(_marker(ns) if kind == "rotate-secret" else ns,
                            client)
        ]
        if steps:
            out.append({k: story[k] for k in ("id", "title", "workspace",
                                          "category")}
                       | {"missingSteps": [s["label"] for s in steps],
                          "steps": steps})
    if platform.system() == "Darwin":
        collections = collections_story()
        if collections:
            out.append(collections)
        # MacBook holds the only Feedmachine secret copies until migration;
        # point at Dell, never ask for local Feedmachine secrets here.
        if _present(_cogsend_api_key("fitzroysttheatre"), "feedmachine"):
            label = ("Run on this Mac: python3 ~/Code/Feedmachine/social/"
                     "scripts/migrate_secrets_to_dell.py then open Dell Setup")
            out.append({"id": "feedmachine-on-dell-mint",
                        "title": "Feedmachine — hosted on dell-mint",
                        "workspace": "fitzroysttheatre",
                        "category": "system",
                        "missingSteps": [label],
                        "steps": [{"label": label, "kind": "host-pointer",
                                   "namespace": ""}]})
    return out


# --- Collections Setup Story: disposable FST pilot -------------------
# Outstanding while the fst binder collection is disabled in Snackbar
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
    steps = [{"label": label, "kind": kind, "namespace": ""}
             for label, kind in COLLECTIONS_STEPS if kind not in done]
    return {"id": "collections-fst",
            "title": "Collections — FST disposable pilot",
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
        raise RuntimeError("Snackbar verification mismatch")


def migrate_encryption_key(workspace: str = "fitzroysttheatre") -> dict:
    """Legacy MarkSmith namespace -> canonical Feedmachine namespace.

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
    for story in STORIES:
        if story["id"] != story_id:
            continue
        for req in story["requires"]:
            ns, client, _label, kind = req[:4]
            if ns == namespace and kind in ("secret", "rotate-secret"):
                allowed = STEP_VALUES.get(ns)
                if allowed and value not in allowed:
                    raise ValueError(
                        "enter one of: " + ", ".join(sorted(allowed)))
                _store_verified(ns, client, value)
                if kind == "rotate-secret":
                    _store_verified(_marker(ns), client, "rotated")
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


async def handle_setup_stories(request):
    items = outstanding()
    groups = grouped(items)
    return web.json_response({
        "outstanding": items, "count": len(items),
        "stepCount": sum(len(i["missingSteps"]) for i in items),
        "categories": list(CATEGORIES), "groups": groups,
        "categoryCounts": {c: g["stepCount"] for c, g in groups.items()}})


def _story_workspace(request) -> str:
    story_id = request.match_info.get("story_id", "")
    for story in STORIES:
        if story["id"] == story_id:
            return story["workspace"]
    return "fitzroysttheatre"


async def handle_migrate_encryption_key(request):
    try:
        return web.json_response(
            migrate_encryption_key(_story_workspace(request)))
    except Exception as exc:
        return web.json_response({"ok": False, "error": str(exc)}, status=500)


async def handle_cogsend_api_key(request):
    try:
        body = await request.json()
    except Exception:
        return web.json_response({"ok": False, "error": "Invalid JSON body"},
                                 status=400)
    try:
        return web.json_response(save_cogsend_api_key(
            body.get("value", ""), _story_workspace(request)))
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


def register_setup_stories_routes(app):
    app.router.add_get("/api/setup-stories", handle_setup_stories)
    app.router.add_post(
        "/api/setup-stories/feedmachine-fitzroysttheatre/migrate-encryption-key",
        handle_migrate_encryption_key)
    app.router.add_post(
        "/api/setup-stories/feedmachine-fitzroysttheatre/cogsend-api-key",
        handle_cogsend_api_key)
    app.router.add_post("/api/setup-stories/{story_id}/secret",
                        handle_story_secret)
    app.router.add_post("/api/setup-stories/collections-fst/verify",
                        handle_collections_verify)
    app.router.add_post("/api/setup-stories/collections-fst/enable",
                        handle_collections_enable)
    app.router.add_post("/api/setup-stories/collections-fst/open-app",
                        handle_collections_open_app)
