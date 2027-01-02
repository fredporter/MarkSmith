<template>
  <div class="wf-panel wf-zen-surface">
    <UsxTopRow title="Code Block Builder"
      v-model:view="viewMode" view-label="Code Block Builder list or card view">
      <template #actions>
        <button class="usx-btn" type="button" @click="refresh"><UIcon name="refresh" /> Refresh</button>
      </template>
    </UsxTopRow>

    <ChipScheduler :files="inboxItems" :busy="wf.recipeBusy" @load="loadChip" />
    <section class="wf-section" aria-label="uCode Block">
      <header class="wf-section-intro">
        <h4 class="wf-section-title">uCode Block</h4>
        <p class="wf-muted">Set the title in the RECIPE line. Validate and save to add a chip to the sequence.</p>
      </header>
      <CodeEditorCore v-model="draft" filename="chip.ucode" language="ucode" :read-only="wf.recipeBusy || plan.running" />
      <p v-if="wf.recipeError" role="alert">{{ wf.recipeError }}</p>
      <ul v-if="wf.recipeDiagnostics.length" class="recipe-diagnostics" aria-label="Recipe diagnostics">
        <li v-for="(diag, index) in wf.recipeDiagnostics" :key="index">Line {{ diag.line }}: {{ diag.message }}</li>
      </ul>
      <div class="recipe-actions">
        <UButton variant="secondary" :disabled="wf.recipeBusy || plan.running" @click="validate">Validate</UButton>
        <UButton v-if="review" variant="primary" :disabled="wf.recipeBusy || plan.running" @click="saveChip">Save chip</UButton>
        <UButton variant="secondary" :disabled="wf.recipeBusy || plan.running" @click="newChip">New chip</UButton>
      </div>
      <template v-if="review">
        <section class="recipe-review" aria-label="Recipe review">
          <h5>Review — {{ review.name }} v{{ review.version }}</h5>
          <p class="wf-muted">Version hash {{ review.version_hash.slice(0, 12) }}…</p>
          <p><strong>Inputs:</strong> {{ Object.entries(review.inputs).map(([k, v]) => `$${k} (${v})`).join(", ") || "none" }}</p>
          <p><strong>Outputs:</strong> {{ Object.entries(review.outputs).map(([k, v]) => `$${k} (${v})`).join(", ") || "none" }}</p>
          <ol>
            <li v-for="(step, index) in review.steps" :key="index" class="routine-chip"><span class="chip-number">{{ index + 1 }}</span> {{ step.skill_id }} <span v-if="step.into">→ ${{ step.into }}</span></li>
          </ol>
          <p class="wf-muted">Effects: {{ effects }}</p>
        </section>
        <p v-if="saved" role="status">{{ saved }}</p>
      </template>
    </section>

    <div v-if="wf.loading" class="wf-state">Loading Code Block Builder…</div>
    <div v-else-if="wf.error && !definitions.length" class="wf-state wf-state--error">{{ wf.error }}</div>
    <section v-if="selectedDefinition" class="wf-section" role="region" aria-label="Routine details">
      <h3>{{ selectedDefinition.name }}</h3>
      <p>{{ selectedDefinition.description }}</p>
      <pre>{{ JSON.stringify(selectedDefinition.steps, null, 2) }}</pre>
      <UButton variant="secondary" @click="selectedDefinition = null">Close</UButton>
    </section>
    <template v-else>
      <section class="wf-section">
        <header class="wf-section-intro">
          <h4 class="wf-section-title">Definitions</h4>
          <p class="wf-muted">Available routines.</p>
        </header>
        <p v-if="!definitions.length" class="wf-state">No routines configured.</p>
        <div class="wf-list" :class="`wf-list--${viewMode}`">
          <article
            v-for="definition in definitions"
            :key="definition.id"
            class="wf-card"
          >
            <div class="wf-card__body">
              <strong>{{ definition.name }}</strong>
              <p class="wf-card__detail">{{ definition.description || "No description" }} · {{ definition.steps.length }} {{ definition.steps.length === 1 ? 'step' : 'steps' }} · {{ definition.schedule || "manual" }}</p>
            </div>
            <button class="usx-btn usx-btn--ghost wf-canonical-action" type="button" :title="`Open ${definition.name}`" @click="selectedDefinition = definition"><UIcon name="view_sidebar" /></button>
          </article>
        </div>
      </section>

      <section class="wf-section">
        <header class="wf-section-intro">
          <h4 class="wf-section-title">Recent Runs</h4>
          <p class="wf-muted">Latest runs and outcomes.</p>
        </header>
        <div v-if="wf.visibleWorkflowRuns.length" class="wf-list" :class="`wf-list--${viewMode}`">
          <article v-for="run in wf.visibleWorkflowRuns" :key="run.run_id" class="wf-card">
            <div class="wf-card__body">
              <strong>{{ run.workflow_name }}</strong>
              <p class="wf-card__detail">{{ run.started_at }}</p>
            </div>
            <UBadge :type="run.status === 'completed' ? 'success' : run.status === 'failed' ? 'error' : 'warning'" size="sm">
              {{ run.status }}
            </UBadge>
          </article>
        </div>
        <div v-else class="wf-state">No workflow runs recorded.</div>
      </section>
    </template>
  </div>
