<template>
  <section class="dev-flow" aria-labelledby="dev-flow-heading">
    <h2 id="dev-flow-heading">Developer</h2>
    <p class="dev-flow__note">Developer Mode · Wizard workspace · signed in as {{ identity.displayName }} (profile unchanged). Dev tasks stay in the Wizard workspace and are excluded from Muse goal/task lists.</p>
    <h3>Dev Task Lists</h3>
    <div class="dev-flow__grid">
      <button v-for="entry in wf.taskListEntries" :key="entry.id" type="button" class="dev-flow__card" @click="open(entry.id)">
        <strong>{{ entry.title }}</strong><span>{{ entry.description }}</span>
      </button>
      <section class="dev-flow__card" aria-labelledby="dev-roadmap">
        <h3 id="dev-roadmap">Roadmap</h3>
        <p><strong>Doing:</strong> Developer Mode, Snackbar 1.0.0, Feedmachine workspaces</p>
        <p><strong>Next:</strong> registry formalised, lean queue burn-down, Cronova Wizard agents</p>
        <p class="dev-flow__note">Source: <code>docs/DEV-BOARD.md</code></p>
      </section>
    </div>
  </section>
</template>
<script setup lang="ts">
import { useIdentityStore } from "../../../stores/identity";
import { useWorkflowStore } from "../../../stores/workflow";
const identity = useIdentityStore();
const wf = useWorkflowStore();
function open(id: string) { wf.selectTaskList(id); wf.activeTab = "kanban"; }
</script>
<style scoped>
.dev-flow { display: grid; gap: var(--usx-spacing-md); min-inline-size: 0; }
.dev-flow h2, .dev-flow h3 { margin: 0; }
.dev-flow__note { color: var(--usx-color-on-surface-muted); margin: 0; overflow-wrap: anywhere; }
.dev-flow__grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(16rem, 100%), 1fr)); gap: var(--usx-spacing-md); }
.dev-flow__card { display: grid; gap: var(--usx-spacing-sm); justify-items: start; text-align: start; padding: var(--usx-spacing-md); border: 1px solid var(--usx-color-border); border-radius: var(--usx-radius-md); background: var(--usx-color-surface); color: inherit; }
.dev-flow__card p { margin: 0; }
</style>
