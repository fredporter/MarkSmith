# Dev Chat Sprint 3A verification — 2026-09-06

This developer document moved to [uEngineering](https://github.com/fredporter/uEngineering/blob/main/docs/specs/processed/uCore/DEV_CHAT_SPRINT3A_VERIFICATION_2026-09-06.md).

## Addendum 2026-12-13 — disposition at `0d9d2e34` (card `9d9fe`)

History above (the moved stub) is not rewritten. This addendum records the
bounded verification-and-disposition pass over the 2026-09-06 Sprint 3A claims
at pinned revision `0d9d2e34aec63b8f45ca1d0b250cd676792e56b1` (clean `main`, one
worktree). Full handover: `docs/handovers/9D9FE_SPRINT3A_DISPOSITION_2026-12-13.md`;
board record: 2026-12-13 amendment in
`docs/plans/UCORE_BACKLOG_DELIVERY_ORDER_2026-12-02.md`. No claim below is
recertified from the historical prose; each cites current code or a test.

**Verdict:** Sprint 3A is **retired**, not resumed. `9d9fe` stays listed under
"References, not work" (delivery order line 356) as **Backlog/Reference**
(`autoReviewEnabled: false`; board operator creates that state). Governing
direction: `docs/UDOS_PRODUCT_REFACTOR_PLAN_2026-09-12.md:12,16` retires the
internal IDE/Dev Mode — preserved evidence "must not be used to resume internal
IDE expansion"; repeated at `TODO.md:13`. No NanoCoder/Ollama runtime contact and
no live fixture were used in this pass.

### S0 — Developer remnants surviving at the pinned revision

- Live GET reads (routes `backend/app/api/routes.py:215-243`): repos files /
  file-preview / diagnostics / diff / diffs / review / status / search / github
  (`:215-226`), status (`:227`), conversations (`:228-232`), operations +
  capabilities (`:233-237`), repo actions (`:241`), command-runs (`:242-243`).
  Separate surviving board reads: `/api/developer/tasker/*`
  (`backend/app/api/tasker_api.py`) — task boards, not Dev Chat; out of scope here.
- The only two developer mutations: operation cancel (`routes.py:239`, handler
  `backend/app/api/developer_api.py:1120`) and command-run cancel (`routes.py:245`,
  handler `developer_api.py:1156`). Both still resolve real managers
  (`developer_api.py:18-19,1122,1158`) — safety rests on decision D2, not this pass.
- Dev Layer: only the two retired GETs bind (`backend/app/api/dev_layer_api.py:17-18,37-40`).
- Dead frontend: `frontend-vue/src/surfaces/developer/` ×9 files (incl. 2 tests),
  unmounted — `/developer/*` redirects to `/` (`frontend-vue/src/router/index.ts:68-70`);
  no `useDeveloperChatStore` exists anywhere in `frontend-vue/src` or `backend/app`.
  Residual UI state: `frontend-vue/src/stores/shell.ts:23-24,42-51,87-88,98`;
  `seeds/surface-registry.json:50-51` (`devTab`/`devOnly` true).
- NanoCoder wiring (residual, D2-gated): `backend/app/services/developer_operations.py`
  (`:3,25,204,267,360`), `backend/app/services/nanocoder_acp.py` (`:1,33`),
  pin `vendor/sources.yaml:5-14` (nanocoder 1.30.0).

### S1 — Sprint 3A claim disposition

| 2026-09-06 claim | Disposition | Evidence at pinned revision |
|---|---|---|
| One global chat, User/Developer scope, Ask/Plan/Act intent | **Retired** | `POST /api/developer/chat` deleted (`backend/tests/test_development_retirement.py:104-108`); intents dispatch gone (`backend/tests/test_developer_chat_intents.py:5`); developer executor scope refuses (`backend/app/services/executor_selector.py:102-104`) |
| NanoCoder 1.30.0 via ACP; session mode set after creation; JSON tool protocol | **Retired as product path; residual wiring** | No construction route binds; ACP client + pin survive only as D2 residual (S0 above). Successor lane: external IDE/CLI/MCP (`UDOS_PRODUCT_REFACTOR_PLAN_2026-09-12.md:103-108`) |
| Vendor permission patch routes tools through uCore checks; no preapproval reads | **Retired with construction path** | No live construction endpoint remains to patch; permission boundary now expressed by executor refusal + route map (`test_development_retirement.py:91-119`) |
| macOS temp-path alias resolution before boundary comparison | **Preserved-elsewhere (residual reads)** | Boundary-checked reads survive via `_safe_file_path` in `backend/app/api/developer_api.py:760-802` (diagnostics): `python-ast`/json/yaml adapters, unsupported suffix → `supported: False` |
| New-file proposals; full-set / repeated / stale Apply | **Retired (chat Apply); preserved-elsewhere (Binder)** | Stale-revision refusal: `backend/app/flow/binder_engine.py:197,585-599` (`base_hash` → `ConcurrencyConflictError`); reviewed freeze: `accept_edition` `binder_engine.py:951` |
| Cancellation (browser Stop) | **Preserved-elsewhere + residual** | Binder durable cancel `binder_engine.py:743`; the two surviving developer cancel POSTs are D2 residual (S0) |
| Streaming CORS before response preparation | **Moot (retired with endpoint)** | No chat/stream route binds under `/api/developer/` beyond cancels (`test_development_retirement.py:91-108`) |
| `context.file` handoff from read evidence; conversation survives reload | **Retired (live chat); preserved read-only** | Archived conversations serve read-only (`backend/tests/test_developer_chat_contract.py`, 2 passed at S2); no live context dispatch |
| Ollama local path (`qwen2.5-coder:7b…`, OpenRouter named providers) | **Preserved-elsewhere (user scope)** | User-scope local Ollama selection stands (`executor_selector.py:92-100`); OK Assistant routing lane is card `80696` (soft edge, amendment) |
| Hivemind :8490 / Roundtable :4891 unavailable; Budget plugin split; Agents ×7; Skills ×30 | **Deferred to owners** | Not re-audited here: adaptive-routing/Roundtable/Hivemind → `9f8c5b7…`, register → `a80a9` C04; paid budget enforcement + clean-install → `05a9a` F08. Catalogue visibility never certified execution |
| MCP read-only stdio gateway (3 protocol tests) | **Preserved-elsewhere pattern** | Diagnostics-class reads belong to external CLI/MCP per refactor plan §5 (`UDOS_PRODUCT_REFACTOR_PLAN_2026-09-12.md:16,103-108`); no new gateway introduced here |
| Automated evidence (489 backend / 65 frontend / type-check / build) | **Historical; superseded by S2 below** | 2026-09-06 counts are not recertified from prose |
| Browser acceptance (`demo` fixture, `math.js` −→+, ports 5176/8486, conversation/check IDs) | **Historical record only** | Disposable fixture retired with the path; no live re-run claimed or performed |
| Dev HUD docking, Identity in Settings, dashboard-card / Active-Extensions cleanup, Studio fixes | **Retired surface** | `/developer/*` → redirect (`router/index.ts:68-70`); Dev Layer GETs return `retired` (`dev_layer_api.py:17-18`); `DeveloperSurface.vue` unmounted (S0) |
| Branch reconciliation into `main` | **Historical** | One-branch/one-checkout rule now governs (`/Users/fredbook/Code/AGENTS.md:34-56`) |

### S2 — Negative-test audit at the pinned revision (run only, no edits)

- `python3 scripts/check_home_path_policy.py` → `Home path policy: OK` (exit 0).
- `backend/.venv/bin/python -m pytest -q` on `test_development_retirement.py`
  (9 passed), `test_dev_readiness_gate.py` (10 passed),
  `test_developer_chat_contract.py` (2 passed), `test_developer_chat_intents.py`
  (1 passed) — **22 passed, no xfail**. `POST /api/developer/chat` answers 404/405
  on the wire (`test_development_retirement.py:132-135`); dev-layer mutations
  404/405 (`:137-145`); retired GETs still answer `retired` (`:147-154`);
  developer scope refused before any provider contact (`:157-173`).
- `python3 scripts/check_extension_register.py` → exit 0 (register untouched).

**S3 did not fire:** no defect surfaced, so no test fix and no CP2 commit.
Dead-surface removal stays gated on D2 (handover "Deferred"). `UCodeSurface.vue`
and all frontend files untouched this round.
