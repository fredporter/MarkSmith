<template>
  <section class="wf-section scheduler" aria-label="Chip Scheduler">
    <header class="wf-section-intro">
      <h4 class="wf-section-title">Chip Scheduler</h4>
      <p class="wf-muted">Arrange chips from left to right. Build checks the sequence. Run starts it once.</p>
    </header>
    <div class="controls">
      <select v-model="choice" class="usx-input" aria-label="Saved chips" :disabled="plan.running">
        <option value="">Choose a saved chip</option>
        <option v-for="chip in plan.library" :key="chip.id" :value="chip.id">{{ chip.number }} · {{ chip.title }}</option>
      </select>
      <button class="usx-btn" :disabled="!choice || plan.running || plan.sequence.some(s => s.id === choice)" @click="plan.add(choice)">Add</button>
      <button class="usx-btn" :disabled="!choice || plan.running || busy" @click="$emit('load', choice)">Open</button>
    </div>
    <ol v-if="plan.sequence.length" class="sequence" aria-label="Run order">
      <li v-for="(slot, index) in plan.sequence" :key="slot.id" class="chip">
        <small>{{ index + 1 }} · #{{ plan.find(slot.id)?.number }}</small>
        <strong>{{ plan.find(slot.id)?.title || 'Unavailable chip' }}</strong>
        <div class="controls">
          <button v-for="action in actions" :key="action.label" class="usx-btn" :title="action.label"
            :aria-label="action.label" :disabled="plan.running || (action.delta !== 0 && !plan.sequence[index + action.delta])"
            @click="action.delta ? plan.move(index, action.delta) : plan.remove(slot.id)">
            <UIcon :name="action.icon" aria-hidden="true" />
          </button>
        </div>
        <label v-for="field in plan.find(slot.id)?.inputs" :key="field.name">
          {{ field.type === 'inbox.item' ? 'Inbox item' : '$' + field.name }}
          <select v-if="field.type === 'inbox.item'" v-model="slot.input[field.name]" class="usx-input" :disabled="plan.running">
            <option :value="undefined" disabled>Choose a file</option>
            <option v-for="file in files" :key="file.item_id" :value="file.item_id">{{ file.file_name }}</option>
          </select>
          <input v-else v-model="slot.input[field.name]" class="usx-input" :disabled="plan.running" />
        </label>
        <details v-if="plan.sequence.length > 1">
          <summary>Depends on ({{ slot.dependencies.length }})</summary>
          <label v-for="other in plan.sequence.filter(s => s.id !== slot.id)" :key="other.id">
            <input v-model="slot.dependencies" type="checkbox" :value="other.id" :disabled="plan.running" />
            {{ plan.find(other.id)?.number }} · {{ plan.find(other.id)?.title }}
          </label>
        </details>
        <span v-if="plan.states[slot.id]">{{ plan.states[slot.id] }}</span>
      </li>
    </ol>
    <div class="controls">
      <button class="usx-btn" :disabled="!plan.sequence.length || plan.running" @click="plan.build">Build</button>
      <button v-if="plan.running" class="usx-btn" :disabled="plan.stopping" @click="plan.stop">Stop</button>
      <button v-else class="usx-btn usx-btn--primary" :disabled="!plan.built || busy" @click="plan.run"><UIcon name="play_arrow" aria-hidden="true" /> Run</button>
      <RouterLink class="usx-btn" to="/workflow?tab=queue">Workflow Queue</RouterLink>
    </div>
    <p v-if="plan.problem" role="alert">{{ plan.problem }}</p>
    <p v-if="plan.message" role="status">{{ plan.message }}</p>
  </section>
</template>

<script setup lang="ts">
import { ref } from "vue";
import { RouterLink } from "vue-router";
import UIcon from "../../../skills/atoms/UIcon.vue";
import { useChipScheduler } from "../../../stores/chipScheduler";
defineProps<{ files: { item_id: string; file_name: string }[]; busy: boolean }>();
defineEmits<{ load: [id: string] }>();
const plan = useChipScheduler();
const choice = ref("");
const actions = [
  { label: "Move left", icon: "arrow_back", delta: -1 },
  { label: "Move right", icon: "arrow_forward", delta: 1 },
  { label: "Remove chip", icon: "close", delta: 0 },
];
</script>

<style scoped>
.scheduler, .chip { min-width: 0; overflow-wrap: anywhere; }
.controls { display: flex; align-items: center; flex-wrap: wrap; gap: var(--usx-spacing-sm); }
.controls .usx-btn, .chip .usx-input { margin: 0; }
.controls select { flex: 1 1 var(--usx-grid-min-col-width); margin: 0; }
.scheduler .usx-input { min-width: 0; max-width: 100%; box-sizing: border-box; }
.sequence { display: flex; align-items: flex-start; overflow-x: auto; gap: var(--usx-spacing-sm); padding: var(--usx-spacing-xs); margin: 0; list-style: none; }
.chip { display: grid; grid-template-columns: minmax(0, 1fr); gap: var(--usx-spacing-sm); flex: 0 0 min(100%, var(--usx-grid-min-col-width)); box-sizing: border-box; padding: var(--usx-spacing-md); border: var(--usx-border-width) solid var(--usx-color-border); border-radius: var(--usx-radius-md); background: var(--usx-color-surface); }
.chip small { color: var(--usx-color-primary); font-variant-numeric: tabular-nums; }
.chip label { display: block; }
.chip summary { cursor: pointer; }
</style>
