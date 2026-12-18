<template>
  <section class="task-list-catalogue" aria-label="Tasks">
    <UsxTopRow :title="heading" kanban :view="view" view-label="Task display"
      @update:view="view = $event" @show-kanban="view = 'kanban'">
      <template #actions>
        <button class="usx-btn" title="All lists" aria-label="All lists" @click="showLists"><UIcon name="list_alt" /></button>
      </template>
    </UsxTopRow>
    <template v-if="view === 'kanban'">
      <input v-model="query" type="search" class="usx-input" aria-label="Filter tasks" placeholder="Filter tasks..." />
      <TasksPanel :group-tasks="filteredTasks" @select="readerId = $event" />
    </template>
    <SystemCatalogue v-else hide-view-toggle :view="view" v-model:query="query" :items="items" view-label="Task display" filter-label="Filter tasks"
      :empty-message="query.trim() ? 'No tasks match your filter.' : 'No tasks in this list yet.'"
      @select="readerId = $event" />
    <TaskReader v-if="readerTask" :key="readerTask.id" :task="readerTask" @close="readerId = ''" />
    <form class="task-list-actions" @submit.prevent="create">
      <input v-model.trim="title" class="usx-input" aria-label="New task name" placeholder="New task name" required />
      <button class="usx-btn" type="submit" :disabled="busy || !title"><UIcon name="add" /> Create task</button>
    </form>
    <p v-if="error" role="alert">{{ error }}</p>
  </section>
</template>

<script setup lang="ts">
import { computed, defineAsyncComponent, ref, watch } from "vue";
import SystemCatalogue from "../../system/SystemCatalogue.vue";
import UIcon from "../../../skills/atoms/UIcon.vue";
import UsxTopRow from "../../../skills/molecules/UsxTopRow.vue";
import { useShellStore } from "../../../stores/shell";
import { useWorkflowStore } from "../../../stores/workflow";

const TasksPanel = defineAsyncComponent(() => import("./TasksPanel.vue"));
const TaskReader = defineAsyncComponent(() => import("./TaskReader.vue"));
const wf = useWorkflowStore();
const shell = useShellStore();
const query = ref("");
const title = ref("");
const error = ref("");
const busy = ref(false);
const view = ref<"list" | "cards" | "kanban">("list");
const readerId = ref("");
const readerTask = computed(() => wf.orderedContextTasks.find(task => task.id === readerId.value));
const heading = computed(() => wf.missions.find(item => item.id === wf.activeMissionId)?.title
  || wf.binders.find(item => item.id === wf.activeBinderId)?.title || wf.activeList || "Tasks");
const filteredTasks = computed(() => {
  const filter = query.value.trim().toLowerCase();
  return wf.orderedContextTasks.filter(task => !filter
    || [task.title, task.description, task.status].some(value => value.toLowerCase().includes(filter)));
});
const items = computed(() => filteredTasks.value.map(task => ({
  id: task.id,
  title: task.title,
  description: [task.status.replaceAll("_", " "), task.due && `Due ${task.due}`, task.description].filter(Boolean).join(" · "),
  icon: task.status === "completed" ? "task_alt" : "checklist",
})));

watch(() => [wf.activeList, wf.activeBinderId, wf.activeMissionId], () => {
  readerId.value = "";
  view.value = "list";
  query.value = "";
});

function showLists() {
  if (shell.sidebarMode === "binders") shell.setSidebarOpen(false);
  wf.selectMission("");
  wf.showList();
}

async function create() {
  if (!title.value || busy.value) return;
  busy.value = true;
  error.value = "";
  try { await wf.createTask(title.value); }
  catch (failure) { error.value = failure instanceof Error ? failure.message : "Could not create task."; }
  finally { busy.value = false; }
}
</script>

<style scoped>
.task-list-catalogue { display: grid; grid-template-columns: minmax(0, 1fr); align-content: start; gap: var(--usx-spacing-md); padding: 0; min-width: 0; }
.task-list-actions { display: flex; flex-wrap: wrap; align-items: center; gap: var(--usx-spacing-sm); }
.task-list-actions :is(input, button) { margin: 0; }
.task-list-actions input { min-width: 0; max-width: 100%; }
</style>
