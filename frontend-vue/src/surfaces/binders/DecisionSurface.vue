<template>
  <div class="binder-surface">
    <header class="binder-head">
      <h1>Decisions</h1>
      <span class="binder-sub">Structured calls as markdown binder files — weighted-sum, TOPSIS, sensitivity. User Workflow only.</span>
    </header>
    <p v-if="settings.advancedView" class="binder-note">Developer Mode is on — Decisions is a User Workflow surface and stays hidden here. Turn Developer Mode off to use it.</p>
    <template v-else>
      <p v-if="error" class="binder-error" role="alert">{{ error }}</p>
      <div class="binder-row">
        <label class="binder-field">Decision
          <select v-model="selectedSlug" @change="loadSelected">
            <option v-for="d in decisions" :key="d.slug" :value="d.slug">{{ d.title }} ({{ d.status }})</option>
          </select>
        </label>
        <label class="binder-field">New decision title
          <input v-model="newTitle" type="text" placeholder="e.g. Venue for next season" />
        </label>
        <button class="usx-btn usx-btn--secondary" :disabled="!newTitle.trim()" @click="createDecision">Create from template</button>
      </div>

      <section v-if="current" class="usx-card binder-card">
        <h2>{{ current.title }}</h2>
        <p class="binder-muted">Status {{ current.status }}<span v-if="current.outcome"> · outcome: {{ current.outcome }} ({{ current.decided_on }})</span><span v-if="current.deadline"> · deadline {{ current.deadline }}</span></p>
        <p v-if="current.frame" class="binder-note">{{ current.frame }}</p>
        <table class="binder-table">
          <thead>
            <tr><th>Alternative</th>
              <th v-for="c in current.criteria" :key="c.name">
                {{ c.name }} ({{ c.direction }} better)<br />
                <label>weight <input v-model.number="c.weight" type="number" step="0.05" min="0" max="1" /></label>
              </th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="a in current.alternatives" :key="a.name">
              <td>{{ a.name }}</td>
              <td v-for="c in current.criteria" :key="c.name">
                <input v-model.number="a.scores[c.name]" type="number" min="0" max="10" step="0.5" :aria-label="`${a.name} ${c.name} score`" />
              </td>
            </tr>
          </tbody>
        </table>
        <div class="binder-row">
          <button class="usx-btn usx-btn--primary" @click="rescore">Recalculate</button>
          <span class="binder-muted">Weights must sum to 1; scores 0–10. Recalculate is a what-if — the file changes only when you record an outcome or create a decision.</span>
        </div>
      </section>

      <div v-if="scores" class="binder-grid">
        <section class="usx-card binder-card">
          <h3>Weighted sum</h3>
          <ol class="binder-list"><li v-for="r in scores.weighted_sum" :key="r.name">{{ r.name }} — {{ r.score }}</li></ol>
        </section>
        <section class="usx-card binder-card">
          <h3>TOPSIS</h3>
          <ol class="binder-list"><li v-for="r in scores.topsis" :key="r.name">{{ r.name }} — {{ r.score }}</li></ol>
        </section>
        <section class="usx-card binder-card">
          <h3>Recommendation</h3>
          <p><strong>{{ scores.winner }}</strong><span v-if="scores.runner_up">, runner-up {{ scores.runner_up }}</span></p>
          <p class="binder-note">{{ scores.sensitivity.note }}</p>
        </section>
      </div>

      <section v-if="current && current.status !== 'decided'" class="usx-card binder-card">
        <h3>Record outcome</h3>
        <div class="binder-row">
          <label class="binder-field">Outcome
            <select v-model="outcome"><option v-for="a in current.alternatives" :key="a.name" :value="a.name">{{ a.name }}</option></select>
          </label>
          <label class="binder-field">Rationale <input v-model="rationale" type="text" placeholder="why this one" /></label>
          <label class="binder-field">Review trigger <input v-model="reviewTrigger" type="text" placeholder="date or event" /></label>
          <button class="usx-btn usx-btn--primary" :disabled="!outcome" @click="recordOutcome">Record in binder</button>
        </div>
      </section>
      <p v-if="notice" class="binder-note" role="status">{{ notice }}</p>
    </template>
  </div>
