<template>
  <section class="setup-steps" aria-labelledby="setup-steps-heading">
    <div class="setup-steps__heading">
      <div>
        <h2 id="setup-steps-heading" class="surface__panel-title">Setup Steps</h2>
        <p class="setup-steps__count" role="status">
          {{ store.totalSteps }} {{ store.totalSteps === 1 ? 'step' : 'steps' }} to complete
        </p>
      </div>
      <button type="button" class="usx-btn" :disabled="busy" @click="store.refresh()">
        <UIcon name="refresh" />Re-check
      </button>
    </div>

    <nav v-if="store.steps.length" class="setup-steps__categories" aria-label="Setup story categories">
      <button
        v-for="group in orderedGroups"
        :key="group.id"
        type="button"
        class="usx-btn setup-steps__category"
        :class="{ 'usx-btn--primary': selectedCategory === group.id }"
        :aria-pressed="selectedCategory === group.id"
        :disabled="!group.stepCount"
        @click="selectCategory(group.id)"
      >
        {{ group.label }}
        <span class="setup-steps__badge">{{ group.stepCount }}</span>
        <small v-if="group.id === 'system'">Developer-leaning</small>
      </button>
      <button
        type="button"
        class="usx-btn setup-steps__category"
        :class="{ 'usx-btn--primary': selectedCategory === 'all' }"
        :aria-pressed="selectedCategory === 'all'"
        @click="selectCategory('all')"
      >
        All <span class="setup-steps__badge">{{ store.totalSteps }}</span>
      </button>
    </nav>
    <section
      v-for="group in orderedGroups.filter(g => g.stepCount && (selectedCategory === 'all' || selectedCategory === g.id))"
      :key="`section-${group.id}`"
      class="setup-steps__group"
      :aria-label="`${group.label} setup stories`"
    >
      <h3>
        {{ group.label }}
        <span class="setup-steps__badge">{{ group.stepCount }}</span>
      </h3>
      <ul>
        <li v-for="story in group.stories" :key="story.id">
          {{ story.title }} — {{ story.missingSteps.length }}
          {{ story.missingSteps.length === 1 ? 'step' : 'steps' }}
        </li>
      </ul>
    </section>

    <StoryWizard
      v-if="visibleSteps.length"
      v-model="current"
      class="setup-steps__wizard"
      :steps="wizardSteps"
      :busy="busy"
      finish-label="Re-check"
      @finish="store.refresh()"
    >
      <template v-for="(step, index) in visibleSteps" :key="step.id" #[`step-${index}`]>
        <div class="setup-steps__step">
          <template v-if="step.kind === 'migrate-encryption-key'">
            <p>
              Copies the current CogSend encryption key into the Snackbar
              Secret Store on Dell-Mint, hash-verified, MacBook original
              kept until Dell verifies. Never rotated — rotating would
              mean reconnecting every social account. On Dell the button
              reports the exact MacBook Terminal command:
              <code>python3 ~/Code/Feedmachine/social/scripts/migrate_secrets_to_dell.py</code>
            </p>
            <button
              type="button"
              class="usx-btn usx-btn--primary"
              :disabled="busy"
              @click="migrate(step)"
            >
              <UIcon name="key" />{{ busy ? 'Migrating…' : 'Migrate to Snackbar' }}
            </button>
          </template>

          <template v-else-if="step.kind === 'cogsend-api-key'">
            <p>
              In CogSend ({{ step.workspace }} workspace) open
              <strong>Settings → API &amp; MCP</strong> and generate a
              <strong>Read + write</strong> personal key. Paste the key
              shown once, starting <code>cog_</code>, here — it goes
              straight to the Snackbar Secret Store.
            </p>
            <a
              class="usx-btn"
              :href="`https://usocial.${step.workspace}.workers.dev/`"
              target="_blank"
              rel="noopener noreferrer"
            >
              <UIcon name="open_in_new" />Open CogSend Settings → API &amp; MCP
            </a>
            <label class="setup-steps__field">
              <span>CogSend API key</span>
              <input
                v-model="apiKey"
                type="password"
                autocomplete="off"
                placeholder="cog_…"
                @keydown.enter.prevent="saveApiKey(step)"
              />
            </label>
            <button
              type="button"
              class="usx-btn usx-btn--primary"
              :disabled="busy || !apiKey.trim()"
              @click="saveApiKey(step)"
            >
              <UIcon name="save" />{{ busy ? 'Saving…' : 'Save to Snackbar' }}
            </button>
          </template>

          <template v-else-if="step.kind.startsWith('collections-')">
            <p v-if="step.kind === 'collections-reminders'">
              In <strong>Reminders</strong>, create a list named exactly
              <code>FST</code>, then add a reminder titled
              <code>K04 pilot test — delete me</code> to it. Disposable
              pilot only — nothing else syncs.
            </p>
            <p v-else-if="step.kind === 'collections-contacts'">
              In <strong>Contacts</strong>, create a group named exactly
              <code>FST</code>, then add one known contact to it. The
              contact itself is not changed.
            </p>
            <p v-else-if="step.kind === 'collections-notes'">
              In <strong>Notes</strong>, create a folder named exactly
              <code>FST</code>, then add a note titled
              <code>K04 pilot test — delete me</code> to it.
            </p>
            <p v-else>
              Picker: <code>fst</code> — Reminders list <code>FST</code>,
              Contacts group <code>FST</code>, Notes folder
              <code>FST</code>. Enabling verifies all three Apple
              containers live first, then writes Snackbar
              <code>collections.toml</code>. Baby Shark and Barrel Well
              stay off.
            </p>
            <div class="setup-steps__actions">
              <button
                v-if="step.kind !== 'collections-enable'"
                type="button"
                class="usx-btn"
                :disabled="busy"
                @click="openCollectionsApp(step.kind)"
              >
                <UIcon name="open_in_new" />Open {{ collectionsApp(step.kind) }}
              </button>
              <button
                v-if="step.kind !== 'collections-enable'"
                type="button"
                class="usx-btn usx-btn--primary"
                :disabled="busy"
                @click="verifyCollections(step.kind)"
              >
                <UIcon name="check_circle" />{{ busy ? 'Verifying…' : 'Verify' }}
              </button>
              <button
                v-else
                type="button"
                class="usx-btn usx-btn--primary"
                :disabled="busy"
                @click="enableCollections"
              >
                <UIcon name="check_circle" />{{ busy ? 'Verifying…' : 'Verify all and enable FST' }}
              </button>
            </div>
            <p v-if="verified[step.kind]" class="setup-steps__status" role="status">
              Verified: {{ verified[step.kind] }}
            </p>
          </template>

          <template v-else>
            <p v-if="step.detail">{{ step.detail }}</p>
            <p v-else>Enter this value here; it goes straight to the Snackbar Secret Store.</p>
            <a
              v-if="step.link"
              class="usx-btn"
              :href="step.link"
              target="_blank"
              rel="noopener noreferrer"
            >
              <UIcon name="open_in_new" />{{ step.linkLabel || 'Open provider settings' }}
            </a>
            <label class="setup-steps__field">
              <span>{{ step.label }}</span>
              <input
                v-model="secretValue"
                type="password"
                autocomplete="off"
                @keydown.enter.prevent="saveSecret(step)"
              />
            </label>
            <button
              type="button"
              class="usx-btn usx-btn--primary"
              :disabled="busy || !secretValue.trim()"
              @click="saveSecret(step)"
            >
              <UIcon name="save" />{{ busy ? 'Saving…' : 'Save to Snackbar' }}
            </button>
          </template>

          <p v-if="status" class="setup-steps__status" role="status">{{ status }}</p>
          <p v-if="error" class="setup-steps__error" role="alert">{{ error }}</p>
        </div>
      </template>
      <template #footer-center>
        <span>Step {{ current + 1 }} of {{ visibleSteps.length }} to complete</span>
      </template>
    </StoryWizard>
    <p v-else-if="store.loaded" role="status">All setup steps complete.</p>
    <p v-else role="status">Checking setup steps…</p>
  </section>
