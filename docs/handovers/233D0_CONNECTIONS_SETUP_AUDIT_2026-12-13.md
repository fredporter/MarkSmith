# 233d0 — Connections & User Setup: verification-and-gap-closure audit (S0–S3)

Pinned revision `7a0042c49a749a9deb710cd22750b96bcd93017d` (`main`, clean at
start). Mode: the plan's verification-and-gap-closure audit (K05 pattern), not
fresh Act-16 implementation. No new store, scheduler, provider, schema or
service. `UCodeSurface.vue`, `store.py` schema and `capabilities.py`
qualification text untouched.

## S0 — Decision gate + evidence disposition

Recommended defaults adopted (no answers attached at act start; per
K04/K05/K08 precedent):

- **D1 Placement:** Reference/closeout-audit (edges-only, no rows moved) —
  see delivery-order amendment (S6). Fallback if an Act umbrella must be
  retained: after `60bc8`, closeout audit only. Not recommended.
- **D2 Scope ceiling:** fixture-only verification, `qualified: False`
  unchanged, no live pilot this round.
- **D3 Google Notes:** accept unsupported + Snackbar handoff as truth.
- **D4 Gmail body:** accept metadata+snippet, 200/label cap, as recorded
  limitation.
- **D5 Setup truth:** accept Ollama step 5 and required seeded location.
- **D6 Scheduler truth:** accept Apple-only scheduled / Google manual.
- **D7 Copy-fix ownership:** include the "Settings → Feeds" string fixes in
  S5 (bounded, one concern).
- **D8 Live-pilot inputs:** follow-on only (AV-03); not needed here.

### Recount (Nov-09 numbers are stale)

| Suite | Nov-09 claim | At `7a0042c` |
|---|---|---|
| Focused backend set (plan §6) | 51 passed | **133 passed** (`test_connection_collection`, `test_connection_providers`, `test_connections_api`, `test_connection_feed_projection`, `test_k04_snackbar_sync_proof`, `test_k05_reconciliation`, `test_setup_location`, `test_secret_store`, `test_api_secrets`) |
| Identity-story contract | 7 passed | covered by the set above + `UserSetupSurface.test.ts` 5 passed |
| Frontend setup/OAuth | draft-resume 1 | **7 passed** (`UserSetupSurface.test.ts` 5 + `OAuthSettingsPanel.test.ts` 2) |
| Capability matrix | — | exit 0 ("matches the declared adapter contract") |
| `qualified` | — | `False` everywhere (`capabilities.py:267,279`) — unchanged |

### Disposition table (doc clause → code → test)

