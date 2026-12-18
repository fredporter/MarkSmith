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
      <ListCardToggle v-if="view" :model-value="view" :label="viewLabel"
        @update:model-value="$emit('update:view', $event)" />
    </div>
  </header>
</template>
<script setup lang="ts">
/** USX recipe top row: one header for every Workflow tab.
 * Title/copy left, actions then List/Card icon toggle right, same row. */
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
.usx-top-row { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: var(--usx-spacing-sm) var(--usx-spacing-md); min-width: 0; }
.usx-top-row__copy { display: grid; gap: var(--usx-spacing-xs); min-width: 0; }
.usx-top-row__kicker { margin: 0; color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-xs); letter-spacing: .08em; text-transform: uppercase; }
.usx-top-row__title-row { display: flex; align-items: center; flex-wrap: wrap; gap: var(--usx-spacing-sm); }
.usx-top-row__title { margin: 0; font-size: var(--usx-font-size-lg); line-height: var(--usx-line-height-tight); }
.usx-top-row__description { margin: 0; color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-sm); }
.usx-top-row__actions { display: flex; align-items: center; flex-wrap: wrap; gap: var(--usx-spacing-xs); margin-inline-start: auto; min-width: 0; }
.usx-top-row__actions > .usx-btn { margin: 0; }
</style>
