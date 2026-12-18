<template>
  <nav v-if="taskMode" ref="listNav" class="binder-browser binder-browser--lists" aria-label="Binders">
    <template v-for="group in taskGroups" :key="group.label">
      <h2 class="binder-browser__title">{{ group.label }}</h2>
      <button v-for="entry in group.items" :key="entry.id" class="usx-btn"
        :aria-current="entry.id === currentList ? 'page' : undefined"
        :title="entry.title" @click="wf.openTaskList(entry.id)">
        <span>{{ entry.title }}</span>
        <small>{{ entry.description }}</small>
      </button>
    </template>
  </nav>
  <nav v-else class="binder-browser" aria-label="Binders">
    <header class="binder-browser__header">
      <h2 class="binder-browser__title">Library</h2>
      <button class="usx-btn binder-browser__new" @click="createBinder" aria-label="Create new binder">
        <UIcon name="add" /><span>New Binder</span>
      </button>
    </header>

    <div v-if="loading" class="binder-browser__loading">
      <USpinner :size="24" /> Loading binders...
    </div>

    <div v-else-if="error" class="binder-browser__error">
      <UIcon name="mdi:alert-circle-outline" /> {{ error }}
      <UButton size="sm" @click="fetchBinders">Retry</UButton>
    </div>

    <template v-else>
      <section v-if="binders.length === 0" class="binder-browser__empty">
        <UIcon name="mdi:book-outline" />
        <p>No binders yet</p>
        <UButton size="sm" variant="primary" @click="createBinder">Create your first binder</UButton>
      </section>

      <section v-else v-for="group in binderGroups" :key="group.label" class="binder-browser__list" :aria-label="group.label">
        <h2 class="binder-browser__title">{{ group.label }}</h2>
        <article
          v-for="binder in group.items"
          :key="binder.id"
          class="binder-browser__item"
          :class="{ 'binder-browser__item--active': wf.activeBinderId === binder.id }"
        >
          <button type="button" class="usx-btn binder-browser__item-main" @click="openBinder(binder.id)">
            <span class="binder-browser__item-tile" aria-hidden="true"><UIcon name="book" class="binder-browser__item-icon" /></span>
            <div class="binder-browser__item-info">
              <strong class="binder-browser__item-title">{{ binder.title || binder.id }}</strong>
              <div class="binder-browser__item-meta">
                <span class="binder-status-badge" :class="`binder-status-badge--${binder.state || 'draft_brief'}`">
                  {{ (binder.state || 'draft_brief').replaceAll('_', ' ') }}
                </span>
                <span v-if="binderTaskCount(binder.id) > 0" class="binder-browser__task-count">
                  {{ binderTaskCount(binder.id) }} task{{ binderTaskCount(binder.id) !== 1 ? 's' : '' }}
                </span>
              </div>
            </div>
          </button>

          <div class="binder-browser__item-actions">
            <button class="usx-btn binder-browser__action-btn" @click.stop="toggleBinderMissions(binder.id)" :title="'Activity for ' + (binder.title || binder.id)">
              <UIcon name="flag" />
            </button>
            <button class="usx-btn binder-browser__action-btn" @click.stop="toggleBinderTasks(binder.id)" :title="'Tasks for ' + (binder.title || binder.id)">
              <UIcon name="checklist" />
            </button>
          </div>

          <div v-if="expandedBinderMissions.has(binder.id)" class="binder-browser__missions">
            <p v-if="binderMissions(binder.id).length === 0" class="binder-browser__empty-nested">No linked activity</p>
            <button v-for="mission in binderMissions(binder.id)" :key="mission.id" class="usx-btn binder-browser__mission" @click="selectMission(mission, binder.id)" :aria-current="wf.activeMissionId === mission.id ? 'page' : undefined">
              <UIcon name="flag" class="binder-browser__mission-icon" />
              <span class="binder-browser__mission-title">{{ mission.title }}</span>
              <span class="binder-browser__mission-status">{{ mission.status }}</span>
              <UIcon name="chevron_right" class="binder-browser__mission-chevron" />
            </button>
          </div>

          <div v-if="expandedBinderTasks.has(binder.id)" class="binder-browser__tasks">
            <p v-if="binderTasks(binder.id).length === 0" class="binder-browser__empty-nested">No tasks in this binder</p>
            <button v-for="task in binderTasks(binder.id)" :key="task.id" class="usx-btn binder-browser__task" @click="openTask(task)" :aria-current="wf.selectedTask?.id === task.id ? 'page' : undefined">
              <UIcon :name="task.status === 'completed' ? 'check_circle' : 'radio_button_unchecked'" class="binder-browser__task-icon" />
              <span class="binder-browser__task-title">{{ task.title }}</span>
              <span class="binder-browser__task-status">{{ task.status }}</span>
            </button>
            <button class="usx-btn binder-browser__task binder-browser__task--new" @click="createTaskForBinder(binder.id)">
              <UIcon name="add" /> Add task to this binder
            </button>
          </div>
        </article>
      </section>
    </template>
  </nav>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from "vue";
