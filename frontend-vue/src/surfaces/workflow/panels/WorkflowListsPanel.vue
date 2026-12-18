<template>
  <section class="workflow-lists" aria-label="Task lists">
    <UsxTopRow title="Lists" v-model:view="listView" view-label="List display">
      <template #actions>
        <button class="usx-btn" title="Queue" aria-label="Queue" @click="wf.setTab('queue')"><UIcon name="pending_actions" /></button>
        <button class="usx-btn" title="Feeds" aria-label="Feeds" @click="wf.setTab('feeds')"><UIcon name="rss_feed" /></button>
      </template>
    </UsxTopRow>
    <SystemCatalogue hide-view-toggle v-model:view="listView" v-model:query="query" :items="items" view-label="List display" filter-label="Filter lists"
      empty-message="No lists match your filter." @select="openList" />
    <form class="list-actions" @submit.prevent="create">
      <input v-model.trim="newList" class="usx-input" aria-label="New list name" placeholder="New list name" required />
      <button class="usx-btn" type="submit" :disabled="busy || !newList"><UIcon name="add" /> Create list</button>
    </form>
    <p v-if="error" role="alert">{{ error }}</p>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import SystemCatalogue from "../../system/SystemCatalogue.vue";
import UsxTopRow from "../../../skills/molecules/UsxTopRow.vue";
import UIcon from "../../../skills/atoms/UIcon.vue";
import { useWorkflowStore } from "../../../stores/workflow";
import { useShellStore } from "../../../stores/shell";

const wf = useWorkflowStore();
const shell = useShellStore();
const query = ref("");
const listView = ref<"list" | "cards">("list");
const newList = ref("");
const busy = ref(false);
const error = ref("");
const items = computed(() => {
  const filter = query.value.trim().toLowerCase();
  return wf.taskListEntries.filter(item => [item.title, item.id].some(text => text.toLowerCase().includes(filter)));
});

onMounted(async () => {
  try { await wf.fetchLists(); }
  catch (failure) { error.value = failure instanceof Error ? failure.message : "Could not load lists."; }
});

function openList(name: string) {
  wf.openTaskList(name);
  shell.setSidebarMode("binders");
  shell.setSidebarOpen(true);
}

async function create() {
  if (!newList.value || busy.value) return;
  error.value = "";
  busy.value = true;
  try {
    await wf.createList(newList.value);
    wf.activeMissionId = "";
  } catch (failure) {
    error.value = failure instanceof Error ? failure.message : "Could not create list.";
  } finally {
    busy.value = false;
  }
}
</script>

<style scoped>
.workflow-lists { display: grid; align-content: start; gap: var(--usx-spacing-md); min-width: 0; padding: 0; }
.list-actions { display: flex; flex-wrap: wrap; align-items: center; gap: var(--usx-spacing-sm); }
.list-actions :is(input, button) { margin: 0; }
.list-actions input { min-width: 0; max-width: 100%; }
</style>
