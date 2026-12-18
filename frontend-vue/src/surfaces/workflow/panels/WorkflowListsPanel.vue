<template>
  <section class="workflow-lists" aria-label="Task lists">
    <UsxTopRow title="Task Lists">
      <template #actions>
        <button class="usx-btn" title="Feeds" aria-label="Feeds" @click="wf.setTab('feeds')"><UIcon name="rss_feed" /></button>
      </template>
    </UsxTopRow>
    <SystemCatalogue hide-view-toggle view="cards" v-model:query="query" :groups="groups" view-label="List display" filter-label="Filter missions and binders"
      empty-message="No missions or binders match your filter." @select="openList" />
    <button type="button" class="usx-btn" @click="$emit('create')"><UIcon name="add" /> New Mission</button>
  </section>
</template>

<script setup lang="ts">
import { computed, ref } from "vue";
import SystemCatalogue from "../../system/SystemCatalogue.vue";
import UsxTopRow from "../../../skills/molecules/UsxTopRow.vue";
import UIcon from "../../../skills/atoms/UIcon.vue";
import { useWorkflowStore } from "../../../stores/workflow";
import { useShellStore } from "../../../stores/shell";

defineEmits<{ create: [] }>();
const wf = useWorkflowStore();
const shell = useShellStore();
const query = ref("");
const groups = computed(() => {
  const filter = query.value.trim().toLowerCase();
  if (!filter) return wf.taskListGroups;
  return wf.taskListGroups.map(group => ({
    ...group,
    items: group.items.filter(item => [item.title, item.id].some(text => text.toLowerCase().includes(filter))),
  }));
});

function openList(name: string) {
  wf.openTaskList(name);
  shell.setSidebarMode("binders");
  shell.setSidebarOpen(true);
}

</script>

<style scoped>
.workflow-lists { display: grid; align-content: start; gap: var(--usx-spacing-md); min-width: 0; padding: 0; }
</style>
