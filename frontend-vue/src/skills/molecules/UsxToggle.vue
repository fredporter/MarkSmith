<template>
  <button
    type="button"
    class="usx-toggle"
    :class="{ 'usx-toggle--on': modelValue }"
    role="switch"
    :aria-checked="modelValue"
    :aria-label="ariaLabel"
    :disabled="disabled"
    @click="emit('update:modelValue', !modelValue)"
  >
    <span class="usx-toggle__track" aria-hidden="true"><span class="usx-toggle__thumb" /></span>
    <span class="usx-toggle__label">{{ modelValue ? onLabel : offLabel }}</span>
  </button>
</template>

<script setup lang="ts">
withDefaults(defineProps<{ modelValue: boolean; disabled?: boolean; ariaLabel?: string; onLabel?: string; offLabel?: string }>(), { disabled: false, ariaLabel: undefined, onLabel: "ON", offLabel: "OFF" });
const emit = defineEmits<{ "update:modelValue": [value: boolean] }>();
</script>

<style scoped>
.usx-toggle { display: inline-flex; align-items: center; gap: var(--usx-spacing-xs); min-height: var(--usx-toggle-height); padding: var(--usx-spacing-xs); background: transparent; border: 0; color: var(--usx-color-on-surface-muted); font: inherit; font-size: var(--usx-font-size-sm); font-weight: var(--usx-font-weight-semibold); cursor: pointer; }
.usx-toggle__track { display: inline-flex; align-items: center; width: var(--usx-toggle-track-width); height: var(--usx-toggle-track-height); padding: var(--usx-spacing-xs); box-sizing: border-box; border-radius: var(--usx-radius-full); background: var(--usx-color-surface-variant); border: var(--usx-border-width) solid var(--usx-color-border); transition: background var(--usx-transition-fast, 120ms); }
.usx-toggle__thumb { width: var(--usx-toggle-thumb-size); height: var(--usx-toggle-thumb-size); border-radius: var(--usx-radius-full); background: var(--usx-color-on-surface-muted); transition: transform var(--usx-transition-fast, 120ms), background var(--usx-transition-fast, 120ms); }
.usx-toggle--on { color: var(--usx-color-primary); }
.usx-toggle--on .usx-toggle__track { background: var(--usx-color-primary); border-color: var(--usx-color-primary); }
.usx-toggle--on .usx-toggle__thumb { transform: translateX(var(--usx-toggle-thumb-travel)); background: var(--usx-color-on-primary); }
.usx-toggle:focus-visible { outline: var(--usx-focus-ring-width, 2px) solid var(--usx-color-primary); outline-offset: 2px; border-radius: var(--usx-radius-full); }
.usx-toggle:disabled { opacity: 0.5; cursor: not-allowed; }
</style>