import { useWorkflowStore } from "@/stores/workflow";
import UIcon from "../atoms/UIcon.vue";
import UButton from "../atoms/UButton.vue";
import USpinner from "../atoms/USpinner.vue";
import { router } from "@/router";

const wf = useWorkflowStore();

const loading = ref(false);
const error = ref<string | null>(null);
const expandedBinderMissions = ref<Set<string>>(new Set());
const expandedBinderTasks = ref<Set<string>>(new Set());

const binders = computed(() => wf.binders);
function grouped<T>(items: T[], isMission: (item: T) => boolean) {
  const missions: T[] = [];
  const collections: T[] = [];
  for (const item of items) (isMission(item) ? missions : collections).push(item);
  return [{ label: "Missions", items: missions }, { label: "Binders", items: collections }]
    .filter(group => group.items.length);
}
const taskGroups = computed(() => {
  const ids = new Set(wf.missionEntries.map(entry => entry.id));
  return grouped(wf.taskListEntries, entry => ids.has(entry.id));
});
const binderGroups = computed(() => {
  const ids = new Set(wf.missionEntries.map(entry => entry.binder));
  return grouped(binders.value, binder => ids.has(binder.id));
});
const taskMode = computed(() => router.currentRoute.value.path === "/workflow" && ["tasks", "kanban"].includes(wf.activeTab));
const listNav = ref<HTMLElement>();
const currentList = computed(() => wf.currentTaskList);
watch([listNav, currentList, () => wf.taskListEntries.length], () => {
  listNav.value?.querySelector('[aria-current="page"]')?.scrollIntoView({ block: "nearest" });
}, { flush: "post" });

function binderMissions(binderId: string) {
  return wf.missions.filter(mission => mission.binder === binderId);
}

function binderTasks(binderId: string) {
  return wf.tasks.filter(task => task.binder === binderId);
}

function binderTaskCount(binderId: string): number {
  return binderTasks(binderId).length;
}

async function fetchBinders() {
  loading.value = true;
  error.value = null;
  try {
    await wf.fetchBinders();
  } catch (e: any) {
    error.value = e.message || "Failed to load binders";
  } finally {
    loading.value = false;
  }
}

async function createBinder() {
  wf.requestBinderCreation();
  await router.push({ path: "/workflow", query: { tab: "mission-control" } });
}

function openBinder(binderId: string) {
  wf.showBinder(binderId);
  router.push({ path: "/workflow", query: { tab: "binder", binder: binderId } });
}

function selectMission(mission: any, binderId: string) {
  wf.selectMission(mission.id);
  router.push({ path: "/workflow", query: { tab: "mission-control", mission: mission.id, binder: binderId } });
}

function toggleBinderMissions(binderId: string) {
  const next = new Set(expandedBinderMissions.value);
  if (next.has(binderId)) next.delete(binderId);
  else next.add(binderId);
  expandedBinderMissions.value = next;
  const tasks = new Set(expandedBinderTasks.value);
  tasks.delete(binderId);
  expandedBinderTasks.value = tasks;
}

function toggleBinderTasks(binderId: string) {
  const next = new Set(expandedBinderTasks.value);
  if (next.has(binderId)) next.delete(binderId);
  else next.add(binderId);
  expandedBinderTasks.value = next;
  const missions = new Set(expandedBinderMissions.value);
  missions.delete(binderId);
  expandedBinderMissions.value = missions;
}

function createTaskForBinder(binderId: string) {
  const title = window.prompt("Task title", "");
  if (!title?.trim()) return;
  wf.createTask(title.trim(), "", binderId).catch((e: any) => {
    error.value = e.message || "Could not create task";
  });
}

function openTask(task: any) {
  wf.openTask(task);
  router.push({ path: "/workflow", query: { tab: "editor", task: task.id } });
}

onMounted(() => {
  if (!wf.binders.length) void fetchBinders();
});

watch(() => wf.activeBinderId, (newBinderId) => {
  if (newBinderId) {
    expandedBinderMissions.value.add(newBinderId);
  }
});
</script>

<style scoped>
.binder-browser {
  container-type: inline-size;
  display: flex;
  flex-direction: column;
  gap: var(--usx-spacing-sm);
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: var(--usx-spacing-xs);
}

