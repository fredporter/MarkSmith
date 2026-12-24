---
name: popcorn-launchd-recovery
description: Restart and repair the Snackbar Popcorn menu and MarkSmith frontend on macOS when they will not run.
---

# Popcorn launchd recovery

## Diagnose first

- Check whether the backend answers on 127.0.0.1:8484 and the frontend on 127.0.0.1:5175 before changing anything.

- Search the MarkSmith repo for stale checkout paths such as Code/uCore after any rename. Old scripts recreating an empty old folder is the tell.

- Remember macOS uses launchd, not systemd. The menu LaunchAgent label is com.udos.ucore-menu.

## Restart

- Pull the latest MarkSmith checkout on the Mac, then reinstall the agent with bash scripts/install_ucore_menu_launchd.sh from the checkout.

- Inspect the agent with launchctl print "gui/$(id -u)/com.udos.ucore-menu" and restart it with launchctl kickstart -k on the same label.

- Verify the Popcorn icon appears, the backend health endpoint responds, and the frontend loads.

## Approvals

- Check System Settings Privacy and Security for Accessibility, Automation and Input Monitoring for the menu process when the clipboard shortcut fails.

- Check Login Items when the menu does not start at login.

- Report exactly which check failed and what the launchctl output showed. Never claim a restart worked without the health checks.

## Shell access

- Use ~/workspace/scripts/mac-ssh.sh to run commands on Fred's Mac over Tailscale. Remote Login must stay on and the Muse key authorised.

- Start the backend from ~/Code/MarkSmith/backend with PYTHONPATH=. .venv/bin/python -m app, logging to ~/Code/.udos/logs/backend.log.

- Start the frontend with PATH=/opt/homebrew/bin:$PATH pnpm run dev from the checkout, logging to ~/Code/.udos/logs/frontend.log. Non-login SSH shells miss Homebrew paths.
