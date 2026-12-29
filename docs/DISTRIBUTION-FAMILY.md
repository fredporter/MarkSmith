# Distribution family: SonicScrewdriver, SnackMachine, FeedMaster, MarkSmith

Direction 2026-12-17. Status 2026-12-24: easy install is Sonic 0.1.0 —
one platform-detected GitHub Releases link (Linux `.deb` bootstrap, Mac
`.command` launcher + sha256); no release tag yet, CmMint USB gate-1
proof pending. Developer Mode tools (Muse Code) are optional, after first install. FeedMaster is
Dell-canonical (Macs: hosted-on-dell stub).

## Roles
- SonicScrewdriver: distribution mechanism. Standalone entry point and MarkSmith companion. Install, update, device library/specs, hardware revival, offline capsules. First discovery for a new MarkSmith user: sonic diagnostics, device intake, offline library, then offer MarkSmith/Snackbar install.
- SnackMachine: standalone Apple sync/clipboard/secrets. Brings new users to MarkSmith (binders) and Sonic (device/install).
- FeedMaster: standalone feeds/newsreader/social. Same funnel.
- MarkSmith: vault/binder companion, prose Reader, missions. Consumes Snackbar/FeedMaster, installed/updated via Sonic.
- SnackMachine: catalogue/install flows for snacks inside the family; Sonic installs products, SnackMachine installs snacks.

## Install/update
Sonic owns: product registry (name, repo, version, licence, channel), install receipts, update checks, rollback, device specs library, offline capsule export. No Docker: Colima runtime remains on Fred Mac (7GB, launchagent com.udos.colima) but is not a family dependency; retire when no workload names it.
Channels: stable (first stable releases, MIT public repos), dev. Private products (SnackMachine, PublishSmith, FeedMaster, wp-operations) install from private repos with user credentials, never bundled secrets.

## Funnel
Sonic standalone -> Snackbar/FeedMaster standalone -> MarkSmith binders/Reader -> PublishSmith editions, uCode modes. Each standalone works alone, links out, no shared mutable state, MCP/HTTP contracts.
