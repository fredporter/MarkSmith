<template>
  <section class="dev-skills" aria-labelledby="dev-skills-heading">
    <h2 id="dev-skills-heading">Developer Skills</h2>
    <p class="dev-skills__note">
      Developer Mode replaces Workflow Skills with Developer Skills (Wizard workspace).
      Device Skills stay in SnackMachine in both modes; turn Developer Mode off for Workflow Skills.
    </p>
    <p v-if="loading" role="status">Loading Developer Skills…</p>
    <p v-else-if="error" role="alert">{{ error }}</p>
    <ul v-else class="dev-skills__list">
      <li v-for="skill in skills" :key="skill.id">
        <strong>{{ skill.id }}</strong><span>{{ skill.owner }}</span>
      </li>
    </ul>
    <RouterLink class="usx-btn" to="/snackbar?tab=skills">Device Skills in SnackMachine</RouterLink>
  </section>
</template>
<script setup lang="ts">
import { onMounted, ref } from "vue";
import { RouterLink } from "vue-router";
import { UCORE_BASE } from "../../../api/base";
interface DevSkill { id: string; owner: string }
const skills = ref<DevSkill[]>([]);
const loading = ref(true);
const error = ref("");
onMounted(async () => {
  try {
    const r = await fetch(`${UCORE_BASE}/api/registry`, { signal: AbortSignal.timeout(8000) });
    if (!r.ok) throw new Error("registry unavailable");
    const data = await r.json();
    skills.value = Array.isArray(data?.skills?.dev) ? data.skills.dev : [];
    if (!skills.value.length) error.value = "No Developer Skills are registered yet.";
  } catch { error.value = "Developer Skills registry unavailable. Reload to try again."; }
  finally { loading.value = false; }
});
</script>
<style scoped>
.dev-skills { display: grid; gap: var(--usx-spacing-md); justify-items: start; min-inline-size: 0; }
.dev-skills h2 { margin: 0; }
.dev-skills__note { color: var(--usx-color-on-surface-muted); margin: 0; overflow-wrap: anywhere; }
.dev-skills__list { display: grid; gap: var(--usx-spacing-sm); margin: 0; padding: 0; list-style: none; inline-size: 100%; }
.dev-skills__list li { display: flex; flex-wrap: wrap; gap: var(--usx-spacing-sm); justify-content: space-between; padding: var(--usx-spacing-md); border: 1px solid var(--usx-color-border); border-radius: var(--usx-radius-md); overflow-wrap: anywhere; }
</style>
