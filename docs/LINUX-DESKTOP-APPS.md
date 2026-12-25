# Standard Linux desktop apps (dell-mint)

Audited live 2026-12-25. Setup Story: `linux-desktop-apps` (System)
in Settings → Setup; USB boot test: `cmmint-usb-restart-test`.

## Browser split for daily ops

- **Chrome 159 — daily-ops default.** Already the xdg
  `default-web-browser` and http/https handler. Muse extension,
  Google services, Feedmachine/CogSend web work. Binary via apt
  (`google-chrome-stable`), version pinned in Depot
  `browsers/PIN.md`.
- **Firefox 162 — pinned secondary.** From the Linux Mint repo,
  never the Ubuntu snap. Feedmachine newsgroup parsing requires
  Dell Firefox; also the clean fallback browser.
- **Zen — CmMint capsule browser, optional.** Flatpak
  `app.zen_browser.zen` installed on Dell; capsule scripts still
  name `io.github.zen_browser.zen` (id drift to fix in Sonic).
  Not the default; Fred can promote it in the story step.

## Standard set (installed, verified)

| Role | App | Source |
|---|---|---|
| Browser (default) | Google Chrome 159 | apt, Depot pin |
| Browser (secondary) | Firefox 162 | Mint repo, Depot pin |
| Browser (capsule) | Zen 1.20b | Flatpak |
| Mail | Thunderbird 153.9esr, 3 accounts, default mailto | apt |
| Games | Steam, signed in | apt (`/usr/games/steam`) |
| Files | Nemo | Mint/Cinnamon |
| Terminal | GNOME Terminal | Mint/Cinnamon |
| Editor | Xed (text/plain default) | Mint/Cinnamon |
| Media | Celluloid (mp4/mp3 default) | Mint |
| PDF / images | XReader / XViewer defaults | Mint |
| Notes/vault | Obsidian 1.16.2 | Flatpak |

## Gaps (Fred's call, story step)

Missing: LibreOffice (apt candidate 24.2.7), VLC (3.0.20),
GIMP (2.10.36), VS Code. Install on Fred's tap, or leave to the
Macs. Nothing installed without that call.
