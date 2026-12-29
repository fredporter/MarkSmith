---
name: apple-snacks
description: Operate MarkSmith for Mac Apple snacks — Shortcuts, Apple Intelligence, iCloud-owned PIM, and Keychain secrets — on wonderland and agentdigital.
---

# Apple snacks

Use this on MarkSmith for Mac. Apple snacks, Shortcuts, Apple
Intelligence, and iCloud stay on the Macs.

## Role

- iCloud owns Mac Documents and Shared. MarkSmith does not sign into
  iCloud separately.
- Shortcuts and Apple Intelligence are Mac snacks. Writing and
  summarise prefer Apple Intelligence.
- M4+ local-model work is gated: `agentdigital` has `apple-m4-plus`.
  `wonderland` has Apple snacks and iCloud without that gate.
- Secrets stay in the SnackMachine Secret Store (Keychain on Mac). Never
  print values.

## Live checks

- `GET /api/modules` on a Mac lists `apple-snacks`.
- `GET /api/product-role` reports `mac`.
- Ollama addon appears only where the device has `apple-m4-plus`.

## Docs

- `docs/PRODUCT_ROLES.md`
- `docs/DEVICE-MODULES.md`
- `config/model-policy.json`
