# A03 / C06 handover — offline reading-pack application (40b08)

Date: 2026-12-13 · Scope: package the reviewed offline reading-pack from
existing working code; preview, execute, inspect actual output, link result
to Binder, repeat safely, uninstall without deleting user output. On `main`
in the primary checkout; local commits, not pushed (round instructions).

## What shipped

| Subtask | Files | Proof |
|---|---|---|
| S1 packaging + catalogue | `packaging/offline-reading-pack/{Dockerfile,app/reading_pack.py}`, `config/app-catalogue.json` (+ Depot artifact `offline-reading-pack-1.0.0.tar.gz`, digest `8b755678…`, 2306 B) | `check_app_catalogue.py` exit 0 with the real Depot present; packager host-checked deterministic (same input → identical manifest bytes, private notes excluded) |
| S2 preview + uninstall | `installer.preview`/`uninstall`, `GET /{id}/preview`, `DELETE /{id}` | `test_app_installer.py` — preview matches/tampered, uninstall moves tree aside + receipt, preserves run output and Depot artifact byte-for-byte, repeat `already_removed`, host-provided refused; committed-catalogue test updated for the new first entry |
| S3 Binder adoption | `backend/app/services/app_catalogue/adoption.py`, `POST /{id}/runs/{run_id}/adopt` | `test_app_adoption.py` (3) — completed-only, receipt re-verification, provenance via `attach_source_to_binder`, repeat `already_adopted`, 400/404/409 API mapping |
| S4 Snackbar client | `SnackbarAppsPanel.vue` (+ tests) | 13 vitest passed; `vue-tsc` exit 0. Preview/Uninstall/Adopt controls; verbatim refusals |
| S5 live proof + docs | `test_offline_reading_pack_docker.py`, guide/spec/sprint evidence | **1 passed** on the operator machine (Docker 29.2.1): preview → install → real container run packing a Vault note → inspected `index.md`/`manifest.json` bytes → Binder adoption → deterministic repeat run → uninstall preserving adopted output |

Checkpoints (local commits, not pushed): `27aa9948` S1 · `38ac4fb7` S2 ·
`5ae5cde6` S3 · `65ebc5d4` S4 · (S5 this commit).

## Contract summary

- `offline-reading-pack` is the first reviewed `application` with a runnable
  `execution` block: digest-pinned maintainer-built image
  `ucore-offline-reading-pack@sha256:3e50cab2…`, argv entrypoint
  `/usr/local/bin/offline-reading-pack`, `input` ro `/data/in` → `output` rw
  `/data/out`, network `none`, no credentials, bounded limits. The executor
  never pulls; an absent image/daemon stays fail-closed 409 (A02 unchanged).
- The packager is stdlib-only existing-transform code: Markdown notes are
  copied verbatim, `private: true` front matter and non-Markdown files are
  skipped with reasons, and `index.md` + `manifest.json` (per-file
  sha256/bytes) are written deterministically — no timestamps, sorted paths —
  so repeat runs are byte-identical and safe.
- Preview is a pure read: artifact presence + digest/size vs catalogue,
  install/staging roots, state/blocking, execution contract and declared
  writes. It writes nothing (tested).
- Uninstall moves `UDOS_HOME/apps/<id>` to a visible
  `<id>.uninstalled-<stamp>` sibling with `uninstall-receipt.json`. It never
  deletes children, never touches `runtime/apps` run dirs, Binder documents
  or the Depot artifact. Host-provided/skill entries keep the honest 501.
- Adoption copies only receipt-verified outputs of a `completed` run into
  `<binder>/docs/offline-reading-pack/<run_id>/`, records provenance in the
  Binder's own `sources.json`, and is idempotent per file.

## Operator notes

- Image provisioning is a maintainer step, recorded in
  `packaging/offline-reading-pack/Dockerfile`: `docker build -t
  ucore-offline-reading-pack:1.0.0 packaging/offline-reading-pack`, then pin
  the inspected digest in the catalogue. A04 (downloading) owns distribution.
- `docker` is host-provided (`config/host-tools.json`), so the catalogue gate
  refuses it as a `requirements.host_tools` entry on this depot release; the
  executor's daemon preflight is the runtime gate (fail-closed, core reading
  unaffected). This is recorded in the entry's `note`.
- The Depot artifact and manifest entry live in `~/Code/Depot` (outside this
  repo, per the workspace contract) and were added with their digests in this
  round; the artefact is reproducible from `packaging/` sources.

## Deferred (out of this card)

Image/artifact downloading and distribution (A04) · signed images (digest-only
until an Ed25519 trust root, D4 inherited) · scheduled/unattended runs
(`791b3`) · uCode client · multi-run concurrency · retiring the legacy fake
`ContainerManager` · catalogue-wide `uninstall_effects` wording for skills
(A06 already covers skill entries).

## Checks

```
backend/.venv/bin/python -m pytest -q tests/test_app_installer.py tests/test_app_catalogue.py
        tests/test_app_runs_api.py tests/test_app_runs.py tests/test_app_adoption.py
        tests/test_offline_reading_pack_docker.py tests/test_app_executor_docker.py
python3 scripts/check_app_catalogue.py scripts/check_home_path_policy.py
        scripts/check_documentation_guides.py scripts/audit_duplicate_routes.py
cd frontend-vue && npm run type-check && npm run test
```

Final results are recorded in the round summary; any red belongs to the
pre-existing baseline, not this card (verified by running the pre-existing
suites at the pinned revision before edits where applicable).