.binder-browser--lists {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  grid-auto-rows: max-content;
  align-content: start;
  padding: var(--usx-spacing-xs);
}
.binder-browser--lists .usx-btn {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  height: auto;
  max-height: none;
  min-width: 0;
  gap: var(--usx-spacing-xs);
  font-size: var(--usx-font-size-sm);
  text-align: start;
  justify-items: start;
  white-space: normal;
  overflow-wrap: anywhere;
  padding: var(--usx-spacing-sm);
  margin: 0;
}
.binder-browser--lists .usx-btn[aria-current] {
  border-color: var(--usx-color-primary);
  color: var(--usx-color-primary);
}
.binder-browser--lists small { font-size: var(--usx-font-size-xs); }

.binder-browser__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--usx-spacing-sm);
  padding: 0;
  border-bottom: 0;
  flex-shrink: 0;
}

.binder-browser__title {
  margin: 0;
  font-size: var(--usx-font-size-xs);
  font-weight: var(--usx-font-weight-semibold);
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--usx-color-on-surface-muted);
}

.binder-browser__new {
  min-height: var(--usx-control-size-md);
  padding: 0 var(--usx-spacing-sm);
  font-size: var(--usx-font-size-xs);
}

.binder-browser__loading,
.binder-browser__error {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: var(--usx-spacing-sm);
  padding: var(--usx-spacing-lg);
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
}

.binder-browser__error {
  color: var(--usx-color-danger);
}

.binder-browser__empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: var(--usx-spacing-sm);
  padding: var(--usx-spacing-xl);
  color: var(--usx-color-on-surface-muted);
  text-align: center;
}

.binder-browser__empty .u-icon {
  font-size: var(--usx-font-size-2xl);
  opacity: 0.5;
}

.binder-browser .binder-browser__list {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  grid-auto-rows: max-content;
  margin: 0;
  padding: 0;
  gap: var(--usx-spacing-sm);
}

.binder-browser .binder-browser__item {
  margin: 0;
  padding: 0;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 0;
  border: 1px solid var(--usx-color-border);
  border-radius: var(--usx-radius-lg);
  background: var(--usx-color-surface-raised);
  box-shadow: var(--usx-shadow-sm);
  overflow: hidden;
  transition: border-color var(--usx-transition-fast), box-shadow var(--usx-transition-fast);
}

.binder-browser__item--active {
  border-color: var(--usx-color-primary);
  box-shadow: 0 0 0 1px color-mix(in srgb, var(--usx-color-primary) 30%, transparent);
}

.binder-browser .binder-browser__item-main {
  margin: 0;
  height: auto;
  max-height: none;
  min-width: 0;
  display: flex;
  align-items: center;
  gap: var(--usx-spacing-md);
  padding: var(--usx-spacing-md);
  cursor: pointer;
  min-height: var(--usx-control-size-md);
  width: 100%;
  border: 0;
  background: transparent;
  color: inherit;
  text-align: left;
  font: inherit;
}
.binder-browser__item-main:focus-visible { outline: 2px solid var(--usx-color-primary); outline-offset: -2px; }
.binder-browser__item-tile { display: inline-flex; align-items: center; justify-content: center; flex-shrink: 0; width: var(--usx-control-size-md); height: var(--usx-control-size-md); border-radius: var(--usx-radius-md); background: color-mix(in srgb, var(--usx-color-primary) 12%, transparent); }

.binder-browser__item-main:hover {
  background: var(--usx-color-surface-hover);
}

.binder-browser__item-icon {
  font-size: var(--usx-font-size-xl);
  color: var(--usx-color-primary);
  flex-shrink: 0;
}

.binder-browser__item-info {
  display: flex;
  flex-direction: column;
  gap: var(--usx-spacing-xs);
  min-width: 0;
  flex: 1;
}

