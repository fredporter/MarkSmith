# Depot NanoCoder pilot evidence — 2026-12-14

Card `[6d717]` Visible delivery depot and local storage cleanup, Pass 1 =
Milestone 3 pilot (uCore-only, reversible). Commit pipeline on `main`:
`455a32a0` (installer resolution + tests), `527bd9ab` (depot_adopt consistency
+ host-tool pin), this handover (CP3).

## Decision basis

No operator decisions D1–D10 were recorded in this round; the pilot follows
the plan's recommended defaults, each reversible:

- **D2/D3** — ids as already registered in the live Depot manifest:
  `nanocoder` (tarball) and `nanocoder-npm-cache` (deps bundle). No new ids.
- **D4** — installer seeds the legacy cache only (`npm pack` unchanged);
  Depot registration stays with Sonic / `depot_adopt`. Nothing was registered,
  moved, or deleted by this pilot: both artifacts were already in the Depot.

## What changed

1. `scripts/install_nanocoder.sh` resolves the retained tarball and the deps
   bundle **Depot-first** (`SONIC_DEPOT_ROOT`, default `~/Code/Depot`):
   manifest lookup (flat or `{"artifacts": …}` wrapped), manifest sha256/size
   must agree with the reviewed pins (`EXPECTED_SHA256`, `EXPECTED_DEPS_*`),
   relative path only, realpath must stay inside the Depot root. Pin
   disagreement, registered-but-missing, or escape is a hard refusal (exit 1)
   — no silent fallback past a suspicious Depot entry. When the Depot does
   not carry an artifact, the legacy `UDOS_HOME/vendor/artifacts/nanocoder`
   cache is used with a loud warning. New `--resolve-only` prints lane +
   digests after full verification (bytes checked again) and exits 0/1/3.
   `verify_archive` now takes the resolved path; call sites updated.
2. `scripts/depot_adopt.py`: `DEFAULT_DEPOT` honours `SONIC_DEPOT_ROOT`
   (matching every other depot script); receipts root honours `UDOS_HOME`
   (fallback `~/Code/.udos/receipts` preserved when unset); manifest and
   catalogue writes are atomic (temp file + `os.replace`, the
   `backend/app/core/artifact_store.py` pattern), so an interrupted adoption
   never truncates the manifest.
3. `config/host-tools.json`: `nanocoder` gains `version`/`installed_version`
   1.30.0 and a note naming the installer pin, the Depot-first lane, the
   legacy fallback, and that patches live in `vendor/patches/`.

## Pilot evidence (this Mac, 2026-12-14)

| Check | Result |
|---|---|
| `install_nanocoder.sh --resolve-only` (default env) | exit 0; Archive lane **depot**, Deps lane **depot**; sha256 `ba932320…` / `d7c9223d…` verified against pins |
| Full offline install into tmp `UDOS_HOME` (`/tmp/nanocoder-pilot-udos`, since removed) | `Installed NanoCoder 1.30.0`, artifact line `(depot lane)`; 351 packages from the Depot deps bundle; both reviewed patches applied; installed `--version` → `1.30.0` |
| `pytest` (installer contract + depot resolution + adopt + coverage + reconcile) | 56 passed |
| `depot_coverage.py --json` (live Depot) | **zero nanocoder errors** — the `depot:nanocoder` error flagged in planning is cleared; 2 pre-existing unrelated errors remain (`offline-reading-pack-1.0.0`, `udos-mcp-2.0.0` have no catalogue capsule) |
| `depot_reconcile.py` | 31 entries · 82 covered · 17 ignored · **0 undeclared** |
| `depot_check.sh --no-drill` | FAILED only via those same 2 coverage errors; drill skipped by flag |

Sizes (categories only): Depot tarball 1,349,964 bytes; Depot deps bundle
79,618,918 bytes; legacy cache still present at 77 MiB (untouched — the pilot
proves consumption, not retirement). Install tree under tmp home: 287 MiB.

Reproduce: `UDOS_HOME=<tmp-empty> scripts/install_nanocoder.sh --offline`
with `SONIC_DEPOT_ROOT` unset (defaults to the visible Depot).

## Fallback and rollback

- **Fallback:** if the Depot manifest lacks `nanocoder`, the installer warns
  and uses `$UDOS_HOME/vendor/artifacts/nanocoder/…` exactly as before.
  `--offline` with neither lane exits 3; online mode seeds the legacy cache
  via `npm pack` (unchanged).
- **Rollback:** `git revert` the three checkpoint commits. No data moves:
  the legacy cache was never deleted, the Depot was never written, and
  `--uninstall`/`--replace` retire/rollback semantics are unchanged (the
  retired copy is kept unless `--purge-retired`).

## Tests added

- Contract asserts: Depot-first markers, pin-agreement before use,
  containment, loud fallback, seeding unchanged.
- `test_nanocoder_depot_resolution.py`: corrupt bytes, id repoint, path
  escape, registered-but-missing, missing manifest (exit 3), wrapped
  manifest; happy paths copy the real pinned bytes when present.
- `test_depot_adopt.py`: atomicity (no temp debris; interrupted write keeps
  the previous manifest), env-steered defaults.
- `test_depot_coverage.py`: nanocoder pin completeness in host-tools.

## Deferred (not this pass)

Sonic serve fix (M2, `b1ecd` owns platform qualification), Vendor→Depot
cutover and storage cleanup (M1/M4 — no deletions made or approved here),
Cline/Ollama isolated trial (M5), second-owner pilot artifact (only after
this pilot — now satisfied as the gating condition). Board edges proposed in
planning (§2) are operator-recorded, outside this repository.
