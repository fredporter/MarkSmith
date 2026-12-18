<template>
  <section class="mission-dashboard" aria-label="Mission Control">
    <header class="mission-heading">
      <h2>Mission Control</h2>
      <label v-if="wf.missions.length">Mission
        <select :value="wf.activeMissionId" @change="wf.selectMission(($event.target as HTMLSelectElement).value)">
          <option value="">Choose a mission</option>
          <option v-for="mission in wf.missions" :key="mission.id" :value="mission.id">{{ mission.title }}</option>
        </select>
      </label>
    </header>
    <div v-if="wf.activeMissionId || wf.activeBinderId" class="mission-actions">
      <button v-if="wf.activeMissionId" class="usx-btn" @click="wf.showList('', wf.activeBinderId)"><UIcon name="list" /> Mission tasks</button>
      <button v-if="wf.activeBinderId && wf.binders.some(binder => binder.id === wf.activeBinderId)"
        class="usx-btn" @click="wf.showBinder(wf.activeBinderId)"><UIcon name="book" /> Open Binder</button>
    </div>

    <div class="mission-columns">
      <div class="mission-columns__left">
        <button type="button" class="usx-btn usx-btn--primary mission-story-start" @click="storyOpen = !storyOpen">
          <UIcon name="flag" aria-hidden="true" />{{ storyOpen ? 'Hide Mission Story' : 'Start Mission Story' }}
        </button>
        <section v-if="storyOpen" class="mission-widget" aria-label="Mission Story">
          <p v-if="created" role="status">Mission and Binder created.</p>
          <button v-if="created" class="usx-btn" @click="created = ''"><UIcon name="add" /> Start another mission</button>
          <MissionIntake v-else :quick="quick" :initial-question="initialQuestion" @continue="quickComplete = true" @created="created = $event" />
        </section>

        <section class="mission-widget" aria-labelledby="mission-inbox-heading">
          <h3 id="mission-inbox-heading">Inbox</h3>
          <SnackbarInboxPanel />
        </section>

        <section class="mission-widget" aria-labelledby="mission-research-heading">
          <div class="mission-widget__header">
            <h3 id="mission-research-heading">Research</h3>
            <button type="button" class="usx-btn" aria-label="Start research" title="Start research" @click="storyOpen = true">
              <UIcon name="search" aria-hidden="true" />
            </button>
          </div>
          <dl class="mission-stats">
            <div class="mission-stat"><dt>Research jobs</dt><dd>{{ researchJobCount ?? "—" }}</dd></div>
            <div class="mission-stat"><dt>Research gaps</dt><dd>{{ researchGapCount ?? "—" }}</dd></div>
          </dl>
        </section>
      </div>

      <div class="mission-columns__right">
        <section class="mission-widget mission-binders" aria-labelledby="mission-binders-heading">
          <div class="mission-widget__header"><h3 id="mission-binders-heading">Binders</h3>
            <ListCardToggle v-model="binderView" label="Binder list or card view" /></div>
          <p v-if="!wf.binders.length">No Binders yet. Start a Mission Story to create one.</p>
          <div class="mission-binder-items" :class="`mission-binder-items--${binderView}`"><article v-for="binder in wf.binders" :key="binder.id" class="mission-binder-card">
            <h4>Mission · {{ binder.title || binder.id }}</h4>
            <p>{{ binderTaskCount(binder.id) }} tasks</p>
            <div class="mission-actions">
              <button type="button" class="usx-btn" @click="wf.showList('', binder.id)"><UIcon name="checklist" aria-hidden="true" />Tasks</button>
              <button type="button" class="usx-btn" @click="wf.showBinder(binder.id)"><UIcon name="book" aria-hidden="true" />Binder</button>
            </div>
          </article></div>
        </section>
      </div>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { useWorkflowStore } from "../../../stores/workflow";
import UIcon from "../../../skills/atoms/UIcon.vue";
import ListCardToggle from "../../../skills/molecules/ListCardToggle.vue";
import MissionIntake from "./MissionIntake.vue";
import SnackbarInboxPanel from "../../snackbar/panels/SnackbarInboxPanel.vue";
import { listResearchGaps, listResearchJobs } from "../../browserui/ApiBridge";

