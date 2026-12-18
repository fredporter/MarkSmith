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
    <ListCardToggle v-if="view" class="usx-top-row__view-toggle" :model-value="view" :label="viewLabel"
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
  view?: "list" | "cards";
  viewLabel?: string;
}>(), { kicker: "User Workflow", viewLabel: "List or card view" });
defineEmits<{ "update:view": [value: "list" | "cards"] }>();
</script>
<style scoped>
/* One line, always: copy shrinks/truncates first, header buttons/icons
   never wrap to a second line, and the List/Card toggle is a direct
   flex child after the actions so it stays at the very far right. */
.usx-top-row { display: flex; align-items: center; flex-wrap: nowrap; gap: var(--usx-spacing-sm) var(--usx-spacing-md); min-width: 0; }
.usx-top-row__copy { display: grid; gap: var(--usx-spacing-xs); flex: 1 0 8rem; min-width: 0; }
.usx-top-row__kicker { margin: 0; color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-xs); letter-spacing: .08em; text-transform: uppercase; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.usx-top-row__title-row { display: flex; align-items: center; flex-wrap: nowrap; gap: var(--usx-spacing-sm); min-width: 0; overflow: hidden; }
.usx-top-row__title { margin: 0; font-size: var(--usx-font-size-lg); line-height: var(--usx-line-height-tight); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.usx-top-row__description { margin: 0; color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-sm); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.usx-top-row__actions { display: flex; align-items: center; flex-wrap: nowrap; justify-content: safe flex-end; gap: var(--usx-spacing-xs); flex: 0 1 auto; min-width: 0; overflow-x: auto; scrollbar-width: none; }
.usx-top-row__actions:empty { display: none; }
.usx-top-row__actions::-webkit-scrollbar { display: none; }
.usx-top-row__actions :slotted(*) { flex: none; white-space: nowrap; margin: 0; }
.usx-top-row .usx-top-row__view-toggle { width: max-content; flex: none; margin-inline-start: auto; }
@media (max-width: 480px) {
  .usx-top-row { flex-wrap: wrap; }
  .usx-top-row__copy { flex-basis: 100%; }
  .usx-top-row__actions { flex: 1 1 0; justify-content: flex-start; }
}
</style>
