# b229c Phase 4 — Depot, Sonic and Teletext qualification (`b1ecd`)

Fixture-only qualification of the Depot machinery on a disposable
`SONIC_DEPOT_ROOT`. No host installation, no boot media writes, no
publication, and the live `~/Code/Depot` / Wizard-owned
`distribution_catalogue.json` were never written: every run builds its own
2081d-format fixture (id-keyed `depot_manifest.json` entries with
`kind/version/file_name/relative_path/sha256/size_bytes/upstream_url/added_at`,
the shape `scripts/depot_adopt.py` writes) in a temp root and drives the
existing `depot_drill` / `depot_coverage` / app-installer seams against
fixture copies. Owner: uCore Engineering. Commits on `main`: CP1+CP2
`d65627dc` (script + tests), CP3 `e5bef81c` (Teletext), CP4 this document.

## Evidence — named checks (`scripts/depot_qualify.py`)

Receipt schema `ucore.depot.qualification/1` (the `ucore.depot.check/1` shape:
`{schema, at, manifest_sha256, artifacts[{id,status}], checks[{name,status,detail}], ok}`),
written into the fixture Depot's `receipts/`. Full run at
`/tmp/b1ecd/depot/receipts/depot-qualification-20261213T232325Z.json`
(copied to `/tmp/b1ecd/receipt.json`, sha256
`81045bfe2667da42854b3fe6239eca91e12d17daff37b592deff254e9df28ad5`;
manifest sha256 `0b6012de6f3ea433415ba4dfb50bf3a30d795b6fd9f8afe2847887fba66b4e72`).
Host `darwin-arm64`, interpreter `backend/.venv/bin/python`.

| Check | Result | Proof |
|---|---|---|
| provenance | pass | `upstream_url` + full 64-hex sha256 pin + `added_at` on every fixture artifact. Signature verification honestly **`none`** — the repository is digest-only (K14 profiles are explicitly digest-only, no Ed25519 root); Phase 4 records digest-pinned provenance, it does not invent a signature scheme. |
| digest | pass | File sha256 == manifest pin for demo + deps; `depot_drill.restore` unpacks the tarball (`unpacked 1 file(s); content readable`). |
| corrupt_rejected | pass | Flipped-byte copy refused by name (`digest mismatch: manifest 598f2a5f54ba file e8653f23de18`), `verified=False`, zero files extracted. |
| architecture | pass | `qualify-demo-linux-x86_64` on this `darwin-arm64` host → named refusal before extraction; host-matching artifact accepted. |
| offline_completeness | pass | `depot_drill.network_costs` empty; `depot_coverage` ok (3 artifacts ↔ 3 fixture-catalogue capsules ↔ 2 host-tool providers). The `--missing-dependency` fixture fails this row by design and exits 1. |
| duplicate_safe_retry | pass | Rebuilding the fixture is byte-identical: same manifest sha256, same payload digests, no duplicate entries. |
| rollback | pass | App installer v1 → v2 → `rollback()` restores the v1 payload bytes (byte-level; status ready, v2 tree retained). |
| receipt | pass | Receipt file written with manifest sha256 + per-check rows. |
| **physical Mint boot gate** | **blocked** | No hardware session in this round; no boot media written. Sonic's `provision`/`flash` destructive gates untouched. Recorded `blocked` in every receipt (`mint_boot_gate`). |

Negative fixtures, all observed: `--corrupt-fixture` → exit 1 (digest row
fails by name); `--missing-dependency` → exit 1 (offline row names the gap).
Happy path exits 0.

## Teletext P600–P609

S0 confirmed the gap: on a ready catalogue, `renderVaultTeletextPane` fell
back to “Loading Sonic catalogue” for any page
`TeletextPageProvider.resolvePage` could not resolve. Fix (CP3):
`sonicTeletextFallbackLines(page, state, hasPage)` in
`frontend-vue/src/surfaces/ucode/teletextCatalogue.ts` — pure, unit-tested —
returns an **UNVERIFIED** page (never “loading”, never absent) when the
catalogue is `ready` and the page is missing/corrupt; loading/unavailable
fallbacks unchanged while not ready; a resolved page defers to the provider.
`UCodeSurface.vue` routes its inline fallback through the helper
(`isSonicCataloguePage` moved into the helper module, same 600–609 predicate;
template/menu unchanged). Sonic's catalogue generation in its own repo was
not touched. Vitest: 9 tests in `teletextCatalogue.test.ts` (600/601/605/609
unverified, present-page null, non-catalogue null); `vue-tsc` exit 0.

## Commands (reproduce)

```bash
backend/.venv/bin/python scripts/depot_qualify.py                       # exit 0, 8 pass rows
backend/.venv/bin/python scripts/depot_qualify.py --corrupt-fixture     # exit 1 by design
backend/.venv/bin/python scripts/depot_qualify.py --missing-dependency  # exit 1 by design
backend/.venv/bin/python scripts/depot_qualify.py --keep --fixture-root /tmp/b1ecd/depot
backend/.venv/bin/python -m pytest backend/tests/test_depot_qualify.py \
  backend/tests/test_cronova_qualify.py backend/tests/test_depot_adopt.py \
  backend/tests/test_depot_coverage.py backend/tests/test_depot_reconcile.py \
  backend/tests/test_nanocoder_depot_resolution.py backend/tests/test_app_installer.py -q
python3 scripts/check_home_path_policy.py
```

Suite state is delta-vs-baseline (known pre-existing failures per
`B229C_MERGE_11_BRANCHES_2026-12-11.md`): focused depot/installer set green
(83 passed); full-suite delta recorded in the completion marker.

## Deferred (explicitly not this card)

Physical Mint boot/provisioning session (own operator session, Sonic
destructive gates); cryptographic signature verification (needs a pinned-key
design follow-up); generalising `depot_check.sh`'s hard-coded Sonic CLI path
(its receipt *format* was reused; its `sonic depot verify` leg is not run
against the fixture); any change inside SonicScrewdriver's catalogue
generation; Vendor→Depot cutover (6d717 M1/M4); folding into the Phase 5
matrix (`63899` owns that). Marker semantics per operator decisions D1/D2
were not supplied in this session: the fixture checks pass and the Mint gate
is recorded blocked inside a `complete` marker — the recommended reading
from the Phase 4 plan.

## Marker

`$UDOS_HOME/runtime/rounds/b229c/b1ecd.json` (outside the repo), schema
`ucore.phase.result/1`, chain `b229c`, card `b1ecd`, status `complete`,
`sha` = the CP4 commit carrying this document, evidence = the repository
paths below.

