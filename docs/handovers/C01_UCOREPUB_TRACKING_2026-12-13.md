# C01 — uCorePub delivery tracking (98110, first pass S0–S1)

Card: `98110`, consolidation C01 (2026-11-10 sprint). Import key
`b06a22baaa0247a982fb`. Owner: uCore-Publish. Source plan:
`docs/plans/CONSOLIDATION_SPRINT_2026-11-10.md` C01 row — "Remove fabricated
cloud success and readiness. Configured/unconfigured regression tests pass;
no invented remote receipt. Implemented, awaiting publication."

This round is uCore-docs-only and read-only toward the sibling
`~/Code/uCorePub`: no sibling edit, fetch, push, pull, branch or worktree,
and no live provider call. The fabricated-success defect lives in the
sibling (`udos_publishing/src/cloud_adapter.py`, named at
`docs/plans/REPOSITORY_ASSESSMENT_2026-11-10.md:42`); this handover records
whether it still exists there and whether uCore's side stays fail-closed.
It does not fix the sibling and does not close `98110` from uCore PRs alone.

Pinned uCore revision for this pass:
`cc50b28c111bec0a96933184d0113163dcd59a84` (clean `main`, one worktree).
Verification timestamp: 2026-12-13T10:44:19Z.

## S0 — pin and inventory (read-only)

| Item | Observed 2026-12-13 |
|---|---|
| Sibling HEAD (local) | `890fa15deb8e856afdd4bac6250e1382c877512c` ("Use renamed wp-operations and shared SSH configuration outside checkouts", 2026-12-13), branch `main`, working tree clean |
| Remote parity | `git ls-remote origin HEAD` = `890fa15…`; local `origin/HEAD` and `origin/main` both `890fa15…` — **local = remote** (read-only `ls-remote`; no fetch performed) |
| Manifest `~/Code/uCorePub/ucore-extension.json` | `id: ucore-publish`, `kind: plugin`, `api_prefix: /api/publishing`, `version: 0.1.0`, `optional: true` — matches register row (`docs/EXTENSION_REGISTER.md:27`: plugin, `/api/publishing`, deps `none`, capability `publishing_mirror`) and `config/capability_requirements.json:51-57` |
| C01 pinning commits | `d66ec6c48d0a38b666b74e25a8c34c9989a1c285` (2026-12-10) → `3a887ba` → `392e7a6befc17b41ecc601691c856093362e1469` (2026-12-11, "pin C01 transport and acknowledgement boundaries"); manifest identical at `392e7a6` and at HEAD. HEAD has since advanced by edition/host work only (15 commits, none touching `cloud_adapter.py` or its tests since `392e7a6`) |
| Feed codec / compiler | `udos_publishing/src/feed_codec.py` present since `455e696` (2026-11-16); manifest-driven `rewrite_wiki_links` at `udos_publishing/src/edition_links.py:75`, used by `compiler.py:37`. Presence in sibling source recorded; install/discovery from this checkout is separate (next row) |
| Discoverability here | `udos_publishing` is **not importable** from the uCore repo root or `backend/`, and no `ucore-publish` exists under `$UDOS_HOME/extensions/` (only `ucore-google`, `ucore-mac`). `validate_extension_manifests.py` discovers those 2 alone — the bounded sibling proof is this table, as recorded for C04 |

Recorded non-blocking caveat (not register drift): the sibling's
`pyproject.toml`/`package.json` declare package version `0.2.0` while
`ucore-extension.json` declares `0.1.0`. This mismatch predates this pass
(it is present at `392e7a6` too), the register records neither package
version, and `check_extension_register.py` does not compare it. Recorded
here for the Publish owner; it does not block the S0 manifest match and
no register cell is changed for it.

Live-board labels/columns/full IDs: the uFlow task store reachable from
this checkout contains no `98110`/`b06a22ba…` task file, so live Act
numbers could not be confirmed in this round. Prior records cite both
"Act 16" (live board supplied to the planning pass) and "Act 24" (13 Dec
`60bc8` amendment). Per the established precedent, this work records
edges only and moves no rows; the board operator confirms live
labels/columns/full IDs (notably `98110`, `a80a9`, `ec4f6`, `fdf6b`,
`38478`, `60bc8`, `c843c`, `f1185`) before creating any edge.

## S1 — configured/unconfigured regression verification

The sibling adapter takes configuration by constructor injection
(`endpoint`/`username`/`app_password`/`enabled`), not from environment
variables — there is no env-var configuration surface in
`cloud_adapter.py` to set or unset. "Configured" and "unconfigured" are
therefore exercised by the owner's own tests, which construct both modes
and mock the transport (`build_opener` patched; no live provider call).
An ambient-env run was also made and changed nothing, confirming the
adapter ignores ambient provider variables.