</template>

<script setup lang="ts">
/** Decision binder surface (plought-decision skill). User-mode only. */
import { onMounted, ref } from "vue";
import { UCORE_BASE } from "../../api/base";
import { useSettingsStore } from "../../stores/settings";

interface Criterion { name: string; weight: number; direction: string }
interface Alternative { name: string; scores: Record<string, number> }
interface Decision { slug: string; title: string; status: string; outcome?: string; decided_on?: string; deadline?: string; frame?: string; criteria: Criterion[]; alternatives: Alternative[]; scores?: Scores }
interface Scores { winner: string; runner_up?: string; weighted_sum: { name: string; score: number }[]; topsis: { name: string; score: number }[]; sensitivity: { note: string; flips: boolean } }

const settings = useSettingsStore();
const decisions = ref<Decision[]>([]);
const current = ref<Decision | null>(null);
const scores = ref<Scores | null>(null);
const selectedSlug = ref("");
const newTitle = ref(""); const outcome = ref(""); const rationale = ref(""); const reviewTrigger = ref("");
const error = ref(""); const notice = ref("");

async function api(path: string, init?: RequestInit) {
  const res = await fetch(`${UCORE_BASE}${path}`, { headers: { "Content-Type": "application/json" }, ...init });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `${path} failed (${res.status})`);
  return data;
}
async function load() {
  try {
    const data = await api("/api/decisions");
    decisions.value = data.decisions;
    if (decisions.value.length) { selectedSlug.value = decisions.value[0].slug; await loadSelected(); }
  } catch (e) { error.value = e instanceof Error ? e.message : String(e); }
}
async function loadSelected() {
  error.value = "";
  try {
    const data = await api(`/api/decisions/${selectedSlug.value}`);
    current.value = data.decision; scores.value = data.decision.scores;
    outcome.value = scores.value?.winner || "";
  } catch (e) { error.value = e instanceof Error ? e.message : String(e); }
}
async function rescore() {
  if (!current.value) return;
  error.value = "";
  try {
    const data = await api(`/api/decisions/${current.value.slug}/score`, {
      method: "POST", body: JSON.stringify({ criteria: current.value.criteria, alternatives: current.value.alternatives }) });
    scores.value = data.scores; outcome.value = data.scores.winner;
  } catch (e) { error.value = e instanceof Error ? e.message : String(e); }
}
async function createDecision() {
  error.value = "";
  try {
    const data = await api("/api/decisions", { method: "POST", body: JSON.stringify({
      title: newTitle.value.trim(),
      criteria: [{ name: "cost", weight: 0.4, direction: "lower" }, { name: "quality", weight: 0.4, direction: "higher" }, { name: "effort", weight: 0.2, direction: "lower" }],
      alternatives: [{ name: "Option A", scores: { cost: 5, quality: 5, effort: 5 } }, { name: "Option B", scores: { cost: 5, quality: 5, effort: 5 } }, { name: "Do nothing", scores: { cost: 10, quality: 3, effort: 10 } }],
    }) });
    newTitle.value = ""; notice.value = `Created ${data.decision.slug}.md in the decisions binder — edit scores and recalculate.`;
    await load(); selectedSlug.value = data.decision.slug; await loadSelected();
  } catch (e) { error.value = e instanceof Error ? e.message : String(e); }
}
async function recordOutcome() {
  if (!current.value) return;
  error.value = "";
  try {
    await api(`/api/decisions/${current.value.slug}/outcome`, { method: "POST",
      body: JSON.stringify({ outcome: outcome.value, rationale: rationale.value, review_trigger: reviewTrigger.value || null }) });
    notice.value = `Outcome recorded in ${current.value.slug}.md.`;
    await load();
  } catch (e) { error.value = e instanceof Error ? e.message : String(e); }
}
onMounted(load);
</script>

<style scoped src="./binders.css"></style>
