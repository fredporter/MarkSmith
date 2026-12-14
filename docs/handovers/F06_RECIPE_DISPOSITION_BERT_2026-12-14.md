# F06/C02 — recipe layouts into working features (2026-12-14)

Card `4f52c` (F06/C02, P0) at pinned `a996256d`. The gallery **route** was
already retired (`d1882130`); this round removed the remaining gallery
remnants, made the two live-but-fake recipe surfaces honest, and pinned the
destinations with tests. No sample records are injected anywhere; the
Advanced-tools catalogue (K13) and `recipeDestinations` behaviour are
unchanged (backend-owned contract).

## Disposition (one row per gallery item)

| Recipe | Owner surface | State after this round |
| --- | --- | --- |
| task-list | Workflow Tasks (`TasksPanel` → `TaskListRecipeView`, real `wf.tasks`) | **Live** — already real; untouched |
| authoring-workbench | Workflow Editor empty state (`AuthoringRecipeView`) | **Live, qualified (CP2)** — preview renders the live draft via shared `DocumentArticle`; toolbar/Cite/Combine edit the draft for real (clipboard failures surface) |
| prose-document | Shared Knowledge/Editor reader (`DocumentArticle`) | **Reference** — shared renderer is the working feature; no recipe component mounts |
| card-matrix | Home / Dashboard (`CardMatrixRecipeView`, real surface cards) | **Live** — already real; untouched |
| settings-form | System Preferences | **Reference** — persisted preferences are the working feature; no component mounts |
| story-form | Setup (`UserSetupSurface` → `StoryWizard`) | **Reference** — real wizard owns it; no component mounts |
| system-page | Server (`SystemPagePanel` → `SystemPageRecipeView`) | **Live, qualified (CP3)** — Refresh re-probes health; “Restart unhealthy” appears only when a service is down/degraded and restarts those services for real. Fake `alert()` retry removed |
| alerts-suite | Workflow Queue curtain + shared toast/overlay composables | **Patterns live (CP4)** — curtain is reactive to loaded runs and admits its action stays put; demo-only `AlertsRecipeView` component deleted (CP1) |
| teletext-mode7 | uCode teletext tab | **Reference** — real reader/graphics own it; no recipe component mounts |
| terminal-ansi | uCode terminal tab (BBC BASIC runtime) | **Reference** — real runtime owns it; no recipe component mounts |

Removed in CP1: dead `AlertsRecipeView.vue` (zero product callers),
`router/recipeDestinations.ts` + its test (zero callers — the `/recipes`
route itself died in `d1882130`; destinations are pinned by the K13
catalogue test instead), and the stale `RecipeGallerySurface` mock in
`DocumentationSurface.test.ts`.

## Checkpoints

- CP1 `f002b7ed` — dead gallery remnants removed.
- CP2 — authoring preview/toolbar honesty + real binder content/citations
  (`WorkflowSurface` now feeds `binderDocument.content` instead of the path).
- CP3 — Server system page acts on real health (store `restartService`).
- CP4 — Queue curtain reactive + honest action copy.
- CP5 — this handover + roadmap evidence row.

## Verification

- `vue-tsc` exit 0; production build green.
- Frontend: recipe-destination behaviour covered by
  `backend/tests/test_advanced_tools_catalogue.py` (10 recipes → working
  destinations, `preview`/`reference` only) plus new/updated vitest pins:
  `AuthoringRecipeView.test.ts` (6), `SystemPagePanel.test.ts` (3),
  `WorkflowQueuePanel.test.ts` (4), `DocumentationSurface.test.ts` (4),
  `WorkflowSurface.test.ts` (10).
- Full frontend suite and focused backend suites green (see final checks).

## Deferred / not claimed

- Editor/Binder parity beyond the empty-state preview (F03/F11 owners).
- No `/recipes` compatibility redirect is restored: the route was retired
  in `d1882130` and nothing in the product links there.
- Card-matrix pin persistence is browser-local (`localStorage` in
  `CardMatrixRecipeView`), unchanged by this round.