Sibling code inspection (`udos_publishing/src/cloud_adapter.py` at
`890fa15`; the assessment's `remote_id 1001` fabrication is gone):

- `grep '1001'` → **0 hits**. The old unconditional
  `success:true / live / remote_id 1001` return no longer exists.
- Exactly one `success: True` remains (line 154), reachable only after a
  real opt-in HTTPS POST (`build_opener(_NoRedirect()).open(..., timeout=15)`)
  returns HTTP 201 with a bounded JSON body whose `id` is an `int >= 1`
  and whose `status` matches the requested status.
- Unconfigured or not-enabled → `success: False`, `mode: scaffolded`,
  `error: remote_publishing_unavailable`, **no `remote_id`**.
- Configured-but-not-enabled `get_status()` → `configured`/`scaffolded`/
  `ready: False`, and never probes the provider.
- Non-201, invalid/missing remote id, status mismatch, oversized body,
  redirects, transport failures and 4xx (except 408/429) all return
  `success: False` with no invented receipt.

Sibling test runs (read-only; `PYTHONDONTWRITEBYTECODE=1`,
`-p no:cacheprovider`; sibling tree still clean afterwards):

```text
python3 -m pytest tests/ -q -p no:cacheprovider
41 passed, 59 subtests passed in 0.07s

env -i PATH="$PATH" HOME="$HOME" python3 -m pytest \
  tests/test_cloud_adapter.py -q -p no:cacheprovider
25 passed, 53 subtests passed in 0.04s        (unconfigured ambient env)

WORDPRESS_URL=https://example.invalid USERNAME=publisher \
  APP_PASSWORD=fixture WP_ENABLED=1 \
  python3 -m pytest tests/test_cloud_adapter.py tests/test_publishing.py \
    tests/test_feed_codec.py -q -p no:cacheprovider
32 passed, 56 subtests passed in 0.05s        (ambient env set; adapter ignores it)
```

`tests/test_cloud_adapter.py` has 25 tests; the configured/unconfigured
core includes `test_unconfigured_status_is_scaffolded_and_not_ready`,
`test_dry_run_publish_when_unconfigured`,
`test_configured_adapter_remains_unavailable` (configured, not enabled →
unavailable, no `remote_id`),
`test_unconfigured_and_unenabled_publish_never_sends_or_succeeds`,
`test_opt_in_posts_to_selected_site_with_numeric_taxonomy` (mocked 201 →
`remote_id 27` from the mock body, not invented) and
`test_success_requires_valid_201_acknowledgement`. No live WordPress
provider was contacted in any run.

### uCore-side pins (fail-closed, unchanged)

```text
python3 -m pytest backend/tests/test_publish_binder.py \
  backend/tests/test_binder_api.py backend/tests/test_binder_engine.py \
  backend/tests/test_extension_register.py \
  backend/tests/knowledge/test_editions_k5_rehearsal.py -q -rs
41 passed in 0.50s
```

Verbatim composition: `test_publish_binder.py` 5 passed (the plan's
closeout "six publishing tests" could not be located as a sixth test in
`test_publish_binder.py`; the sixth historical pin is not assumed here),
`test_binder_api.py` 4 passed (including the non-`local_static` cloud
target → HTTP 400 "Cloud publishing requires a configured publisher" at
`binder_api.py:371-374`), `test_binder_engine.py` 11 passed,
`test_extension_register.py` 16 passed.
`backend/app/api/user_workflow.py:882` still returns HTTP 503 ("Feed
import requires the uCorePub feed codec") when the codec module is
absent — inspected at source; no existing uCore test pins the 503
directly (the feed lanes skip instead, below), and no new test was added
because the sibling suite above now pins the codec itself.

Feed lanes recorded **as skips owed by `98110`**, never as passes:

```text
backend/tests/knowledge/test_editions_k5_rehearsal.py  -> 4 passed, 1 skipped
  SKIPPED test_k5_feed_reimport_needs_ucorepub_codec:
  "feed re-import evidence owed by 98110 C01 (uCorePub codec absent)"
backend/tests/test_shared_markdown_intake.py           -> feed lane skipped
  (test_saved_feed_retry_and_revision: importorskip udos_publishing.src.feed_codec)
```

The codec source exists in the sibling (S0) but is not installed into
this checkout's import path, so both lanes correctly skip here. That
install/discovery gap is the K5/`ec4f6` remainder, not a C01 regression.

### Verdict for S1

Acceptance core **satisfied in the sibling and fail-closed in uCore**:
configured/unconfigured regression tests pass in both modes (mocked
transport, no live call), and no invented remote receipt remains —
`remote_id 1001` has 0 hits, the sole `success: True` requires a valid
201 acknowledgement, and unconfigured/not-enabled paths return explicit
unavailable with no receipt fields. Because S1 is green, work proceeds to
S2–S4. Had the fabrication still been present, this pass would have
stopped and escalated to the uCorePub owner board (D4) with no CP1 pass
claimed.

## Not claimed here

- `98110` closure itself: the closure standard (sibling SHA + S1 tests +
  remote parity vs uCore PRs #43/#46 alone) and live-board confirmation
  are operator decisions recorded in the plan/backlog addenda (S2–S4).
  This handover supplies the sibling-evidence side of that standard; it
  does not take the board disposition.
- Live WordPress delivery qualification, live-host 200s
  (udo.guide/udo.place), canonical-tag/withdrawal/cache behaviour
  (Row 4, via `98110` closure / `ec4f6` / `60bc8`).
- Feed re-import execution in uCore (K5 gate, `ec4f6`): codec present in
  sibling source, not installed here; lanes skip as recorded above.
- The sibling package-version `0.2.0` vs manifest `0.1.0` mismatch
  (recorded above for the Publish owner; no change made from this card).

