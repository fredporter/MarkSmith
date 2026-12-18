<template>
  <div class="sidebar-mode" role="group" aria-label="Sidebar content">
    <button v-for="mode in modes" :key="mode.id" type="button" class="usx-btn sidebar-mode__btn" :aria-label="mode.label" :title="mode.label" :aria-pressed="shell.sidebarMode === mode.id" @click="shell.setSidebarMode(mode.id)"><UIcon :name="mode.icon" aria-hidden="true" /><span class="sidebar-mode__label">{{ mode.label }}</span></button>
  </div>
</template>
<script setup lang="ts">
import { useShellStore } from '../../stores/shell';
import UIcon from '../atoms/UIcon.vue';
const shell = useShellStore();
const modes = [{ id: 'vault', label: 'Vault', icon: 'folder_open' }, { id: 'binders', label: 'Binders', icon: 'book' }] as const;
</script>
<style scoped>
.sidebar-mode { container-type: inline-size; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: var(--usx-spacing-xs); padding: var(--usx-spacing-sm); border-bottom: 1px solid var(--usx-color-border); background: var(--usx-color-surface-variant); flex-shrink: 0; }
.sidebar-mode__btn { flex: 1; min-width: 0; min-height: var(--usx-control-size-md); margin: 0; padding: var(--usx-spacing-xs) var(--usx-spacing-sm); border: 1px solid transparent; border-radius: var(--usx-radius-lg); box-shadow: none; justify-content: center; gap: var(--usx-spacing-xs); background: transparent; color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-sm); font-weight: var(--usx-font-weight-medium); white-space: nowrap; }
.sidebar-mode__btn :deep(.u-icon) { font-size: var(--usx-font-size-lg); }
.sidebar-mode__btn:hover { background: var(--usx-color-surface-hover); color: var(--usx-color-on-surface); }
.sidebar-mode__btn[aria-pressed="true"] { background: var(--usx-color-primary); color: var(--usx-color-on-primary); box-shadow: var(--usx-shadow-sm); }
.sidebar-mode__btn:focus-visible { outline: 2px solid var(--usx-color-primary); outline-offset: 2px; }
@container (max-width: 14rem) {
  .sidebar-mode__label { display: none; }
  .sidebar-mode__btn { padding-inline: 0; }
}
</style>
