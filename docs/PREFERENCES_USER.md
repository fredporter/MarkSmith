# Preferences / User

Set 2026-12-16. Visible, hand-editable, Obsidian-compliant. No hidden folders.

```yaml
user:
  ucode_username: fredporter
  user_uid: ""      # generated once, stable across devices
  device_uid: ""    # generated per device
  timezone: Australia/Perth
  role: owner       # owner | editor | viewer | guest; per-vault override
locations:
  vault: ~/Documents/Vault
  shared: ~/Documents/Shared
  public: ~/Public
  documents_staging: ~/Documents
  code: ~/Code
  depot: ~/Code/Depot
flows:
  user_workflow: [gmail-summary, fst-baby-shark-tasks, spend-sales, librarian, weekly-edition]
  engineering_dev_flow: [marksmith, snackbar, publishsmith, feedmachine, snackmachine, ucode, wp-operations]
```

Rules: identity fields read-only via MCP; Muse never writes them without owner approval; timezone drives scheduling; role defaults user-level, overridable per shared vault; public vaults read-only for non-owners.
