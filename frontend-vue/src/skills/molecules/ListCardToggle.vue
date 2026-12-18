<template>
  <div class="list-card-toggle" role="group" :aria-label="label">
    <button type="button" class="usx-btn list-card-toggle__btn" :class="{ 'usx-btn--primary': modelValue === 'list' }"
      :aria-pressed="modelValue === 'list'" aria-label="List view" title="List view" @click="$emit('update:modelValue', 'list')">
      <UIcon name="view_list" aria-hidden="true" /></button>
    <button type="button" class="usx-btn list-card-toggle__btn" :class="{ 'usx-btn--primary': modelValue === 'cards' }"
      :aria-pressed="modelValue === 'cards'" aria-label="Card view" title="Card view" @click="$emit('update:modelValue', 'cards')">
      <UIcon name="grid_view" aria-hidden="true" /></button>
  </div>
</template>
<script setup lang="ts">
import UIcon from "../atoms/UIcon.vue";
withDefaults(defineProps<{ modelValue: "list" | "cards"; label?: string }>(), { label: "List or card view" });
defineEmits<{ "update:modelValue": [value: "list" | "cards"] }>();
</script>
<style scoped>
.list-card-toggle { display: inline-flex; gap: var(--usx-spacing-xs); align-items: center; }
.list-card-toggle__btn { inline-size: var(--usx-control-size-md, 2.5rem); block-size: var(--usx-control-size-md, 2.5rem);
  min-inline-size: var(--usx-control-size-md, 2.5rem); padding: 0; margin: 0; display: inline-grid; place-items: center; }
</style>
