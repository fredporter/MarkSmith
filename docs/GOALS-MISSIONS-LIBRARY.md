# Goals, Missions, Library

- Muse goals align with User missions/objectives: one mission = one binder = one goal, same uid.
- Library aligns with Vault docs: Vault is source of truth, Library is the reader/index over Vault.
- Social media assets referenced, not copied: feed items reference Vault/binder asset uids and external media URLs, carousel order preserved.
- Workspaces: fredporter, fitzroysttheatre, wizard. Goals/missions carry workspace uid.

## Binder kind: Mission or collection

- A binder is a **collection** of information by default. It becomes a
  **Mission** only when configured in the binder itself: `mission:
  {title, goal, muse_goal_uid?}` in `binder.json`, or `mission:`/`goal:`
  frontmatter in `BINDER.md`. Records expose `kind`, `has_mission`, `mission`.
- Mission Control lists only binders with a Mission (plus legacy mission
  records). Collection binders stay in the binder sidebar/choices.
- Creating a new Mission can add it to an existing binder (PATCH
  `/api/binder/{id}/mission`, materials stay put) or create a new binder
  carrying the mission config from the start.
- Muse goals sync to binder Missions by `muse_goal_uid`, never duplicated.
  **Dev Tasks are excluded from Muse goal lists**; they stay in the Wizard
  workspace.

## Hosts, vaults, tasks

- Vault is per-host: Dell `~/Vaults/User` (UnionFS retired), Mac
  `~/Documents/Vault`. Library indexes the local vault; missions/binders
  sync by UID, never duplicated per host.
- Developer Mode is in Settings (Wizard workspace); user tasks and
  developer tasks are hidden from each other. Dev Tasks stay in the
  Wizard workspace and out of Muse goal lists (above).
