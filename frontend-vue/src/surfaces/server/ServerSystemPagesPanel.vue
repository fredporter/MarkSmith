<template>
  <div class="system-pages">
    <header class="system-pages__header">
      <h2>System Pages</h2>
      <p>Fallback and recovery pages served at /system/&lt;code&gt;.</p>
    </header>
    <div class="system-pages__grid">
      <RouterLink
        v-for="page in SYSTEM_PAGES"
        :key="page.id"
        class="system-pages__card"
        :to="`/system/${page.id.toLowerCase()}`"
      >
        <span class="material-symbols-outlined system-pages__icon">{{ page.icon }}</span>
        <span class="system-pages__title">{{ page.title }}</span>
        <span class="system-pages__code">{{ page.id }}</span>
      </RouterLink>
    </div>
  </div>
</template>

<script setup lang="ts">
import { SYSTEM_PAGES } from "../system/systemPages";
</script>

<style scoped>
.system-pages { display: flex; flex-direction: column; gap: var(--usx-spacing-md); }
.system-pages__header h2 { margin: 0; font-size: var(--usx-font-size-xl); color: var(--usx-color-on-surface); }
.system-pages__header p { margin: var(--usx-spacing-xs) 0 0; font-size: var(--usx-font-size-sm); color: var(--usx-color-on-surface-muted); }
.system-pages__grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: var(--usx-spacing-md); }
.system-pages__card {
  display: flex; align-items: center; gap: var(--usx-spacing-sm);
  padding: var(--usx-card-padding);
  background: var(--usx-color-surface-variant);
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-lg);
  color: var(--usx-color-on-surface); text-decoration: none;
}
.system-pages__card:hover { border-color: var(--usx-color-primary); }
.system-pages__icon { color: var(--usx-color-primary); font-size: var(--usx-font-size-xl); }
.system-pages__title { flex: 1; min-width: 0; font-size: var(--usx-font-size-sm); font-weight: var(--usx-font-weight-semibold); }
.system-pages__code { font-family: var(--usx-font-family-mono); font-size: var(--usx-font-size-xs); color: var(--usx-color-on-surface-muted); }
</style>
