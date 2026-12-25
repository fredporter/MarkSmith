<template>
  <section class="sonic-card">
    <div class="sonic-card-header"><h2>Agent shells</h2></div>
    <p>MarkSmith driven by other agents — one Universal contract, registry in config/agent-shells.toml.</p>
    <ul class="shell-list">
      <li v-for="s in shells" :key="s.id">
        <strong>{{ s.name }}</strong>
        <span>{{ s.role }}</span>
        <span>{{ s.installed ? (s.version || 'installed') : 'not installed' }}</span>
      </li>
    </ul>
    <p v-if="error">{{ error }}</p>
  </section>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'

interface Shell { id: string; name: string; role: string; installed: boolean; version?: string }
const shells = ref<Shell[]>([])
const error = ref('')
onMounted(async () => {
  try {
    const r = await fetch('/api/agent-shells')
    if (!r.ok) throw new Error(`agent-shells ${r.status}`)
    shells.value = (await r.json()).shells
  } catch (e) {
    error.value = `Agent shells unavailable: ${e instanceof Error ? e.message : e}`
  }
})
</script>

<style scoped>
.shell-list { list-style: none; padding: 0; display: grid; gap: var(--usx-spacing-xs); }
.shell-list li { display: flex; gap: var(--usx-spacing-sm); flex-wrap: wrap; }
</style>
