<template>
  <header class="usx-top-row">
    <div class="usx-top-row__copy">
      <p v-if="kicker" class="usx-top-row__kicker">{{ kicker }}</p>
      <div class="usx-top-row__title-row">
        <h2 class="usx-top-row__title">{{ title }}</h2>
        <slot name="meta" />
      </div>
      <p v-if="description" class="usx-top-row__description">{{ description }}</p>
      <slot name="copy" />
    </div>
    <div class="usx-top-row__actions">
      <slot name="actions" />
    </div>
    <ListCardToggle v-if="view" class="usx-top-row__view-toggle" :model-value="view" :kanban="kanban"
      @show-kanban="$emit('showKanban')" :label="viewLabel"
      @update:model-value="$emit('update:view', $event)" />
  </header>
</template>
<script setup lang="ts">
/** USX recipe top row: one header for every Workflow tab.
 * Title/copy left, header buttons/icons on one line, List/Card icons pinned very far right. */
import ListCardToggle from "./ListCardToggle.vue";
withDefaults(defineProps<{
  title: string;
  kicker?: string;
  description?: string;
  view?: "list" | "cards" | "kanban";
  kanban?: boolean;
  viewLabel?: string;
}>(), { kicker: "User Workflow", viewLabel: "List or card view" });
defineEmits<{ showKanban: []; "update:view": [value: "list" | "cards"] }>();
</script>
<style scoped>
/* The header owns reflow, including when hosted inside a narrow panel.
   Keep the view switch outside the scrollable actions. */
.usx-top-row {
  container-type: inline-size;
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  align-items: center;
  gap: var(--usx-spacing-sm) var(--usx-spacing-md);
  min-width: 0;
}
.usx-top-row:has(.usx-top-row__view-toggle):has(.usx-top-row__actions:not(:empty)) {
  grid-template-columns: minmax(0, 1fr) minmax(0, auto) auto;
}
.usx-top-row__copy { display: grid; gap: var(--usx-spacing-xs); min-width: 0; }
.usx-top-row__kicker { margin: 0; color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-xs); letter-spacing: .08em; text-transform: uppercase; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.usx-top-row__title-row { display: flex; align-items: center; flex-wrap: nowrap; gap: var(--usx-spacing-sm); min-width: 0; overflow: hidden; }
.usx-top-row__title { margin: 0; font-size: var(--usx-font-size-lg); line-height: var(--usx-line-height-tight); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.usx-top-row__description { margin: 0; color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-sm); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.usx-top-row__actions { display: flex; align-items: center; flex-wrap: nowrap; justify-content: safe flex-end; gap: var(--usx-spacing-xs); min-width: 0; overflow-x: auto; scrollbar-width: none; }
.usx-top-row__actions:empty { display: none; }
.usx-top-row__actions::-webkit-scrollbar { display: none; }
.usx-top-row__actions :slotted(*) { flex: none; white-space: nowrap; margin: 0; }
.usx-top-row .usx-top-row__view-toggle { width: max-content; place-self: center end; margin: 0; }
.usx-top-row__actions :slotted(select) {
  box-sizing: border-box;
  block-size: var(--usx-control-size-md);
  min-block-size: var(--usx-control-size-md);
  padding-block: 0;
  flex: 0 1 auto;
  min-width: 0;
  max-width: var(--usx-grid-min-col-width);
  text-overflow: ellipsis;
}
/* CSS queries cannot resolve var(--usx-breakpoint-md). */
@container (width > 768px) {
  .usx-top-row__actions { max-inline-size: 60cqi; }
}
@container (max-width: 768px) {
  .usx-top-row__copy { grid-column: 1 / -1; }
  .usx-top-row__actions { grid-column: 1 / -2; justify-content: flex-start; }
  .usx-top-row__actions:last-child { grid-column: 1 / -1; }
  .usx-top-row__view-toggle { grid-column: -2 / -1; }
  .usx-top-row__actions :slotted(select) { width: 100%; max-width: 100%; }
}
@container (max-width: 11rem) {
  .usx-top-row__actions, .usx-top-row__view-toggle { grid-column: 1 / -1; }
}
</style>
