<template>
  <span class="u-select-chevron">
    <slot />
    <UIcon class="u-select-chevron__icon" name="expand_more" :size="20" aria-hidden="true" />
  </span>
</template>

<script setup lang="ts">
import UIcon from "./UIcon.vue";
</script>

<style scoped>
.u-select-chevron {
  position: relative;
  display: block;
  min-inline-size: 0;
}

.u-select-chevron :slotted(select) {
  appearance: none;
  box-sizing: border-box;
  inline-size: 100%;
  min-inline-size: 0;
  min-block-size: var(--usx-touch-min);
  margin: 0;
  padding-inline: var(--usx-spacing-md) calc(var(--usx-touch-min) + var(--usx-spacing-md));
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  background: var(--usx-color-surface);
  color: var(--usx-color-on-surface);
  font: inherit;
  text-overflow: ellipsis;
  box-shadow: none;
}

.u-select-chevron :slotted(select:focus) {
  box-shadow: none;
}

.u-select-chevron :slotted(select:focus-visible) {
  outline: 2px solid var(--usx-color-primary);
  outline-offset: -2px;
}

/* Chevron-down in its own box: a full-height compartment at the
   inline end of the picker, same on every dropdown. */
.u-select-chevron__icon {
  position: absolute;
  inset-block: 0;
  inset-inline-end: 0;
  inline-size: var(--usx-touch-min);
  display: grid;
  place-items: center;
  border-inline-start: var(--usx-border-width) solid var(--usx-color-border);
  border-start-end-radius: var(--usx-radius-md);
  border-end-end-radius: var(--usx-radius-md);
  background: var(--usx-color-surface-variant, var(--usx-color-surface));
  color: var(--usx-color-on-surface-muted);
  pointer-events: none;
}
</style>
