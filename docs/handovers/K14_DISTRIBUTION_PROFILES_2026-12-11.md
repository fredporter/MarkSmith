# K14 — Crypt/Drone/Tomb distribution profiles (card `2c647`)

Date: 2026-12-11 · Owner: uCore Engineering · Board: K14, physical Act-12
row kept as queue truth, semantically Wave-5 gated.

## Placement and edges

K14 belongs semantically in the Wave-5 K09 → K10 → K11 → K14 cluster, not
as executable Act-12 work. Edges recorded in
`docs/plans/UCORE_BACKLOG_DELIVERY_ORDER_2026-12-02.md` (K14 amendment):
hard **After `ec4f6` (K03)** — the selected-package/edition contract this
card distributes; hard **After `fb070` (K11)** — the distribution-ready
seed-vault package (K11 is itself hard-After `8707b` K10); hard for
closure **After `a46e5` (K09)** — human/device grant separation is
untestable until K09 lands; soft After `a80a9` (already recorded).
Sonic evidence is a hard external predecessor for the hardware leg only;
no Sonic card ID was invented. Followers: `90aa6` K12 not blocked,
`3f392` K13 and `2bff7` K15 soft consumers. **This pass does not close
K14** — closure waits on K03/K11/K09 evidence and named Sonic evidence.

## What shipped (bounded first pass, fixtures only)

- **S1 — Descriptor contract** (`backend/app/knowledge/profiles.py`,
  `ucore-distribution-profile/1`): kinds `tomb|crypt|drone`, edition
  reference (id/version/manifest digest/reader compatibility), hardware
  tier, sealed/writable, lifecycle (offline/update/recovery/decommission),
  principal kind. Human-role strings (`wizard`, `sorcerer`, `sorceror`,
  `knight`, …) are refused by name — K09 owns that axis and K14 never
  rewrites identities. Declared signatures are refused (digest-only, D2).
  Crypt without a declared recovery method is refused by name; Drone
  requires provider/owner/scopes/budgets/expiry/revocation.
  `public_metadata()` is the only advertise-safe projection.
- **S2 — Tomb adapter**: maps a validated K03 edition manifest to a Tomb
  descriptor and stages/verifies/activates through the shipped
  `editions.py` installer unchanged (tampered bytes refused before
  activation; rollback untouched). The fixture Binder compile still
  proves compilation, not deployment.
- **S3 — Crypt envelope**: per-package AES-256-GCM data key (secret-store
  pattern: HKDF-derived wrapping key, no plaintext fallback), random nonce
  per entry, private entry names sealed in an authenticated index, opaque
  entry ids in the public header. Wrong recovery key and flipped
  ciphertext bytes fail. Lost recovery = unrecoverable, stated plainly.
- **S4 — Drone conformance**: read-only `profile_descriptor()` projection
  of an existing grant (kind/scopes/expiry/revoked/last-used), refusing
  expired/revoked/disconnected grants by name; no schema change, no new
  providers, no credential in any response. Local Google-Tasks-only (D4).
- **S5 — Beacon resource refs**: additive, opt-in (default off), bounded
  `resources[]` (kind/profile_id/edition_digest/capabilities) in the mesh
  beacon; parser drops malformed/private fields; discovery grants nothing.
- **S6 — Sonic consumption**: Sonic CLI and uCode roots now resolve from
  `settings.udos_root` (no hard-coded home paths); surface copy states
  Apple Silicon → native macOS, never a Linux install, and that Sonic
  absence reports unavailable rather than fabricating success. Media
  creation/flashing stays in the Sonic repo.

## Explicitly not claimed

Signing (digest-only until an operator chooses the Ed25519 trust root,
D2); remote Drone enrollment or device principals (K09/K15); human-role
migration or the `Sorceror` spelling fix (K09, D7); live Vault/Public/
canon writes; real USB media lifecycle or dual-boot proof (Sonic board,
D5 — a named Sonic card/commit and target matrix are still owed);
Crypt payload execution (read-only content this pass); cloud publishing
or DNS. `ROLE_OPTIONS` in the frontend still lists profile names as
roles — K09 must separate them; this pass did not touch identity.

## Verification

Focused suites (see round record): `test_distribution_profiles` (12),
editions manifest/install/k5 rehearsal, `test_publish_binder`,
`test_drone_grants` (11), `test_mesh_transport` (5),
`test_runtime_device_delivery` (7), `test_identity_service`; ruff on
touched files; `scripts/check_home_path_policy.py`; `vue-tsc` exit 0
for the Sonic surface copy change. All runtime proof used disposable
tmproots/`UDOS_HOME`; no live account, canon or Sonic media effects.

## Addendum 2026-12-13 (re-verification at `22a65c42`)

Re-verification only; the bounded first pass above stands and K14 is
**not closed**. Edges re-confirmed on record (`2c647` hard-After `ec4f6`
K03, `fb070` K11, and for closure `a46e5` K09; soft-After `a80a9`
satisfied). The handed-over `ROLE_OPTIONS` item is resolved by K09:
`frontend-vue/src/stores/identity.ts` now exports only
`{Wizard, Sorcerer, Knight}` and its comment names Crypt/Drone/Tomb as
K14 device profiles; `identity.test.ts` pins the list, so the "still
lists profile names" line above is superseded. Sonic evidence: sibling
SonicScrewdriver `main` observed read-only at
`9a3845058fdcbf5c636d0fd355572be5a87284da` (2026-12-09). Its target
matrix (`REVIVAL-PLAN-2026-09.md`: first target minimal Linux base +
x86_64 UEFI; BIOS/ARM/Secure Boot/Apple Silicon need independent lanes)
maps to `HARDWARE_TIERS`: `pc-x86_64` = first lane (interactive Ventoy
menu still gated on x86_64 hardware/KVM); `apple-silicon-macos` =
native uCore host only, never a Sonic boot claim; `intel-mac` and
`arm-sbc` descriptor-legal with no Sonic boot evidence yet. No Sonic
card ID invented; `b1ecd` Phase 4 remains the candidate carrier.
Signing stays digest-only — no Ed25519 trust root has been chosen (D2).
Re-run evidence at this pin: `test_distribution_profiles` +
`test_drone_grants` + `test_mesh_transport` +
`test_runtime_device_delivery` 36 passed; editions manifest/install/K5
rehearsal + `test_publish_binder` + identity/K09 suites 99 passed,
1 skipped; ruff clean on `profiles.py`; `check_home_path_policy.py` OK;
`vue-tsc` exit 0; frontend `npm run test` 472 passed. Closure remains
gated on the board operator's disposition of `ec4f6`/`fb070`/`a46e5`
(bounded passes only) plus named Sonic hardware evidence.

