# a10c2 — Safari review · Engineering tab strip, Vault schedule, Gate C readiness: closeout (2026-12-11)

Card: `a10c2` (Act 10, Safari review). This round was a **verification-and-closeout pass over code already landed on `main`** (PR #75 and its successors), not a fresh implementation. Board placement, edges and operator decisions are recorded in the 2026-12-11 (a10c2 round) amendment in `docs/plans/UCORE_BACKLOG_DELIVERY_ORDER_2026-12-02.md`. No board rows were moved by this round; the amendment is the record the board operator takes.

Preflight (S0): primary checkout `/Users/fredbook/Code/uCore` on `main`, `git pull --rebase --autostash` → already up to date at `b51af339` (snapshot `b51af339`), clean tree, single worktree. Last change to `SurfaceTabNav.vue` was `88f57200` (snackbar/system rework snapshot); `82d99373` (#75, engineering toolchain + HTTPS + icon) had already landed the Stage 2 tab-strip fix. Backend `GET /api/health` → 200 (uCore 4.13.1, :8484); Vite dev :5175 → 200.

## Landed-evidence table (basis for the closeout)

| Claim in card log | Evidence on `main` @ `b51af339` | State |
|---|---|---|
| Stage 2 tab-strip fix (`SurfaceTabNav.vue` +285/−16, 7 unit tests) | Inner scroller, `aria-current="page"` (:35), `:focus-visible` 2px ring (:413–417), arrow/Home/End (:224–239), coarse-pointer target (:549–553), `fonts.ready` + `ResizeObserver` reveal (:249–256); `SurfaceTabNav.test.ts` present, 7 cases | **Landed; re-verified this round** |
| Stage 3e "temporary HTTPS deleted" | `frontend-vue/vite.https.config.mjs` **and** `scripts/enable-engineering-https.sh` are permanent; HTTPS config proxies `/api` same-origin; state under `UDOS_HOME/runtime/engineering-https` | **Superseded by permanent tooling** |
| Stage 3b `devOptions.enabled = true` unconditional | `vite.config.ts:58–62` — now **env-gated**: `enabled: process.env.UCORE_PWA_DEV === "1"`, set by the HTTPS script | **Improved; kept as-is (D4)** |
| Placeholder icons 192/512 | Four icons present (`icon-180/192/512/1024.png`), all declared in manifest (`vite.config.ts:74–79`) | **Present, design sign-off still owed (D3 deferred)** |
| Scheduler read + admin delivered (PR #75) | `TimingStore.list_schedules/list_occurrences`, `remove_schedule` delete-disarm with `schedule-deleted`, full CRUD in `observation_api.py`, store + Queue "Scheduled runs" UI, `test_schedule_admin.py` (7 tests) | **Landed; re-verified this round** |
| Stage 2 e2e case in `e2e/sprint-verification.spec.ts` (+38, 12 passed) | **File did not exist in the snapshot.** `golden.spec.ts:505` only pinned tab *order*, nothing at 390px | **Was missing — restored this round (S1, below)** |
| Gate C (`7029f`) stays queued | `docs/plans/GATE_C_MATTER_PILOT.md` confirmed queued; zero HA/Matter/HomeNook-gateway code in this repo (only launcher/catalogue mentions) | **Correctly queued, external prerequisites** |
| Schedules config in repo | No `config/schedules.json` in the repo — runtime path is `$UDOS_HOME/config/schedules.json` | **By design; nothing created** |

Corrections to the card log carried into this handover:

- The claimed `e2e/sprint-verification.spec.ts` case never landed in this repo (the +38/12-passed record belongs to the original worktree session). Restored as `frontend-vue/e2e/surface-tab-strip.spec.ts` (S1) against the live routes that carry the same risk today.
- The retired `/engineering?section=grid-recipes` deep link no longer selects any tab: there is no `/engineering` route in `frontend-vue/src/router/index.ts` today (`/developer` redirects to `/`; `/engineering` falls through to the not-found surface). The original clipping defect and its fix are pinned instead on `/ucode/?tab=tools` (deep tab, compact icon mode) and `/system?tab=social-connect` (last tab, labelled mode).
- Stage 3e's temporary-HTTPS cleanup was superseded by the permanent mkcert/:5176 tooling (D6 confirmed keep). Stage 4's "no run view" claim was already corrected by the operator; the queue panel works.

## S1 — narrow tab-strip e2e regression (only code change)

New file `frontend-vue/e2e/surface-tab-strip.spec.ts` (checkpoint `bc4872b`, `test(frontend): pin narrow SurfaceTabNav reveal at 390px`):

- At 390×844: `/ucode/?tab=tools`, `/system?tab=social-connect`, `/workflow?tab=skills`, and `/` assert the selected link carries `aria-current="page"`, its `boundingBox` sits inside the strip viewport, and `document.body.scrollWidth === 390` (no page overflow).
- At 1280×800: no `data-overflow-start/end="true"` attributes and the first tab visible inside the strip.
- Keyboard movement stays covered by the existing unit tests (`SurfaceTabNav.test.ts`, 7 cases).

Results: **4 passed on Chromium** (committed `playwright.config.ts`, the only defined project) and **4 passed on WebKit** (temporary config swapping `browserName`, removed after the run — the spec header documents the incantation). WebKit probes at 390px during S1 design confirmed the mechanism directly: Tools box `[312,356]` inside strip `[10,372]` with `data-overflow-start=true`; uSocial `[321,374]` inside `[0,390]`; `scrollWidth 390` on every route probed. The existing golden tab-order test still passes.

## S2 — evidence suite re-run against landed code

| Check | Result |
|---|---|
| `npm run type-check` (vue-tsc gate) | exit 0 |
| `npx vitest run src/skills/molecules/SurfaceTabNav.test.ts src/stores/workflow.test.ts` | 28 passed (7 + 21) |
| `.venv/bin/python -m pytest backend/tests/test_timing.py backend/tests/test_schedule_admin.py backend/tests/test_observation_intake.py -q` | 53 passed |
| `npx playwright test e2e/surface-tab-strip.spec.ts` | 4 passed (Chromium); 4 passed (WebKit, temp config) |
| `golden.spec.ts` tab-order case | 1 passed |
| `capture:surfaces -- --only engineering,workflow,system,documentation` | 8 captured, 0 failed → `test-results/visual/2026-12-11/` (gitignored) |
| `bash scripts/enable-engineering-https.sh status` | cert trusted (expires 2029-02-28), listener :5176 PID 858, `~/Applications/uCore.app` installed |

No landed code failed; no scope expansion was needed.

## S3 — Vault schedule live read (read-only)

`GET /api/host/schedules?limit=3` (and `?limit=10`) on the live backend :8484, 2026-12-11 ~14:41 AWST:

- `sched-vault-discovery-daily` — enabled, revision 1, calendar `20:00 Australia/Perth`, `planned: true`.
- Occurrences: pending 2026-12-11T12:00Z and 2026-12-12T12:00Z; 2026-12-10 `missed` (`missed-window`); 2026-12-03…09 mostly `skipped`/`missed`. The 27 Nov completed occurrence with `run-1344bdceb7` recorded in the card log has aged out of the `limit=10` window; `GET /api/workflows/runs?limit=3` currently returns an empty list. Nothing was written; no live CRUD was performed — `test_schedule_admin.py` tmp fixtures cover create/patch/delete-disarm.

## S4 — HTTPS/PWA state confirmation

`scripts/enable-engineering-https.sh status` (read-only): certificate trusted, listener on :5176 (PID 858), installed app `~/Applications/uCore.app` present. Both origins answer 200: `https://localhost:5176/engineering` and the documented `http://localhost:5175/engineering` runtime (untouched). No launchd, runtime or trust change was made this round.

`VITE_UCORE_SAME_ORIGIN=1` is defined in `vite.https.config.mjs:25` but no source file reads it (the same-origin proxy does the work). Cleanup **deferred** — recorded here as a dead-define candidate for a future one-line removal with operator approval; not bundled into this closeout.

## S5 — Gate C readiness re-check (read-only, no device action)

Bounded probes only, 2026-12-11:

| Probe | Result |
|---|---|
| `dns-sd -B _home-assistant._tcp local.` (3s browse) | No advertised instance (empty) |
| `curl --max-time 2 http://127.0.0.1:8123/` | `000` — unreachable |
| `curl --max-time 2 http://homeassistant.local:8123/` | `000` — unreachable |
| `curl --max-time 2 http://127.0.0.1:7890/` (HomeNook) | `000` — not running |
| `HOMENOOK_ENABLE_HA` in this shell environment | unset |

Gate C (`7029f`) **remains queued** per `docs/plans/GATE_C_MATTER_PILOT.md`. Missing prerequisites are unchanged: a reachable Home Assistant instance, one explicitly approved Matter light, `HOMENOOK_ENABLE_HA=1` in the HomeNook deployment, a uFlow binding containing the light action, credentials in the owning secret store, and an agreed test window. No mock was substituted and no `HOMENOOK_ENABLE_HA` change was made (HomeNook-owned deployment). The `/homenook` gateway-readiness card remains deferred to `7029f` / HomeNook's board — not built here.

## Operator decisions recorded (defaults adopted)

- **D1 Closure standard:** verification-over-landed-code (precedent `780ec`/`a05d6`/K05; this round follows the F10/C04 pattern).
- **D2 Board edges:** as §2 of the plan / the delivery-order amendment below (After `1506c7d` hard-disposition; `f919b`/`791b3` disposition-only; soft After the Bangle set for visual hand-checks; explicitly **not** After `202a4` F10; `7029f` After `a10c2` evidence-only). Board columns for `1506c7d`/`f919b`/`791b3`/`7029f` were not readable from this checkout — the board operator confirms them when settling the row.
- **D3 Icons:** the four placeholder tiles stay pending design sign-off; owner + deferral recorded here. No artwork change.
- **D4 `devOptions`:** keep the env-gated form (`UCORE_PWA_DEV === "1"` via the HTTPS script), not the Stage-3e unconditional form.
- **D5 Gate C:** no HA instance / approved light / test window exists (S5 evidence above). Gate C keeps its own card under `7029f`.
- **D6 HTTPS persistence:** the permanent mkcert/:5176 tooling and local CA trust stay, superseding Stage 3e's temporary cleanup.

## Deferred (explicit non-goals)

Per-profile schedule authorization (schedules remain global; owner recorded from creator), per-schedule "run now", timing heartbeat for a stalled cycle; production HTTPS origin/backend beyond the dev same-origin proxy; Gate C execution, HomeNook gateway work, uFlow Gate-B-M1 binding verification beyond the delivered schedule side; full visual pass beyond the captured routes; real-device Safari (WebKit emulation + prior operator hand-check stand as recorded); dead `VITE_UCORE_SAME_ORIGIN` define cleanup absent approval. `src/surfaces/ucode/UCodeSurface.vue` was not touched.

## Addendum 2026-12-13 (resumed round at pinned `6496232a`)

Resumed at pinned revision `6496232a` on `main` (in sync with `origin/main`, clean tree,
single worktree). This entry re-verifies the landed state on current `main`; it does not
re-implement anything. No code path changed this round.

### Landed-state audit

| Item | Evidence on `main` @ `6496232a` | State |
|---|---|---|
| Tab strip fix | `SurfaceTabNav.vue` inner scroller, `aria-current`, `:focus-visible` ring, arrow/Home/End, coarse-pointer target; `SurfaceTabNav.test.ts` (7 cases) | Landed (PR #75 squash `82d99373`); re-verified below |
| Narrow e2e pin | `frontend-vue/e2e/surface-tab-strip.spec.ts` (`bc4872bc`) | Landed; re-run below (Chromium + WebKit) |
| Schedule read + admin | `TimingStore.list_schedules/list_occurrences`, `remove_schedule` delete-disarm, CRUD in `observation_api.py`, Queue "Scheduled runs" UI + store, `test_schedule_admin.py` | Landed (PR #75); re-verified below |
| PWA / icons | `devOptions` env-gated `UCORE_PWA_DEV === "1"` (`vite.config.ts:58–62`); four diamond icons (180/192/512/1024) declared in manifest | Landed; kept as-is (D3/D4 carry forward) |
| HTTPS standalone tooling | `scripts/enable-engineering-https.sh`, `vite.https.config.mjs`; cert trusted, listener :5176, `~/Applications/uCore.app` installed | Landed; `status` re-run below |
| Gate C (`7029f`) | Queued; no HA/Matter/HomeNook-gateway code in this repo | Correctly queued; re-probed below |

### Re-verification (2026-12-13, live host)

| Check | Result |
|---|---|
| `npm run type-check` (vue-tsc) | exit 0 |
| `npx vitest run SurfaceTabNav.test.ts workflow.test.ts` | 28 passed (7 + 21) |
| `npm run test` (full frontend suite) | 472 passed / 107 files |
| `backend/.venv/bin/python -m pytest test_timing.py test_schedule_admin.py test_observation_intake.py` | 53 passed |
| `npx playwright test e2e/surface-tab-strip.spec.ts` (Chromium) | 4 passed |
| Same spec under WebKit (temporary config swapping `browserName`, removed after run) | 4 passed |
| `GET http://127.0.0.1:8484/api/health` | 200 (uCore 4.13.1) |
| `GET https://localhost:5176/manifest.webmanifest` | 200, `display: standalone`, icons 180/192/512/1024 |
| `GET http://127.0.0.1:5175/manifest.webmanifest` (documented dev server) | SPA HTML fallback — `devOptions` is off there by design; the HTTPS instance on :5176 is the installable origin (D4) |
| `enable-engineering-https.sh status` | cert trusted (expires 2029-02-28), listener :5176 PID 839, `~/Applications/uCore.app` installed |

No landed code failed; no code change was needed.

### Vault schedule — new live finding (read-only)

`GET /api/host/schedules?limit=10` on the live backend: `sched-vault-discovery-daily`
(enabled, revision 1, `20:00 Australia/Perth`, `planned: true`). Since the 2026-12-11
closeout, occurrences due 2026-12-11 and 2026-12-12 were **skipped with reason
`workflow-not-found`**, as were 7–9 Dec; the pending 13/14 Dec occurrences will skip the
same way unless the workflow definition `wf-sprint-checkpoint-4b4cb322-d9c08689` is
restored (or its owner reconciled with the schedule's owner) in the runtime data under
`UDOS_HOME`. This is a live-data condition, not a code defect (`timing.py:555–558` confines
admission to the owning profile, by design): the schedule side works exactly as shipped,
and this round changed no runtime data. Recorded here so the next Vault-discovery pass
starts from the cause, not the symptom.

### Gate C readiness re-probe (2026-12-13)

Bounded probes, read-only: `127.0.0.1:8123` unreachable (000), `homeassistant.local:8123`
unreachable (000), HomeNook `127.0.0.1:7890` not running (000), `HOMENOOK_ENABLE_HA`
unset. Unchanged from S5. Missing prerequisites remain: a reachable Home Assistant
instance, one explicitly approved Matter light, `HOMENOOK_ENABLE_HA=1` in the HomeNook
deployment, a uFlow binding containing the light action, credentials in the owning secret
store, and an agreed test window. Card `7029f` stays queued; no mock substituted, no
device action taken.

### Decisions

D1–D6 above carry forward unchanged. The `f919b` / `202a4` ordering questions in the
original brief are board-state matters outside this checkout; nothing in `main` @
`6496232a` depends on them, and no board rows were moved. Deferred items are unchanged
(per-profile schedule authorization, per-schedule "run now", timing heartbeat, production
HTTPS origin/backend, real icon artwork beyond the landed diamond mark pending design
sign-off, Gate C execution, dead `VITE_UCORE_SAME_ORIGIN` define cleanup).
