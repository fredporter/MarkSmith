# Skills/Agents/Feeds Registry
GET /api/registry
Skills separated: Device Skills (Snackbar), Workflow Skills (Workflow/User), Dev Skills (Wizard/Advanced).
Agents: Cronova Wizard agents. Feeds: Feedmachine owner, workspaces fredporter/fitzroysttheatre/wizard.
Secret store: Snackbar owner; MarkSmith consumes via snackbar.secrets broker (namespaces snackbar/marksmith/*, names-only index). Legacy encrypted file auto-migrates on load in a GUI session, else read-only fallback with migration_pending status; writes fail closed.