</template>

<script setup lang="ts">
import { usePanelView } from "../../../composables/usePanelView";
import { computed, onMounted, ref, watch } from "vue";
import ChipScheduler from "./ChipScheduler.vue";
import { useChipScheduler } from "../../../stores/chipScheduler";
import UBadge from "../../../skills/atoms/UBadge.vue";
import UButton from "../../../skills/atoms/UButton.vue";
import UIcon from "../../../skills/atoms/UIcon.vue";
import UsxTopRow from "../../../skills/molecules/UsxTopRow.vue";
import CodeEditorCore from "../../../skills/molecules/editor/CodeEditorCore.vue";
import { SNACKBAR_BASE } from "../../../api/base";
import { useWorkflowStore } from "../../../stores/workflow";

const viewMode = usePanelView("builder", "list");
const STARTER_RECIPE = `RECIPE "Preview incoming document"
VERSION 1
INPUT $FILE AS inbox.item
OUTPUT $PREVIEW AS inbox.preview

STEP "Validate the original"
  USE inbox_validate
  WITH item = $FILE
  INTO $VALIDATED

STEP "Generate a local preview"
  USE inbox_preview
  WITH item = $VALIDATED
  INTO $PREVIEW
`;

const wf = useWorkflowStore();
const draft = ref(wf.recipeText || STARTER_RECIPE);
const plan = useChipScheduler();
const saved = ref("");
const inboxItems = ref<Array<{ item_id: string; file_name: string; status: string }>>([]);
const definitions = computed(() => wf.visibleWorkflowDefinitions.filter(d => !d.recipe_text));
const selectedDefinition = ref<(typeof wf.workflowDefinitions)[number] | null>(null);
const review = computed(() => wf.recipeReview);
const effects = computed(() => review.value ? review.value.steps.map(s => s.skill_id).join(", ") : "");
watch(draft, value => {
  wf.recipeText = value;
  wf.recipeReview = null;
  wf.recipeDiagnostics = [];
  wf.recipeError = null;
  saved.value = "";
}, { flush: "sync" });

function loadChip(id: string) {
  const chip = plan.find(id);
  if (chip) draft.value = chip.source;
}

function newChip() {
  draft.value = STARTER_RECIPE.replace("Preview incoming document", "Untitled chip");
}

async function refresh() {
  await Promise.all([wf.fetchWorkflowDefinitions(), wf.fetchWorkflowRuns()]);
  try {
    const res = await fetch(`${SNACKBAR_BASE}/api/inbox/items`, { signal: AbortSignal.timeout(8000) });
    if (res.ok) {
      const data = await res.json();
      inboxItems.value = Array.isArray(data.items) ? data.items : [];
    }
  } catch { /* inbox picker is optional context */ }
}

async function validate() {
  saved.value = "";
  await wf.compileRecipe(draft.value);
}

async function saveChip() {
  if (!review.value || plan.running || wf.recipeBusy) return;
  const existing = plan.library.find(chip => chip.hash === review.value?.version_hash);
  const id = existing?.id || await wf.saveRecipeWorkflow(draft.value);
  if (!id) return;
  const chip = plan.find(id);
  if (!chip) {
    wf.recipeError = "Saved, but the chip library could not reload. Refresh before continuing.";
    return;
  }
  plan.add(id);
  saved.value = `#${chip.number} · ${chip.title} is in the sequence.`;
}

onMounted(refresh);
</script>

<style scoped>
.wf-panel { display: grid; grid-template-columns: minmax(0, 1fr); gap: var(--usx-spacing-xl); overflow: auto; width: min(100%, 60rem); margin: 0 auto; padding: clamp(var(--usx-spacing-md), 4vw, var(--usx-spacing-2xl)); align-content: start; }
.wf-section-title { margin: 0; }
.wf-section-intro { padding: var(--usx-spacing-sm) var(--usx-spacing-xs); }
.wf-section-intro .wf-muted { margin-top: 2px; }
.wf-muted, .wf-card p, .wf-card__meta { margin: 0; color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-sm); }
.wf-list { display: grid; gap: var(--usx-spacing-sm); }
.wf-list--cards { grid-template-columns: repeat(auto-fit, minmax(min(100%, 16rem), 1fr)); }
.wf-card__meta { display: flex; align-items: center; gap: var(--usx-spacing-sm); }
.wf-starter { color: var(--usx-color-primary); }
.recipe-diagnostics { color: var(--usx-color-warning); }
.recipe-actions { display: flex; flex-wrap: wrap; gap: var(--usx-spacing-sm); }
.recipe-review { display: grid; gap: var(--usx-spacing-xs); padding: var(--usx-spacing-sm); border: 1px solid var(--usx-color-border); border-radius: var(--usx-radius-md); }

</style>

<style scoped>.routine-chip{display:inline-flex;gap:.5rem;align-items:center;border:1px solid var(--usx-color-border);border-radius: var(--usx-radius-lg);padding:.25rem .75rem;margin:.25rem}.chip-number{font-weight:700}</style>