| Doc clause | Code | Test evidence | Disposition |
|---|---|---|---|
| `/setup` StoryWizard, per-profile draft resume, commit on Finish | `UserSetupSurface.vue`, `connections_api.py:setup()`, `story_store.py` (profile-separated `identity-story-<hash>.json`), router home guard `router/index.ts:342-351` | `UserSetupSurface.test.ts` (5), `test_setup_location.py` | shipped-truth-evolved (D5: step 5 = Ollama; location seeded+required) |
| Home until completed/deferred; deep links usable; Settings revisit | router guard; "User Setup Story" in `SystemSurface.vue` | setup tests green | shipped |
| No GPS / clock daemon / OS tz change | host tz seed only | `test_setup_location.py` | shipped |
| Google PKCE, one-use state, loopback `127.0.0.1:<port>` never Host-derived | `google_auth.py start/finish/access_token` | `test_connection_providers.py` (`_PENDING`, finish/start) | shipped |
| Per-connection encrypted refresh tokens `CONNECTION_GOOGLE_<id>`; legacy global tokens not reused | `google_auth.py:74`, `secret/store.py` fail-closed | `test_secret_store.py`, `test_api_secrets.py` | shipped |
| OAuth aliases `GOOGLE_OAUTH_*` primary, `GOOGLE_CLIENT_*` aliases | `google_auth.py:90-115` | `test_oauth_settings_never_returns_credentials` | **genuine gap (S2)** — env secret skipped primary alias; fixed S2 |
| Presence-only OAuth endpoint; blank secret preserves; different `client_id` rejected; AES-GCM-absent save blocked | `oauth_settings()`, `OAuthSettingsPanel.vue` | `test_oauth_settings_never_returns_credentials`, `OAuthSettingsPanel.test.ts` (2) | shipped |
| Apple native, explicit-only, begins disabled | `apple.py` JXA on discover/pull/push only | `test_connection_providers.py` | shipped |
| Scheduler polls enabled w/ bounds/backoff/isolation | `maintenance_scheduler.run_cycle` → `engine.sync_due_connections()` (Apple only) | `test_connection_collection.py`, `test_k05_reconciliation.py` | shipped-truth-evolved (D6) |
| Lists/groups primary; stars/VIP/colour flags; flag-task opt-in; Gmail flag→custom-label; Apple one-flag | `store.configure()`, `reconcile.selected()`, `engine.flag_task()`, `providers.py` | collection/providers/K05 sets | shipped |
| Gmail metadata/body; Google Notes = Drive Markdown | `providers.py:218-252` (`format=metadata`, snippet body `[:200]`); notes unsupported → Snackbar handoff | `test_connection_providers.py` | **divergence (D3/D4)** — accept as truth, addendum S4 |
| Apple rich Notes guarded; deletions never propagated | `apple.py` guards; capabilities `delete: False` | providers/K05 sets | shipped |
| Replicas, three-way reconcile, duplicates suggest-only, uncertain creates journalled, ETag/`If-Match` | `reconcile.py`, `store.py`, `engine.py` | K04+K05 sets (133 total incl. above) | shipped |
| Vault notes (profile-hash), uFlow tasks, feed projection; promotion/flag tasks | `engine._sync/project/project_feed`, `connections_api.py` | feed-projection + K05 sets | shipped |
| Ownership/removal paths (db, identity, vault, tasks, feeds, SecretStore; disable vs disconnect) | `settings.data_dir`, `udos_home/identity`, `vault_root/Connections/<hash>` | collection/api sets | shipped |
| Guides + owned `backend/.venv` + AES-GCM | `QUICKSTART.md`, `GOOGLE_OAUTH_SETUP.md`, K08 guides; `check_backend_environment.py` | env check exit 0 via `backend/.venv/bin/python` | shipped |

### Divergences (§2 of plan) — dispositions

1. **Google Notes** — shipped-truth-evolved (D3). Drive adapter deferred.
2. **Gmail body** — shipped-truth-evolved (D4). Full-body deferred.
3. **Setup step 5 / location** — shipped-truth-evolved (D5).
4. **Scheduler** — shipped-truth-evolved (D6).
5. **Copy drift ("Settings → Connections")** — genuine small gap (D7 → S5).
6. **Live qualification** — deferred to operator/AV-03 (D2/D8). Incremental
   cursors remain full scans, as the doc admits.

## S1 — Setup audit (tests only, no gap confirmed)

`UserSetupSurface.test.ts` 5 passed; `test_setup_location.py` +
`test_connections_api.py` green inside the 133-set. Draft resume, defer,
finish-commit semantics (theme/font stay in Settings store) and no-GPS/tz
daemon all already pinned. Location-required vs doc-optional recorded as D5,
not silently changed. No product change.

## S2 — Provider/credential audit (one confirmed gap, fixed)

- **Confirmed asymmetry:** `google_auth.client()` (workspace purpose) resolved
  the client-id env var as `GOOGLE_OAUTH_CLIENT_ID` then alias, but the
  client-secret env var only as the alias `GOOGLE_CLIENT_SECRET` — the Nov-09
  primary `GOOGLE_OAUTH_CLIENT_SECRET` env var was skipped entirely. An
  operator following the doc (env-only deployment) would get an empty secret.
- **Fix:** one line — env resolution now tries primary then alias for the
  secret, symmetric with the id. Failing-test-first: the extended
  `test_oauth_settings_never_returns_credentials` fails without the fix
  (verified by stash revert) and passes with it.
- Everything else pinned and green: PKCE/one-use/loopback, per-connection
  tokens, blank-secret preservation, different-`client_id` rejection,
  AES-GCM-absent save blocked (panel + API), gmail/workspace purpose
  separation (`auth.client("gmail") == gmail_body`, `auth.client() == body`).

## S3 — Reconciliation audit (tests only, no gap confirmed)