.binder-browser__item-title {
  font-size: var(--usx-font-size-sm);
  font-weight: var(--usx-font-weight-medium);
  color: var(--usx-color-on-surface);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.binder-browser__item-meta {
  display: flex;
  align-items: center;
  gap: var(--usx-spacing-xs);
  font-size: var(--usx-font-size-xs);
}

.binder-status-badge {
  display: inline-flex;
  align-items: center;
  padding: var(--usx-spacing-xs) var(--usx-spacing-sm);
  border-radius: var(--usx-radius-full);
  font-size: var(--usx-font-size-xs);
  font-weight: var(--usx-font-weight-medium);
  text-transform: capitalize;
}

.binder-status-badge--draft_brief { background: var(--usx-color-surface-variant); color: var(--usx-color-on-surface-muted); }
.binder-status-badge--planned { background: var(--usx-color-info); color: var(--usx-color-on-info); }
.binder-status-badge--authorised { background: var(--usx-color-warning); color: var(--usx-color-on-warning); }
.binder-status-badge--running { background: var(--usx-color-primary); color: var(--usx-color-on-primary); }
.binder-status-badge--blocked { background: var(--usx-color-danger); color: var(--usx-color-on-danger); }
.binder-status-badge--completed { background: var(--usx-color-success); color: var(--usx-color-on-success); }
.binder-status-badge--accepted { background: var(--usx-color-success); color: var(--usx-color-on-success); }

.binder-browser__task-count {
  color: var(--usx-color-on-surface-muted);
}

.binder-browser__item-actions {
  display: flex;
  align-items: center;
  gap: var(--usx-spacing-xs);
  padding: var(--usx-spacing-xs) var(--usx-spacing-md) var(--usx-spacing-md);
  border-top: 0;
  background: transparent;
}

.binder-browser__action-btn {
  min-height: var(--usx-control-size-md);
  min-width: var(--usx-control-size-md);
  padding: 0;
  border-radius: var(--usx-radius-md);
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.binder-browser__action-btn :deep(.u-icon) {
  font-size: var(--usx-font-size-lg);
}

.binder-browser__missions,
.binder-browser__tasks {
  display: flex;
  flex-direction: column;
  gap: var(--usx-spacing-xs);
  padding: var(--usx-spacing-sm) var(--usx-spacing-md) var(--usx-spacing-md);
  border-top: 1px solid var(--usx-color-border);
  background: var(--usx-color-background);
}

.binder-browser__empty-nested {
  margin: 0;
  padding: var(--usx-spacing-sm);
  font-size: var(--usx-font-size-xs);
  color: var(--usx-color-on-surface-muted);
  font-style: italic;
}

.binder-browser__mission,
.binder-browser__task {
  display: flex;
  align-items: center;
  gap: var(--usx-spacing-xs);
  padding: var(--usx-spacing-xs) var(--usx-spacing-sm);
  justify-content: space-between;
  text-align: left;
  background: transparent;
  border: 0;
  border-radius: var(--usx-radius-sm);
  color: var(--usx-color-on-surface);
  font-size: var(--usx-font-size-sm);
  min-height: var(--usx-control-size-md);
}

.binder-browser__mission:hover,
.binder-browser__task:hover {
  background: var(--usx-color-surface-hover);
}

.binder-browser__mission[aria-current="page"],
.binder-browser__task[aria-current="page"] {
  background: var(--usx-color-surface-hover);
  color: var(--usx-color-primary);
}

.binder-browser__mission-icon,
.binder-browser__task-icon {
  font-size: var(--usx-font-size-lg);
  flex-shrink: 0;
}

.binder-browser__mission-title,
.binder-browser__task-title {
  flex: 1;
  min-width: 0;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.binder-browser__mission-status,
.binder-browser__task-status {
  font-size: var(--usx-font-size-xs);
  color: var(--usx-color-on-surface-muted);
  flex-shrink: 0;
}

.binder-browser__mission-chevron {
  font-size: var(--usx-font-size-base);
  color: var(--usx-color-on-surface-muted);
}

.binder-browser__task--new {
  margin-top: var(--usx-spacing-xs);
  padding: var(--usx-spacing-xs) var(--usx-spacing-sm);
  font-size: var(--usx-font-size-xs);
  color: var(--usx-color-primary);
  border: 1px dashed var(--usx-color-primary);
  background: transparent;
}

.binder-browser__task--new:hover {
  background: color-mix(in srgb, var(--usx-color-primary) 10%, transparent);
}
@container (max-width: 16rem) {
  .binder-browser__item-tile, .binder-status-badge, .binder-browser__new span:not(.u-icon),
  .binder-browser__mission-status, .binder-browser__task-status, .binder-browser__mission-chevron { display: none; }
  .binder-browser__header { flex-wrap: wrap; gap: var(--usx-spacing-xs); }
  .binder-browser .binder-browser__item-main { padding: var(--usx-spacing-sm); }
  .binder-browser__item-title, .binder-browser__mission-title, .binder-browser__task-title {
    white-space: normal;
    overflow-wrap: anywhere;
  }
  .binder-browser__item-actions {
    justify-content: space-evenly;
    flex-wrap: wrap;
    padding: 0;
  }
  .binder-browser__item-actions .usx-btn { margin: 0; }
  .binder-browser__missions, .binder-browser__tasks { padding: var(--usx-spacing-xs); }
  .binder-browser__missions .usx-btn, .binder-browser__tasks .usx-btn {
    height: auto;
    white-space: normal;
    overflow-wrap: anywhere;
    margin: 0;
  }
}
</style>
