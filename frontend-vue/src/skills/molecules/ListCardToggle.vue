<template>
  <div class="list-card-toggle" role="group" :aria-label="label">
    <button type="button" class="usx-btn list-card-toggle__btn" :class="{ 'usx-btn--primary': modelValue === 'list' }"
      :aria-pressed="modelValue === 'list'" aria-label="List view" title="List view" @click="$emit('update:modelValue', 'list')">
      <svg class="list-card-toggle__icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false">
        <path d="M4 6h2v2H4zM8 6h12v2H8zM4 11h2v2H4zM8 11h12v2H8zM4 16h2v2H4zM8 16h12v2H8z" fill="currentColor"/>
      </svg></button>
    <button type="button" class="usx-btn list-card-toggle__btn" :class="{ 'usx-btn--primary': modelValue === 'cards' }"
      :aria-pressed="modelValue === 'cards'" aria-label="Card view" title="Card view" @click="$emit('update:modelValue', 'cards')">
      <svg class="list-card-toggle__icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false">
        <path d="M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z" fill="currentColor"/>
      </svg></button>
    <button v-if="kanban" type="button" class="usx-btn list-card-toggle__btn"
      :class="{ 'usx-btn--primary': modelValue === 'kanban' }" :aria-pressed="modelValue === 'kanban'"
      aria-label="Kanban view" title="Kanban view" @click="$emit('showKanban')">
      <UIcon name="view_kanban" aria-hidden="true" />
    </button>
  </div>
</template>
<script setup lang="ts">
import UIcon from "../atoms/UIcon.vue";
withDefaults(defineProps<{ kanban?: boolean; modelValue: "list" | "cards" | "kanban"; label?: string }>(), { label: "List or card view" });
defineEmits<{ showKanban: []; "update:modelValue": [value: "list" | "cards"] }>();
</script>
<style scoped>
/* Square icon-only toggles. Inline SVG, never icon-font ligature text,
   so a slow/failed Material Symbols load can never render "view_list"
   as a wide text button. flex:none + max sizes stop header/action rows
   (flex:1 rules) stretching them into long buttons. */
/* inline-size/margin reset: Pico styles [role="group"] as a full-width
   block with bottom margin, which stretched this toggle across its
   header row; the toggle is only ever as wide as its icon buttons. */
.list-card-toggle { display: inline-flex; flex: none; inline-size: fit-content; margin: 0; gap: var(--usx-spacing-xs); align-items: center; }
.list-card-toggle__btn {
  flex: none;
  inline-size: var(--usx-control-size-md, 2.75rem);
  block-size: var(--usx-control-size-md, 2.75rem);
  min-inline-size: var(--usx-control-size-md, 2.75rem);
  max-inline-size: var(--usx-control-size-md, 2.75rem);
  min-block-size: var(--usx-control-size-md, 2.75rem);
  max-block-size: var(--usx-control-size-md, 2.75rem);
  aspect-ratio: 1;
  padding: 0; margin: 0;
  display: inline-grid; place-items: center;
  overflow: hidden;
}
.list-card-toggle__icon { inline-size: 1.25rem; block-size: 1.25rem; display: block; }
</style>