K04+K05 acceptance set green inside the 133-set; `qualified` still `False`;
capability-matrix check exit 0. Replicas/conflicts/pending-exports/
vanished-remote fail-closed/duplicate suggestion-only/feed projection and
Apple-only scheduler all already pinned. No schema change. No product change.

## Verification (this checkpoint)

- Backend focused set: **133 passed** (baseline, before S2 change).
- S2 pin: red without fix / green with fix (stash-verified).
- `check_connection_capability_matrix.py --check` exit 0;
  `check_home_path_policy.py` OK; `check_documentation_guides.py` exit 0;
  `backend/.venv/bin/python scripts/check_backend_environment.py` OK
  (system `python3` correctly refused: "Use uCore/backend/.venv").
- Frontend `UserSetupSurface.test.ts` + `OAuthSettingsPanel.test.ts`: 7 passed.

## `f919b` disposition check

`git merge-base --is-ancestor 16b6980e HEAD` → true (f919b merge-evidence
commit `16b6980e` is an ancestor of `main` at `7a0042c`). Satisfied-by-code;
no action.

## S4 — Doc truth reconciliation

Dated append-only addendum in
`docs/plans/CONNECTIONS_AND_USER_SETUP_2026-11-09.md` (commit `98d8a869`):
Feeds label, Google Notes unsupported→Snackbar handoff, Gmail
snippet/200 cap, Apple-only scheduling, Ollama step 5, seeded+required
location, `qualified: False` unchanged, recount 133 superseding the Nov-09
51/7/26 figures. Grep sweep: no qualified/sending/full-body claims remain
(the one "Not full-body import" line is the negation). Documentation-guides
check exit 0.

## S5 — Confirmed small fixes (commit `faf84957`)

Destination strings corrected from the retired "Connections" label to the
rendered **Feeds** tab (`SystemSurface.vue:535`), failing-test-first:

- `TasksPanel.vue` — "Choose Apple or Google lists in Settings → Feeds."
  (the K08-flagged ownerless string; D7 transfer from F07 taken here).
- `FeedsPanel.vue` — "Manage feeds" button; empty-state now names
  "Settings → Feeds".
- `SnackbarSyncPanel.vue` — "Manage feeds" button.
- `OAuthSettingsPanel.vue` — saved message now names "Settings → Feeds".
- `connections_api.py` — Google-connected return text names Feeds.
- `feed_api.py` — 409 error names "Settings → Feeds" (was the only
  "System → Connections" string).

In-panel `ConnectionsPanel.vue` references ("Add one in Connections",
"choose source lists in Connections") intentionally unchanged: they name
the panel the user is already in, not a destination. Pins added to
`FeedsPanel.test.ts` and `SnackbarSyncPanel.test.ts` (verified red before
the fix, green after). The S2 env-alias fix is in the S0–S3 checkpoint
(`481e916c`), kept separate per "one concern per commit".

## S6 — Closeout verification (at `faf84957` + this amendment)

- Backend focused set (plan §6): **133 passed**
  (`test_connection_collection`, `test_connection_providers`,
  `test_connections_api`, `test_connection_feed_projection`,
  `test_k04_snackbar_sync_proof`, `test_k05_reconciliation`,
  `test_setup_location`, `test_secret_store`, `test_api_secrets`).
- `check_connection_capability_matrix.py --check` exit 0;
  `check_home_path_policy.py` OK; `check_documentation_guides.py` exit 0;
  `check_backend_environment.py` (owned venv) OK.
- Frontend: `vue-tsc` exit 0; full suite **524 passed / 112 files**
  (incl. the new S5 pins).
- `git diff --check` clean; working tree clean except this closeout.
- No live Google authorization, Apple permissions or remote writes.
  `encrypted_storage` checked only via existing unit tests.

Deferred (recorded, not smuggled in): live Mac pilot + live Google
round-trip and any `qualified` flip → operator-assisted with `55528`
AV-03; Google Drive Notes adapter; Gmail full-body import; incremental
sync cursors; Google scheduled polling (needs `791b3` + K09 role
qualification); E1/E2 execution on real inbox/contacts; bulk-delete
reviewed acceptance and cross-provider fan-out (K05 follow-ons).
