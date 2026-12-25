# Markup debt register (M3/M4)

Generated 2026-12-25 markup sweep. M1 untyped form buttons, M2 literal style in diagramHydrator, M5 blank-no-rel fixed in same batch.

## M4 v-html register — 23 hits, 16 files

Rule: v-html only for sanitised markdown/diagram rendering; new uses must be added here with source named.

| File | Hits |
|---|---:|
| frontend-vue/src/composables/useMarkdown.ts | 1 |
| frontend-vue/src/skills/molecules/MarkdownPreview.vue | 1 |
| frontend-vue/src/skills/molecules/editor/FormattedHtmlPreview.vue | 2 |
| frontend-vue/src/skills/molecules/editor/MarkdownPreview.vue | 1 |
| frontend-vue/src/skills/molecules/editor/ProseCodeReader.vue | 1 |
| frontend-vue/src/skills/organisms/DocumentRenderer.vue | 3 |
| frontend-vue/src/skills/organisms/PopupOverlay.vue | 1 |
| frontend-vue/src/skills/organisms/StoriesOverlay.vue | 1 |
| frontend-vue/src/skills/organisms/StoryWizard.vue | 1 |
| frontend-vue/src/surfaces/browserui/panels/BananaStudio.vue | 1 |
| frontend-vue/src/surfaces/browserui/panels/PreviewTab.vue | 1 |
| frontend-vue/src/surfaces/dispatch/DispatchStoryView.vue | 4 |
| frontend-vue/src/surfaces/documentation/LocalWikiReader.vue | 1 |
| frontend-vue/src/surfaces/embedded/EmbeddedDocEditor.vue | 1 |
| frontend-vue/src/surfaces/intelligence/IntelligenceSurface.vue | 2 |
| frontend-vue/src/tasks/bangle-upgrade.tasks.ts | 1 |

## M3 :style allowlist — 31 hits, 20 files

Rule: dynamic geometry only (width/height/transform/position from data); typography/colour via --usx-* tokens and classes. UserSetupSurface px-fontSize is the known offender to convert next.

| File | Hits |
|---|---:|
| frontend-vue/src/skills/atoms/UIcon.vue | 1 |
| frontend-vue/src/skills/atoms/USpinner.vue | 1 |
| frontend-vue/src/skills/molecules/FilepickerSidebar.vue | 2 |
| frontend-vue/src/skills/molecules/JobStatusCard.vue | 1 |
| frontend-vue/src/skills/molecules/SurfaceCard.vue | 1 |
| frontend-vue/src/skills/molecules/WorkspaceBrowserNode.vue | 1 |
| frontend-vue/src/skills/molecules/editor/UCodeEditor.vue | 1 |
| frontend-vue/src/skills/molecules/editor/WorkspaceTreeNode.vue | 4 |
| frontend-vue/src/skills/organisms/MarkupNote.vue | 1 |
| frontend-vue/src/skills/organisms/StoriesOverlay.vue | 1 |
| frontend-vue/src/skills/organisms/StoryWizard.vue | 1 |
| frontend-vue/src/surfaces/browserui/panels/BananaStudio.vue | 1 |
| frontend-vue/src/surfaces/browserui/panels/ResearchDashboard.vue | 1 |
| frontend-vue/src/surfaces/dashboard/SocialDashboardPanel.vue | 1 |
| frontend-vue/src/surfaces/developer/DeveloperSurface.vue | 1 |
| frontend-vue/src/surfaces/dispatch/DispatchStoryView.vue | 1 |
| frontend-vue/src/surfaces/documentation/panels/DocumentationSidebar.vue | 1 |
| frontend-vue/src/surfaces/snackbar/panels/SnackbarModelsPanel.vue | 1 |
| frontend-vue/src/surfaces/system/UserSetupSurface.vue | 1 |
| frontend-vue/src/surfaces/ucode/UCodeSurface.vue | 8 |