</template>

<script setup lang="ts">
/**
 * @component SetupStoriesPanel
 * @description Settings > Setup tab, content titled Setup Steps with
 * the total to complete. USX story-form template (StoryWizard): one
 * step per viewport, completed natively in this page — Feedmachine /
 * CogSend migration and API-key entry included, secrets straight to
 * the Snackbar Secret Store, no terminal, no new page.
 * @category surfaces/system
 */
import { computed, onMounted, ref, watch } from 'vue'
import UIcon from '../../skills/atoms/UIcon.vue'
import StoryWizard from '../../skills/organisms/StoryWizard.vue'
import { useSetupStoriesStore, type SetupCategory, type SetupStep } from '../../stores/setupStories'
import { useSettingsStore } from '../../stores/settings'
import { UCORE_BASE } from '../../api/base'

const store = useSetupStoriesStore()
const settings = useSettingsStore()
// Developer Mode leads with System; user mode leads with the
// Maintenance/User/Vault work. Every category stays visible and
// the heading/cog totals count all categories either way.
const selectedCategory = ref<SetupCategory | 'all'>('all')
const orderedGroups = computed(() => {
  const order: SetupCategory[] = settings.advancedView
    ? ['system', 'vault', 'maintenance', 'user']
    : ['maintenance', 'user', 'vault', 'system']
  return [...store.groups].sort(
    (a, b) => order.indexOf(a.id) - order.indexOf(b.id))
})
const visibleSteps = computed(() => selectedCategory.value === 'all'
  ? store.steps
  : store.steps.filter(step => step.category === selectedCategory.value))
