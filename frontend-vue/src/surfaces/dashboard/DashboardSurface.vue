<template>
  <div class="surface">
    <div class="surface__content">
      <section class="surface__panel" aria-label="MarkSmith home">
        <h1>MarkSmith</h1>
        <p>Vault, editor, skills and documentation. Sibling products keep their own homes.</p>
        <div class="app-actions">
          <RouterLink class="usx-btn" to="/vault">Vault</RouterLink>
          <RouterLink class="usx-btn" to="/workflow?tab=editor">Editor</RouterLink>
          <RouterLink class="usx-btn" to="/workflow?tab=mission-control">Workflow</RouterLink>
          <RouterLink class="usx-btn" to="/documentation?tab=wiki">Documentation</RouterLink>
          <RouterLink class="usx-btn" to="/workflow?tab=skills">Skills</RouterLink>
        </div>
        <p v-if="connectionSetupNeeded">
          Set up your local profile and workspace.
          <button class="usx-btn" type="button" @click="router.push('/setup')">Set up workspace</button>
        </p>
      </section>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * @component DashboardSurface
 * @description Simple vault/editor home. The 2027 hub card matrix stays in
 * DashboardHubSurface.vue and is not routed in phase 1.
 */
import { onMounted, ref } from "vue";
import { useRouter } from "vue-router";

const router = useRouter();
const connectionSetupNeeded = ref(false);

onMounted(async () => {
  try {
    const response = await fetch("/api/connections", { signal: AbortSignal.timeout(3000) });
    if (!response.ok) return;
    const state = await response.json();
    connectionSetupNeeded.value = !state.setup?.completed && !state.setup?.deferred;
  } catch {
    connectionSetupNeeded.value = false;
  }
});
</script>
