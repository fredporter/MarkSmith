<template>
  <section class="dev-flow" aria-labelledby="dev-flow-heading">
    <h2 id="dev-flow-heading">Dev Flow</h2>
    <p class="dev-flow__note">
      Developer Mode · Wizard workspace · signed in as {{ identity.displayName }}
      (profile unchanged). Dev tasks stay in the Wizard workspace and are
      excluded from Muse goal/task lists.
    </p>
    <nav class="dev-flow__links" aria-label="Developer destinations">
      <RouterLink class="usx-btn" to="/workflow?tab=kanban">Dev Tasks</RouterLink>
      <RouterLink class="usx-btn" to="/workflow?tab=tasks">Roadmap</RouterLink>
      <RouterLink class="usx-btn" to="/workflow?tab=skills">Dev Skills</RouterLink>
      <RouterLink class="usx-btn" to="/system?tab=advanced">Developer tools</RouterLink>
    </nav>
    <div class="dev-flow__grid">
      <section aria-labelledby="dev-doing"><h3 id="dev-doing">Doing</h3>
        <ul><li>Developer Mode swap: Wizard role, Dev Skills, Dev Flow</li>
        <li>Snackbar surface pass, then 1.0.0</li>
        <li>Feedmachine workspaces: fredporter / fitzroysttheatre / wizard</li></ul>
      </section>
      <section aria-labelledby="dev-next"><h3 id="dev-next">Next</h3>
        <ul><li>Skills / Agents / Feeds registry formalised</li>
        <li>Backend lean queue burn-down under the USX gate</li>
        <li>Cronova Wizard agents: report-only, approval-gated PRs</li></ul>
      </section>
    </div>
    <p class="dev-flow__note">Roadmap source: <code>docs/DEV-BOARD.md</code> — markdown, text-editable, Fred approves moves. Turn Developer Mode off to return to User Workflow.</p>
  </section>
</template>
<script setup lang="ts">
import { RouterLink } from "vue-router";
import { useIdentityStore } from "../../../stores/identity";
const identity = useIdentityStore();
</script>
<style scoped>
.dev-flow { display: grid; gap: var(--usx-spacing-md); min-inline-size: 0; }
.dev-flow h2, .dev-flow h3 { margin: 0; }
.dev-flow__note { color: var(--usx-color-on-surface-muted); margin: 0; overflow-wrap: anywhere; }
.dev-flow__links { display: flex; flex-wrap: wrap; gap: var(--usx-spacing-sm); }
.dev-flow__grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(16rem, 100%), 1fr)); gap: var(--usx-spacing-md); }
.dev-flow__grid section { padding: var(--usx-spacing-md); border: 1px solid var(--usx-color-border); border-radius: var(--usx-radius-md); }
.dev-flow ul { margin: var(--usx-spacing-sm) 0 0; padding-inline-start: var(--usx-spacing-lg); }
</style>