function selectCategory(category: SetupCategory | 'all') {
  selectedCategory.value = category
  current.value = 0
}
const current = ref(0)
const busy = ref(false)
const status = ref('')
const error = ref('')
const apiKey = ref('')
const secretValue = ref('')
const verified = ref<Record<string, string>>({})
const wizardSteps = computed(() =>
  visibleSteps.value.map(step => ({
    title: step.label,
    subtitle: `${step.storyTitle} · ${step.category}`,
  })),
)
// When the outstanding list changes (a step completed, steps
// renumber), land on the first remaining step instead of staying
// stuck on whatever index was showing before.
watch(
  () => store.steps.map(step => step.id).join('|'),
  () => { current.value = 0 },
)

async function post(path: string, body: Record<string, unknown> = {}) {
  const res = await fetch(`${UCORE_BASE}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok || data.ok === false) {
    throw new Error(data.error || `Setup step failed (HTTP ${res.status})`)
  }
  return data
}

async function run(action: () => Promise<unknown>, done: string) {
  if (busy.value) return
  busy.value = true
  error.value = ''
  status.value = ''
  try {
    await action()
    status.value = done
    await store.refresh()
    current.value = 0
  } catch (exc) {
    error.value = exc instanceof Error ? exc.message : 'Setup step failed'
  } finally {
    busy.value = false
  }
}

function migrate(step: SetupStep) {
  return run(
    () => post(`/api/setup-stories/${encodeURIComponent(step.storyId)}/migrate-encryption-key`),
    'Encryption key migrated to Snackbar and verified.',
  )
}

function saveApiKey(step: SetupStep) {
  const value = apiKey.value
  return run(async () => {
    await post(`/api/setup-stories/${encodeURIComponent(step.storyId)}/cogsend-api-key`, { value })
    apiKey.value = ''
  }, 'CogSend API key saved to Snackbar.')
}

function saveSecret(step: SetupStep) {
  const value = secretValue.value
  return run(async () => {
    await post(`/api/setup-stories/${encodeURIComponent(step.storyId)}/secret`, {
      namespace: step.namespace,
      value,
    })
    secretValue.value = ''
  }, 'Saved to Snackbar.')
}

function collectionsApp(kind: string) {
  return {
    'collections-reminders': 'Reminders',
    'collections-contacts': 'Contacts',
    'collections-notes': 'Notes',
  }[kind] ?? ''
}

async function openCollectionsApp(kind: string) {
  error.value = ''
  try {
    await post('/api/setup-stories/collections-fst/open-app', { kind })
    status.value = `${collectionsApp(kind)} opened. Create the FST container, then Verify here.`
  } catch (exc) {
    error.value = exc instanceof Error ? exc.message : 'Could not open the app'
  }
}

async function verifyCollections(kind: string) {
  if (busy.value) return
  busy.value = true
  error.value = ''
  status.value = ''
  try {
    const data = await post('/api/setup-stories/collections-fst/verify', { kind })
    if (data.verified) {
      verified.value = { ...verified.value, [kind]: data.detail || 'found' }
      status.value = `Verified: ${data.detail}`
      if (current.value < visibleSteps.value.length - 1) current.value += 1
    } else {
      error.value = `${data.detail || 'Not found yet'} — create it in ${collectionsApp(kind)}, then Verify again.`
    }
  } catch (exc) {
    error.value = exc instanceof Error ? exc.message : 'Verify failed'
  } finally {
    busy.value = false
  }
}

function enableCollections() {
  return run(
    () => post('/api/setup-stories/collections-fst/enable'),
    'FST collection enabled and verified. Baby Shark and Barrel Well stay off.',
  )
}

onMounted(() => store.refresh())
</script>

<style scoped>
.setup-steps {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
  box-sizing: border-box;
  /* One column: heading, wizard chrome and step share the prose
     measure and the same outer padding token, instead of the
     heading spanning the surface while the step centres narrower.
     Padding 0 overrides the global section padding that stacked
     with surface-content and step padding (64px inset at 360). */
  width: 100%;
  max-width: var(--usx-prose-width);
  margin-inline: auto;
  margin-bottom: 0;
  padding: 0;
  gap: var(--usx-spacing-md);
}
.setup-steps__heading {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--usx-spacing-md);
  flex-shrink: 0;
  padding-inline: var(--usx-spacing-lg);
}
.setup-steps__categories {
  display: flex;
  flex-wrap: wrap;
  gap: var(--usx-spacing-sm);
  padding-inline: var(--usx-spacing-lg);
}
.setup-steps__category {
  min-height: var(--usx-touch-min);
  padding: var(--usx-spacing-sm) var(--usx-spacing-md);
}
.setup-steps__badge {
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  padding-inline: var(--usx-spacing-sm);
  font-size: var(--usx-font-size-sm);
}
.setup-steps__group {
  padding-inline: var(--usx-spacing-lg);
}
.setup-steps__group h3 {
  margin: 0;
  font-size: var(--usx-font-size-md);
}
.setup-steps__group ul {
  margin: var(--usx-spacing-xs) 0 0;
  padding-inline-start: var(--usx-spacing-lg);
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
}
.setup-steps__count {
  margin: 0;
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
}
.setup-steps__wizard {
  flex: 1;
  min-height: 0;
}
.setup-steps :deep(.story-wizard__stage) {
  min-height: 0;
}
.setup-steps :deep(.story-wizard__slide) {
  height: 100%;
  box-sizing: border-box;
  overflow-y: auto;
  padding: 0;
}
/* Wizard chrome shares the column outer padding token. */
.setup-steps :deep(.story-wizard__header),
.setup-steps :deep(.story-wizard__dots),
.setup-steps :deep(.story-wizard__nav) {
  padding-inline: var(--usx-spacing-lg);
}
.setup-steps__step {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--usx-spacing-md);
  min-height: 100%;
  padding: var(--usx-spacing-lg);
  box-sizing: border-box;
}
.setup-steps__step p {
  margin: 0;
}
/* Field and button must never shrink into each other on short
   viewports; the slide scrolls instead. */
.setup-steps__step > * {
  flex-shrink: 0;
}
.setup-steps__field {
  display: flex;
  flex-direction: column;
  gap: var(--usx-spacing-xs);
  width: 100%;
  font-size: var(--usx-font-size-sm);
  font-weight: var(--usx-font-weight-semibold);
}
.setup-steps__field input {
  min-height: var(--usx-touch-min);
  padding: var(--usx-spacing-sm) var(--usx-spacing-md);
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  background: var(--usx-color-surface);
  color: var(--usx-color-on-surface);
  font: inherit;
  box-sizing: border-box;
  /* Global form styles add margins that push the input out of its
     label and onto the button below. */
  margin: 0;
  width: 100%;
}
/* One highlight line on entry: border colour only, no outline or
   shadow ring doubling it. */
.setup-steps__field input:focus {
  outline: none;
  box-shadow: none;
  border-color: var(--usx-color-primary);
}
.setup-steps__actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--usx-spacing-sm);
}
.setup-steps__step code {
  font-family: var(--usx-font-family-mono);
  overflow-wrap: anywhere;
}
/* Pico-style hierarchy: primary action larger with generous
   padding, secondary at the shared touch height. */
.setup-steps__step .usx-btn {
  min-height: var(--usx-touch-min);
  padding: var(--usx-spacing-sm) var(--usx-spacing-lg);
}
.setup-steps__step .usx-btn--primary {
  min-height: calc(var(--usx-touch-min) + var(--usx-spacing-sm));
  padding: var(--usx-spacing-md) var(--usx-spacing-xl);
  font-size: var(--usx-font-size-lg);
}
.setup-steps__heading .usx-btn {
  min-height: var(--usx-touch-min-sm);
  padding: var(--usx-spacing-sm) var(--usx-spacing-md);
}
.setup-steps :deep(.story-wizard__nav-center) {
  font-size: var(--usx-font-size-sm);
  text-align: center;
}
@media (max-width: 30rem) {
  .setup-steps :deep(.story-wizard__nav) { gap: var(--usx-spacing-sm); }
  .setup-steps :deep(.story-wizard__nav-btn.usx-btn) {
    padding-inline: var(--usx-spacing-md);
  }
}
.setup-steps__status {
  color: var(--usx-color-success);
}
.setup-steps__error {
  color: var(--usx-color-danger);
}
</style>
