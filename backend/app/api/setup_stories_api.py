"""Outstanding Setup Steps, completed in-page; secrets in Snackbar.

A step is outstanding while its required Snackbar Secret Store namespace
is absent. Presence is metadata only; values are never returned. SSH
encrypt steps stay outstanding while the live private key is still
unencrypted, even if a previous failed encrypt already stored a
passphrase. The
Feedmachine/CogSend steps run natively here: migrate the existing
encryption key from its legacy MarkSmith namespace into the canonical
Feedmachine namespace (hash-verified, original kept, never rotated), and
save a CogSend API key entered in the page. Each outstanding step also
offers one local Terminal command that talks to this host only and never
prints a secret value. Secrets live in Snackbar; setups run as Stories.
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
STORIES = [
    {
        "id": "feedmachine-fitzroysttheatre",
        "title": "Feedmachine / CogSend — agentdigital Space",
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
        "title": "Feedmachine / CogSend — wonderland Space",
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
        # WordPress is hosted on everland, the always-on Linux machine.
        # Macs, including agentdigital, do not collect these credentials.
        "hosts": ["Linux"],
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
        # Fred deferred rotation to Mon 28 Dec 2026; steps stay
        # clearable any time but read as parked, not broken.
        "parkedUntil": "2026-12-28",
        "parkedNote": "Parked by Fred until Mon 28 Dec 2026 — "
                      "clear any step early if you like.",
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
            # Traced 2026-12-25: the flagged pair sits in a Nov 2024
            # Code Snippets export (wpmudev-remote, iMac) for a
            # half-built "Log in with GitHub" on agentdigital.co, but
            # the client_id is 7 numeric digits (real GitHub IDs are
            # 20 chars) and the secret is not 40-hex, and nothing in
            # the estate consumes it. There is probably no GitHub
            # OAuth app to rotate, so this is a decision step Fred
            # can clear truthfully either way, not a rotation.
            ("snackbar/wp-operations/github-oauth/decision",
             "wp-operations",
             "Check for a GitHub OAuth app for agentdigital.co",
             "secret",
             {"detail": "A 2024 WordPress snippet in wpmudev-remote "
              "holds a hardcoded GitHub client_id/secret for callback "
              "https://agentdigital.co/callback, but the values do "
              "not match GitHub credential formats and nothing uses "
              "them, so there may be no app at all. Open GitHub "
              "Developer settings, choose OAuth Apps in the left "
              "sidebar (also glance at GitHub Apps, and any "
              "organisations: profile menu, Your organizations, "
              "Settings, Developer settings, OAuth Apps). Look for "
              "an app whose Authorization callback URL is "
              "https://agentdigital.co/callback. If one exists, "
              "delete it (app page, Advanced, Delete application) "
              "— nothing consumes it, so deleting beats rotating — "
              "then choose Deleted the app below. If no such app "
              "exists anywhere, choose No such app. Either way, "
              "deactivate the two GitHub OAuth snippets in Code "
              "Snippets on agentdigital.co if still active there. "
              "Safe to redo: choosing again overwrites the record.",
              "linkLabel": "Open GitHub Developer settings",
              "link": "https://github.com/settings/developers",
              "choices": [
                  {"value": "DELETED",
                   "label": "Deleted the app"},
                  {"value": "NONE-FOUND",
                   "label": "No such app — record confirm-none"},
              ]}),
            ("snackbar/marksmith/security/ecosystem-decision", "marksmith",
             "Decide ecosystem and Apps: retire or purge history", "secret",
             {"detail": "Choose RETIRE to retire the iMac ecosystem "
              "and Apps clones (superseded by DevStudio, MarkSmith, "
              "Snackbar), or PURGE to keep them and purge secure.md, "
              "openrouter.env and .continue from history with "
              "filter-repo. Either way the old keys stay revoked. "
              "Choosing only records the decision here; nothing is "
              "deleted or rewritten until Agent Digital runs it "
              "with your approval. Safe to redo before then: "
              "choosing again overwrites the record.",
              "linkLabel": "", "link": "",
              "choices": [
                  {"value": "RETIRE", "label": "Retire ecosystem and Apps"},
                  {"value": "PURGE", "label": "Keep and purge history"},
              ]}),
            ("snackbar/marksmith/security/macbook-reaudit", "marksmith",
             "Confirm MacBook secret re-audit", "secret",
             {"devices": ["wonderland"],
              "detail": "The MacBook was offline for the 2026-12-24 "
              "Secret Auditor and held the historic .udos secrets "
              "material. Run the re-audit from here: it scans this "
              "MacBook metadata-only (file names, permissions, "
              "tracked + untracked + Vault pattern counts, remotes " "and permissions — never secret values) "
              "and reports inside this step. The step clears only "
              "if the scan finds no live-shaped secrets or loose " "secret-adjacent permissions; "
              "findings are listed by path so they can be rotated "
              "the same way. Safe to redo any time.",
              "linkLabel": "", "link": "",
              "action": "macbook-reaudit",
              "actionLabel": "Run MacBook secret re-audit"}),
        ],
    },
    {
        "id": "marksmith-direct-gemini",
        "title": "Copilot models — Direct Gemini",
        "workspace": "wizard", "category": "system",
        "hosts": ["Darwin"],
        "requires": [
            ("snackbar/marksmith/env/gemini-api-key", "marksmith",
             "Add a direct Gemini API key for Copilot",
             "secret",
             {"detail": "Create an API key in Google AI Studio and enter "
              "it below. It will be stored in the Snackbar Secret Store "
              "for direct Gemini models; Gemini through OpenRouter "
              "continues to work without this key.",
              "linkLabel": "Open Google AI Studio",
              "link": "https://aistudio.google.com/app/apikey"}),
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
        "workspace": "wizard", "category": "system",
        "requires": [
            ("snackbar/homenook/samba/wizard-password-set", "homenook",
             "Set the Samba password for wizard on dell-mint", "secret",
             {"devices": ["everland"],
              "detail": "In Terminal on dell-mint (GUI session) run: "
              "sudo smbpasswd -a wizard — type a new Samba password "
              "twice; typing is hidden and nothing is echoed. It can "
              "differ from the login password. Redoing this is safe: "
              "it just replaces the Samba password. The password lives "
              "only in Samba on dell-mint, never in Snackbar or chat. "
              "Then type DONE here.",
              "linkLabel": "", "link": ""}),
            ("snackbar/homenook/samba/share-verified", "homenook",
             "Verify the authenticated Share listing", "secret",
             {"devices": ["everland"],
              "detail": "The KODAK Share lives on everland, not on "
              "the Macs. In Terminal on everland run: smbclient "
              "//localhost/Share -U wizard -c 'ls' — enter the Samba "
              "password when asked. Success is a directory listing, "
              "not NT_STATUS_ACCESS_DENIED (guest access stays "
              "denied). Then type DONE here.",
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
        "later": True,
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
            ("snackbar/linux-desktop/betterbird-accounts", "homenook",
             "Betterbird accounts live on Linux", "secret",
             {"detail": "Betterbird is the Linux mail and newsreader. "
              "Install it, make it the default mail handler, and "
              "confirm the Gmail and news accounts. Type DONE to "
              "record it; redoing is safe. An older Thunderbird "
              "DONE marker still clears this step.",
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
              "Obsidian, Steam, Betterbird, Chrome + Firefox. "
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
        "later": True,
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
             {"detail": "Choose CLASSIC for Classic Modern "
              "(System 7, the default hero) or FLAT for Flat Modern "
              "(opt-in alternative). This choice must match the "
              "--theme-pack / --pack value used at first run. Safe "
              "to redo before first run.",
              "linkLabel": "", "link": "",
              "choices": [
                  {"value": "CLASSIC", "label": "Classic Modern"},
                  {"value": "FLAT", "label": "Flat Modern"},
              ]}),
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
    {
        # Markup commit lane 2026-12-25: iMac GitHub SSH key refused
        # (Permission denied (publickey)) though it authenticated
        # 24 Dec; iMac synced via HTTPS fetch, remote unchanged.
        # 2026-12-27: Fred deleted every GitHub SSH key on 25 Dec, so
        # all three hosts re-register their existing public keys (no
        # regeneration). everland + wonderland public keys collected
        # live 27 Dec and embedded below ready to copy; agentdigital
        # was offline (last seen ~15h), so its step serves that host's
        # exact local public key as the copy text when it wakes.
        # Steps verify live per device; they never generate, replace
        # or delete keys — that needs Fred's approval.
        "id": "imac-github-ssh",
        "title": "GitHub SSH — prove login on this device",
        "workspace": "wizard", "category": "system",
        "requires": [
            ("snackbar/marksmith/github/imac-ssh-verified", "marksmith",
             "Re-register the agentdigital GitHub SSH key", "secret",
             {"devices": ["agentdigital"],
              "proof": "github-ssh",
              "detail": "Fred deleted every GitHub SSH key on 25 Dec, "
              "so this iMac cannot log in to GitHub over SSH. Copy "
              "the public key below (this device's exact "
              "github.com key, read live), open GitHub new SSH key, "
              "title it agentdigital github, paste, save. Then tap "
              "Verify. The card stays until GitHub accepts that "
              "login. Never paste a private key. The passphrase, "
              "when the key has one, stays in the Secret Store as "
              "snackbar://ssh/agentdigital/github-passphrase. Safe to redo.",
              "linkLabel": "Open GitHub new SSH key",
              "link": "https://github.com/settings/ssh/new",
              "action": "verify-github-ssh",
              "actionLabel": "Verify GitHub SSH"}),
            ("snackbar/marksmith/github/dell-ssh-verified", "marksmith",
             "Re-register the everland GitHub SSH key", "secret",
             {"devices": ["everland"],
              "proof": "github-ssh",
              "detail": "Fred deleted every GitHub SSH key on 25 Dec. "
              "On everland, copy the public key below, open GitHub new "
              "SSH key, title it everland github, paste, save. "
              "Fingerprint SHA256:V73bw5iViYKsoPCsL7zFBakb3QKD3pqGXCOei9xPmCk "
              "(~/.ssh/github_ed25519.pub). Then tap Verify — GitHub "
              "SSH must answer Hi fredporter. The private key stays "
              "on everland. Never paste it. Safe to redo.",
              "copyText": "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIBV1mW6mM8Va7wQrkelxEJqccZksFCuaKBVRULpcV+P2 fredporter@linux",
              "linkLabel": "Open GitHub new SSH key",
              "link": "https://github.com/settings/ssh/new",
              "action": "verify-github-ssh",
              "actionLabel": "Verify GitHub SSH"}),
            ("snackbar/marksmith/github/macbook-ssh-verified", "marksmith",
             "Re-register the wonderland GitHub SSH key", "secret",
             {"devices": ["wonderland"],
              "proof": "github-ssh",
              "detail": "Fred deleted every GitHub SSH key on 25 Dec. "
              "On wonderland, copy the public key below, open GitHub "
              "new SSH key, title it wonderland github, paste, save. "
              "Fingerprint SHA256:Y1RsMVWoS+vcHVowMJvqJv6uvVJeOdOXstfH2HGF6fA "
              "(~/.ssh/wonderland_ed25519.pub — the github.com "
              "IdentityFile in ~/.ssh/config, not github_ed25519). "
              "Then tap Verify — GitHub SSH must answer Hi "
              "fredporter. The private key stays on wonderland. "
              "Never paste it. Safe to redo.",
              "copyText": "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIGo9oPpLnRJW3l6eIAPJbHxu3xwnKuerUawWVHv20djF wonderland",
              "linkLabel": "Open GitHub new SSH key",
              "link": "https://github.com/settings/ssh/new",
              "action": "verify-github-ssh",
              "actionLabel": "Verify GitHub SSH"}),
        ],
    },
    {
        "id": "tailscale-ssh",
        "title": "Tailscale SSH — let the home Macs reach this Linux host",
        "workspace": "wizard", "category": "system", "hosts": ["Linux"],
        "requires": [
            ("snackbar/marksmith/ssh/tailscale-ssh", "marksmith",
             "Turn on Tailscale SSH on this Linux host", "secret",
             {"devices": ["everland"],
              "proof": "tailscale-ssh",
              "detail": "everland is on the tailnet, but Tailscale SSH "
              "is off, so the Macs cannot open a login session. On "
              "this Linux host run the copied command, approve sudo "
              "if asked, then tap Verify. Safe to redo.",
              "copyText": "sudo tailscale set --ssh",
              "action": "verify-tailscale-ssh",
              "actionLabel": "Verify Tailscale SSH"}),
        ],
    },
    {
        "id": "agent-shells",
        "title": "Agent shells — Universal (Codex/Gemini/Grok/wizolt)",
        "workspace": "wizard", "category": "system", "hosts": ["Linux"],
        "later": True,
        "requires": [
            ("snackbar/marksmith/agent-shells/codex-ready", "marksmith",
             "Codex shell ready", "secret",
             {"detail": "Codex installed user-local. Sign in or store OpenRouter/DeepSeek key via exposed-keys story, then run codex mcp list and confirm marksmith. Type DONE.",
              "linkLabel": "", "link": ""}),
            ("snackbar/marksmith/agent-shells/gemini-ready", "marksmith",
             "Gemini shell ready", "secret",
             {"detail": "Gemini installed. Paid Code Assist/API only (free tier ended 2026-06-18). Authenticate, confirm GEMINI.md + marksmith MCP, type DONE.",
              "linkLabel": "", "link": ""}),
            ("snackbar/marksmith/agent-shells/grok-ready", "marksmith",
             "Grok shell ready", "secret",
             {"detail": "Grok installed. Sign in, run grok inspect, confirm AGENTS.md + marksmith MCP loaded, type DONE.",
              "linkLabel": "", "link": ""}),
            ("snackbar/marksmith/agent-shells/wizolt-ready", "marksmith",
             "wizolt shell ready (no sandbox)", "secret",
             {"detail": "wizolt installed, NO sandbox: read-only/container tasks only. DeepSeek/OpenRouter key from Snackbar, confirm marksmith MCP, type DONE.",
              "linkLabel": "", "link": ""}),
        ],
    },
    {
        # Missing Secret Store namespaces. Values are entered or generated
        # on this host only. Passphrases are generated in-process when the
        # local keys are still unencrypted. The bridge token is the same
        # value on every device; agentdigital already holds it.
        "id": "home-network-secrets",
        "title": "Home network secrets — store them on this device",
        "workspace": "wizard", "category": "system",
        "requires": [
            ("snackbar/ssh/wonderland/id-passphrase", "ssh",
             "Encrypt the wonderland login key and store its passphrase",
             "secret",
             {"devices": ["wonderland"], "key": ".ssh/id_ed25519",
              "detail": "The wonderland login key is still unencrypted. "
              "Tap Encrypt: the passphrase is written to "
              "snackbar/ssh/wonderland/id-passphrase if it is missing, or the "
              "existing passphrase is reused if a previous encrypt left "
              "the key unlocked. The private key is then encrypted in "
              "place. The passphrase is never shown. Safe to redo once "
              "the key is already encrypted.",
              "action": "encrypt-local-ssh-keys",
              "actionLabel": "Encrypt local SSH keys"}),
            ("snackbar/ssh/wonderland/github-passphrase", "ssh",
             "Encrypt the wonderland GitHub key and store its passphrase",
             "secret",
             {"devices": ["wonderland"], "key": ".ssh/github_ed25519",
              "detail": "The wonderland GitHub key is still unencrypted. "
              "Tap Encrypt on this step or the login-key step: both local "
              "keys are encrypted together, and each passphrase stays in "
              "the Secret Store. Never paste a private key.",
              "action": "encrypt-local-ssh-keys",
              "actionLabel": "Encrypt local SSH keys"}),
            ("snackbar/ssh/agentdigital/id-passphrase", "ssh",
             "Encrypt the agentdigital login key and store its passphrase",
             "secret",
             {"devices": ["agentdigital"], "key": ".ssh/id_ed25519",
              "detail": "On agentdigital, tap Encrypt. The passphrase is "
              "generated on this iMac and stored as "
              "snackbar/ssh/agentdigital/id-passphrase. It is never shown.",
              "action": "encrypt-local-ssh-keys",
              "actionLabel": "Encrypt local SSH keys"}),
            ("snackbar/ssh/agentdigital/github-passphrase", "ssh",
             "Encrypt the agentdigital GitHub key and store its passphrase",
             "secret",
             {"devices": ["agentdigital"], "key": ".ssh/github_ed25519",
              "detail": "On agentdigital, tap Encrypt so the GitHub key "
              "passphrase is stored as "
              "snackbar/ssh/agentdigital/github-passphrase.",
              "action": "encrypt-local-ssh-keys",
              "actionLabel": "Encrypt local SSH keys"}),
            ("snackbar/ssh/everland/id-passphrase", "ssh",
             "Encrypt the everland login key and store its passphrase",
             "secret",
             {"devices": ["everland"], "key": ".ssh/id_rsa",
              "detail": "On everland, tap Encrypt. The login-key passphrase "
              "is stored as snackbar/ssh/everland/id-passphrase and is "
              "never shown.",
              "action": "encrypt-local-ssh-keys",
              "actionLabel": "Encrypt local SSH keys"}),
            ("snackbar/ssh/everland/github-passphrase", "ssh",
             "Encrypt the everland GitHub key and store its passphrase",
             "secret",
             {"devices": ["everland"], "key": ".ssh/github_ed25519",
              "detail": "On everland, tap Encrypt so the GitHub key "
              "passphrase is stored as "
              "snackbar/ssh/everland/github-passphrase.",
              "action": "encrypt-local-ssh-keys",
              "actionLabel": "Encrypt local SSH keys"}),
            ("snackbar/marksmith/mcp/token", "marksmith",
             "Create this device's MCP token in the Secret Store",
             "secret",
             {"detail": "HTTP MCP on this device needs its own token at "
              "snackbar/marksmith/mcp/token. Tap Create: the token is "
              "generated here and stored. It is never shown. Restart the "
              "MCP HTTP listener afterwards so it reads the new token. "
              "Safe to redo: a new token replaces the old one.",
              "action": "generate-mcp-token",
              "actionLabel": "Create MCP token"}),
            ("snackbar/marksmith/github/token", "marksmith",
             "Store the GitHub token in this device's Secret Store",
             "secret",
             {"detail": "This device's Secret Store has no "
              "snackbar/marksmith/github/token. A rotation marker from "
              "another machine does not fill this store. Tap Use Secret "
              "Store: if this host already has a gh login, the token is "
              "copied into Snackbar and never shown. If that login is "
              "missing, paste the token into the field here. Do not "
              "paste it into chat. Safe to redo.",
              "linkLabel": "Open GitHub token settings",
              "link": "https://github.com/settings/tokens",
              "action": "store-github-token",
              "actionLabel": "Use Secret Store",
              "secretFallback": True}),
            ("snackbar/snackbar/bridge/token", "snackbar",
             "Store the Snackbar bridge token on this device",
             "secret",
             {"detail": "This Mac does not have the bridge token yet. The "
              "existing copy is on agentdigital, in that iMac login "
              "Keychain: service snackbar/snackbar/bridge/token, account "
              "snackbar. On agentdigital, open Keychain Access, search "
              "that service name, open the item, tick Show password, and "
              "copy the password. Then paste it into the field on this "
              "Setup step. The Secret Store page lists names only and "
              "never shows the value. Use the same token on every device. "
              "Do not paste it into chat or Terminal history. Safe to redo.",
              "linkLabel": "", "link": ""}),
        ],
    },
    {
        "id": "home-ssh-mesh",
        "title": "Home SSH — publish keys and let everland reconcile",
        "workspace": "wizard", "category": "system",
        "requires": [
            ("snackbar/marksmith/ssh/home-authorized",
             "marksmith",
             "Authorize home-network SSH on this device",
             "secret",
             {"devices": ["wonderland", "agentdigital", "everland"],
              "detail": "The Settings badge stays until this device tap "
              "is done. Tap Authorize. This device publishes its login "
              "public key and writes the published peer keys into "
              "this account's authorized_keys. Do not paste a public key "
              "into Terminal: zsh will try to run it as a command. Private "
              "keys never leave the machine that owns them. everland "
              "cannot do this tap for a Mac. If everland still runs older "
              "MarkSmith, that wait belongs to Setup on everland. Safe to "
              "redo.",
              "action": "authorize-home-ssh",
              "actionLabel": "Authorize home-network SSH"}),
            ("snackbar/marksmith/ssh/home-mesh-verified",
             "marksmith",
             "Reconcile home SSH from everland",
             "secret",
             {"devices": ["everland"],
              "detail": "everland reconciles on its own when this step "
              "is tapped, and Linux may run the same reconcile without "
              "a Mac. It reads each published public key, authorizes "
              "those keys on everland, creates the everland MCP token "
              "if that token is missing, then proves login SSH. It does "
              "not write authorized_keys on wonderland or agentdigital. "
              "The step clears only when those logins succeed.",
              "action": "reconcile-home-ssh",
              "actionLabel": "Reconcile home SSH"}),
            ("snackbar/marksmith/ssh/agentdigital-login-verified",
             "marksmith",
             "Verify login SSH from this Mac to the other Mac",
             "secret",
             {"devices": ["wonderland", "agentdigital"],
              "detail": "Tap Verify. This Mac logs in to the other Mac "
              "with the live unix user from that published identity. "
              "The step clears only when that login succeeds. everland "
              "login is proved from Setup on everland after that machine "
              "is running this MarkSmith build. A public key is not a "
              "secret.",
              "action": "verify-home-ssh",
              "actionLabel": "Verify home SSH"}),
        ],
    },
    {
        # COD-2: Grok CLI is installed on wonderland, skills are mapped,
        # and inspect sees AGENTS.md + marksmith MCP. The remaining hands
        # step is grok login. agent-shells stays Linux-only so this Mac
        # is not asked for Codex/Gemini/wizolt.
        "id": "grok-shell",
        "title": "Grok shell — sign in on this Mac",
        "workspace": "wizard", "category": "system", "hosts": ["Darwin"],
        "requires": [
            ("snackbar/marksmith/agent-shells/grok-ready", "marksmith",
             "Sign in to Grok and verify inspect",
             "secret",
             {"devices": ["wonderland"],
              "detail": "Grok CLI is installed on wonderland. In Terminal "
              "on this Mac run grok login, finish the browser sign-in, "
              "then tap Verify. The check confirms Grok is authenticated "
              "and that grok inspect from MarkSmith sees AGENTS.md, the "
              "family skills, and the marksmith MCP server. Do not paste "
              "an API key into chat. Safe to redo.",
              "copyText": "grok login",
              "action": "verify-grok-ready",
              "actionLabel": "Verify Grok sign-in"}),
        ],
    },
]


def _marker(namespace: str) -> str:
    """Rotated-marker namespace: presence proves rotation, not an old copy."""
    return namespace + "/rotated-2026-12-24"


# In-page decision steps accept only these exact entries.
STEP_VALUES = {
    "snackbar/wp-operations/github-oauth/decision": {"DELETED", "NONE-FOUND"},
    "snackbar/marksmith/agent-shells/wizolt-ready": {"DONE"},
    "snackbar/marksmith/agent-shells/grok-ready": {"DONE"},
    "snackbar/marksmith/agent-shells/gemini-ready": {"DONE"},
    "snackbar/marksmith/agent-shells/codex-ready": {"DONE"},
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

    # CmMint USB restart test + Linux desktop markers: DONE only.
    "snackbar/cmmint/usb-test/reliable-stick": {"DONE"},
    "snackbar/cmmint/usb-test/write-verified": {"DONE"},
    "snackbar/cmmint/usb-test/boot-menu": {"DONE"},
    "snackbar/cmmint/usb-test/try-inspect": {"DONE"},
    "snackbar/cmmint/usb-test/return-report": {"DONE"},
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
    """Metadata only via Snackbar broker: age store on Linux, Keychain on macOS."""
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
    for story in STORIES if story["id"] == "exposed-keys-rotation"
    for req in story["requires"]
    if req[0] != "snackbar/marksmith/security/macbook-reaudit"
}
MARKER_PEER_HOSTS = ("macbook", "freddy-imac", "dell-mint")
MARKER_PEER_TAILNET = {
    "macbook": "wonderland",
    "freddy-imac": "agentdigital",
    "dell-mint": "everland",
}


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
    return {"namespace": namespace, "story": spec["story"],
            "kind": spec["kind"], "value": value,
            "host": str(record.get("host") or "unknown")[:64],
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


def marker_peers() -> list[str]:
    override = os.environ.get("MARKSMITH_MARKER_PEERS", "").strip()
    if override:
        return [p.strip().rstrip("/") for p in override.split(",")
                if p.strip()]
    return [f"https://{MARKER_PEER_TAILNET.get(host, host)}.tailc7bdeb.ts.net:8443"
            for host in MARKER_PEER_HOSTS if host != _host_id()]


def _fetch_peer_markers(base: str) -> list[dict]:
    request = urllib.request.Request(
        base + "/api/setup-stories/markers",
        headers={"Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=5) as response:
        payload = json.loads(response.read().decode("utf-8"))
    markers = payload.get("markers")
    if not isinstance(markers, list):
        raise ValueError("peer returned no marker list")
    return markers


def sync_markers(fetch=None) -> dict:
    """Pull shared markers from every peer; offline peers queue silently."""
    fetch = fetch or _fetch_peer_markers
    peers, applied, conflicts = {}, [], []
    for base in marker_peers():
        try:
            result = merge_markers(fetch(base))
            peers[base] = {"ok": True, "applied": len(result["applied"]),
                           "rejected": result["rejected"]}
            applied += result["applied"]
            conflicts += result["conflicts"]
        except Exception as exc:  # offline host catches up next sync
            peers[base] = {"ok": False, "error": type(exc).__name__}
    return {"ok": True, "host": _host_id(), "peers": peers,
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


def decorate_setup_step(story_id: str, step: dict) -> dict:
    """Attach the local command and a one-tap path when the step has none."""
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
    if out.get("proof") == "github-ssh":
        # Live local public key wins over the embedded collected
        # copy, so a future key rotation never serves a stale key.
        pubkey = _local_github_pubkey()
        if pubkey:
            out["copyText"] = pubkey
    out["command"] = setup_step_command(story_id, out)
    return out


def _story_parked(story: dict) -> bool:
    until = str(story.get("parkedUntil") or "").strip()
    if not until:
        return False
    today = datetime.now(UTC).date().isoformat()
    return today < until


def outstanding() -> list[dict]:
    out = []
    for story in STORIES:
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
            key_rel = meta.get("key")
            key_path = _local_ssh_key_for_step(key_rel) if key_rel else None
            if key_rel and key_path is None:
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
            unencrypted = bool(key_path and _ssh_private_unencrypted(key_path))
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
        # MacBook holds Feedmachine secret copies until migration to
        # Dell; never ask for local Feedmachine secrets here. The
        # step clears on a migrated marker, not on key absence: the
        # migration keeps MacBook originals, so presence alone made
        # this step unclearable.
        if _present(_cogsend_api_key("fitzroysttheatre"), "feedmachine") \
                and not _present(FEEDMACHINE_MIGRATED_MARKER, "feedmachine"):
            label = "Migrate Feedmachine secrets to dell-mint"
            out.append({"id": "feedmachine-on-dell-mint",
                        "title": "Feedmachine — hosted on dell-mint",
                        "workspace": "fitzroysttheatre",
                        "category": "system",
                        "missingSteps": [label],
                        "steps": [decorate_setup_step(
                                   "feedmachine-on-dell-mint",
                                   {"label": label, "kind": "host-action",
                                    "namespace": "",
                                    "action": "feedmachine-migrate-to-dell",
                                    "actionLabel": "Run migration to dell-mint",
                                    "detail": "Feedmachine runs on dell-mint; "
                                    "this MacBook still holds secret copies "
                                    "it needs. Run the migration from here: "
                                    "copies are hash-verified into the Dell "
                                    "age store, MacBook originals are kept, "
                                    "nothing is rotated or deleted. Safe to "
                                    "redo. Afterwards finish any Feedmachine "
                                    "steps in Setup on dell-mint."})]})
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
    steps = [decorate_setup_step(
                "collections-fst",
                {"label": label, "kind": kind, "namespace": ""})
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
            legacy = _LEGACY_STEP_NAMESPACES.get(ns)
            if (ns == namespace or legacy == namespace) and kind in (
                    "secret", "rotate-secret"):
                namespace = ns
                allowed = STEP_VALUES.get(ns)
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
                         / "Snackbar")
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
    script = (Path.home() / "Code" / "Feedmachine" / "social"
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
            "detail": "Feedmachine secrets migrated to dell-mint and "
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
    # Land name is canonical; Snackbar reuses a legacy-namespace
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
    if not jobs:
        raise RuntimeError("No local SSH private key found to encrypt")
    results = []
    for purpose, key in jobs:
        results.append(ssh_keys.encrypt_existing(home, host, purpose, key))
    return {"ok": True, "encrypted": [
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


STORY_ACTIONS = {
    "macbook-reaudit": macbook_reaudit,
    "feedmachine-migrate-to-dell": feedmachine_migrate_to_dell,
    "imac-github-ssh": imac_github_ssh,
    "verify-github-ssh": verify_github_ssh,
    "verify-tailscale-ssh": verify_tailscale_ssh,
    "store-github-token": store_github_token,
    "encrypt-local-ssh-keys": encrypt_local_ssh_keys,
    "generate-mcp-token": generate_mcp_token,
    "agentdigital-login-ssh": agentdigital_login_ssh,
    "approve-wonderland-login-ssh": approve_wonderland_login_ssh,
    "authorize-home-ssh": authorize_home_ssh,
    "reconcile-home-ssh": reconcile_home_ssh,
    "verify-home-ssh": verify_home_ssh,
    "verify-grok-ready": verify_grok_ready,
}


async def handle_story_action(request):
    try:
        body = await request.json()
    except Exception:
        body = {}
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
    """Shared markers only: namespaces, canonical values, provenance."""
    import asyncio
    markers = await asyncio.to_thread(local_markers)
    return web.json_response({"ok": True, "host": _host_id(),
                              "markers": markers})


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
        "/api/setup-stories/feedmachine-fitzroysttheatre/migrate-encryption-key",
        handle_migrate_encryption_key)
    app.router.add_post(
        "/api/setup-stories/feedmachine-fitzroysttheatre/cogsend-api-key",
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
