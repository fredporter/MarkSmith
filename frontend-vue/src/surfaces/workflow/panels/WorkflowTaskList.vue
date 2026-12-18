<template>
  <section class="task-list-catalogue" aria-label="Tasks">
    <UsxTopRow :title="heading" kanban :view="view" view-label="Task display"
      @update:view="switchView" @show-kanban="emit('navigate', 'kanban')">
      <template #actions>
        <select v-if="view === 'kanban' && !settings.advancedView" aria-label="Mission" :value="wf.currentTaskList"
          @change="wf.selectTaskList(($event.target as HTMLSelectElement).value)">
          <option v-if="!wf.taskListEntries.length" disabled value="">No missions</option>
          <option v-for="entry in wf.taskListEntries" :key="entry.id" :value="entry.id">{{ entry.title }}</option>
        </select>
        <button v-else class="usx-btn" title="Task Lists" aria-label="Task Lists" @click="emit('navigate', 'tasks')"><UIcon name="list_alt" /></button>
      </template>
    </UsxTopRow>
    <p v-if="view === 'kanban' && !wf.currentTaskList" role="status">
      {{ wf.loading ? 'Loading missions…' : 'Create a mission to start a board.' }}
    </p>
    <template v-else-if="view === 'kanban'">
      <input v-model="query" type="search" class="usx-input" aria-label="Filter tasks" placeholder="Filter tasks..." />
      <TasksPanel :group-tasks="filteredTasks" @select="readerId = $event" />
    </template>
    <SystemCatalogue v-else hide-view-toggle :view="view" v-model:query="query" :items="items" view-label="Task display" filter-label="Filter tasks"
      :empty-message="query.trim() ? 'No tasks match your filter.' : 'No tasks in this list yet.'"
      @select="readerId = $event">
      <template #badge="{ id }">
        <UBadge v-if="completed.has(id)" type="success" pill size="sm">Completed</UBadge>
      </template>
    </SystemCatalogue>
    <Teleport v-if="readerTask" to=".workflow-layout">
      <TaskReader :key="readerTask.id" :task="readerTask" @close="readerId = ''" />
    </Teleport>
  </section>
</template>

<script setup lang="ts">
import { usePanelView } from "../../../composables/usePanelView";
import { computed, defineAsyncComponent, ref, watch } from "vue";
import SystemCatalogue from "../../system/SystemCatalogue.vue";
import UBadge from "../../../skills/atoms/UBadge.vue";
import UIcon from "../../../skills/atoms/UIcon.vue";
import UsxTopRow from "../../../skills/molecules/UsxTopRow.vue";
import { useWorkflowStore } from "../../../stores/workflow";
import { useSettingsStore } from "../../../stores/settings";

const TasksPanel = defineAsyncComponent(() => import("./TasksPanel.vue"));
const TaskReader = defineAsyncComponent(() => import("./TaskReader.vue"));
const wf = useWorkflowStore();
const settings = useSettingsStore();
const emit = defineEmits<{ navigate: [tab: "tasks" | "kanban"] }>();
const query = ref("");
const catalogueView = usePanelView("tasks", "list");
const view = computed(() => wf.activeTab === "kanban" ? "kanban" : catalogueView.value);
function switchView(mode: "list" | "cards") {
  catalogueView.value = mode;
  wf.setTab("tasks");
}
const props = defineProps<{ creating: boolean }>();
const readerId = ref("");
watch([() => props.creating, () => wf.activeTab], () => { readerId.value = ""; });
const readerTask = computed(() => wf.orderedContextTasks.find(task => task.id === readerId.value));
const heading = computed(() => view.value === "kanban" ? (settings.advancedView ? "Developer Board" : "Board")
  : wf.taskListEntries.find(item => item.id === wf.currentTaskList)?.title || "Tasks");
const filteredTasks = computed(() => {
  const filter = query.value.trim().toLowerCase();
  return wf.orderedContextTasks.filter(task => !filter
    || [task.title, task.description, task.status].some(value => value.toLowerCase().includes(filter)));
});
const completed = computed(() => new Set(filteredTasks.value.filter(task => task.status === "completed").map(task => task.id)));
const items = computed(() => filteredTasks.value.map(task => ({
  id: task.id,
  title: task.title,
  description: [completed.value.has(task.id) ? "" : task.status.replaceAll("_", " "), task.due && `Due ${task.due}`, task.description].filter(Boolean).join(" · "),
  icon: task.status === "completed" ? "task_alt" : "checklist",
})));

watch(() => [wf.activeList, wf.activeBinderId, wf.activeMissionId], () => {
  readerId.value = "";
  query.value = "";
});
</script>

<style scoped>
.task-list-catalogue { display: grid; grid-template-columns: minmax(0, 1fr); align-content: start; gap: var(--usx-spacing-md); padding: 0; min-width: 0; }
.task-list-catalogue :deep(.catalogue--list .u-badge) { justify-self: start; }
.task-list-catalogue :deep(.catalogue--cards .u-badge) { justify-self: center; }
</style>