const wf = useWorkflowStore();
const props = defineProps<{ quickIntake?: boolean; initialQuestion?: string }>();
const quickComplete = ref(false);
const quick = computed(() => props.quickIntake === true && !quickComplete.value);
const created = ref("");
const binderView = ref<"list" | "cards">("cards");
// Mission Story opens straight away for quick/research intake links,
// otherwise it starts from the button above Inbox.
const storyOpen = ref(Boolean(props.quickIntake || props.initialQuestion));
watch(() => props.quickIntake, (value) => { if (value) storyOpen.value = true; });

const binderTaskCount = (binderId: string) => wf.tasks.filter(t => t.binder === binderId).length;

const researchJobCount = ref<number | null>(null);
const researchGapCount = ref<number | null>(null);
watch(() => wf.activeBinderId, async (binderId, _previous, onCleanup) => {
  let current = true;
  onCleanup(() => { current = false; });
  researchJobCount.value = null;
  const jobs = await listResearchJobs(undefined, binderId || undefined).catch(() => null);
  if (current) researchJobCount.value = jobs?.length ?? null;
}, { immediate: true });
onMounted(() => {
  void listResearchGaps().then((gaps) => { researchGapCount.value = gaps.length; })
    .catch(() => { researchGapCount.value = null; });
});
</script>

<style scoped>
.mission-dashboard { display: grid; align-content: start; min-width: 0; gap: var(--usx-spacing-md); padding: 0; }
.mission-heading, .mission-actions { display: flex; align-items: center; flex-wrap: wrap; gap: var(--usx-spacing-sm); }
.mission-heading { justify-content: space-between; }
.mission-heading h2, .mission-actions .usx-btn { margin: 0; }

/* Two columns: Inbox + Research left, long Binders column right. */
.mission-columns {
  display: grid;
  grid-template-columns: minmax(0, 1.4fr) minmax(16rem, 1fr);
  gap: var(--usx-spacing-md);
  align-items: start;
}
.mission-columns__left, .mission-columns__right {
  display: grid;
  align-content: start;
  gap: var(--usx-spacing-md);
  min-width: 0;
}
.mission-story-start { justify-self: start; }

.mission-widget {
  display: grid;
  gap: var(--usx-spacing-sm);
  min-width: 0;
  padding: var(--usx-spacing-md);
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  background: var(--usx-color-surface);
}
.mission-widget h3 { margin: 0; font-size: var(--usx-font-size-lg); }
.mission-widget__header {
  display: flex; align-items: center; justify-content: space-between; gap: var(--usx-spacing-sm);
}

.mission-stats {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 8rem), 1fr));
  gap: var(--usx-spacing-sm);
  margin: 0;
}
.mission-stat {
  display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between;
  gap: var(--usx-spacing-xs);
  padding: var(--usx-spacing-sm) var(--usx-spacing-md);
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
}
.mission-stat dt { color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-sm); }
.mission-stat dd {
  margin: 0; font-size: var(--usx-font-size-xl);
  font-weight: var(--usx-font-weight-semibold); font-variant-numeric: tabular-nums;
}

.mission-binder-card {
  display: grid; gap: var(--usx-spacing-xs);
  padding: var(--usx-spacing-md);
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-lg);
  background: var(--usx-color-surface);
  box-shadow: var(--usx-shadow-sm);
}
.mission-binder-card h4, .mission-binder-card p { margin: 0; }

@container (max-width: 48rem) {
  .mission-columns { grid-template-columns: minmax(0, 1fr); }
}
@media (max-width: 48rem) {
  .mission-columns { grid-template-columns: minmax(0, 1fr); }
}
</style>

<style scoped>
.mission-binder-items{display:grid;gap:var(--usx-spacing-sm)}
.mission-binder-items--cards{grid-template-columns:repeat(auto-fit,minmax(min(100%,14rem),1fr))}
.mission-binder-items--list{grid-template-columns:minmax(0,1fr)}
.mission-binder-items--list .mission-binder-card{padding-block:var(--usx-spacing-sm)}
</style>
