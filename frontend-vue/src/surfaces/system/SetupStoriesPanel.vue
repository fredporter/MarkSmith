<template>
  <section class="setup-steps" aria-labelledby="setup-steps-heading">
    <div v-if="!visibleSteps.length" class="setup-steps__heading">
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

    <div v-if="visibleSteps.length" class="setup-steps__jump">
      <label class="setup-steps__jump-label" for="setup-steps-jump">
        {{ store.totalSteps }} to do<span v-if="store.device"> · {{ store.device }}</span>
      </label>
      <select
        id="setup-steps-jump"
        class="setup-steps__jump-select"
        :value="current"
        :disabled="busy"
        @change="jumpTo"
      >
        <optgroup
          v-for="group in jumpGroups"
          :key="group.storyId"
          :label="group.storyTitle"
        >
          <option v-for="item in group.items" :key="item.index" :value="item.index">
            {{ item.label }}
          </option>
        </optgroup>
      </select>
      <button type="button" class="usx-btn setup-steps__exit" @click="exitStoryMode">
        <UIcon name="close" />Exit
      </button>
    </div>
    <p v-if="peerLine" class="setup-steps__parked-line" role="status">{{ peerLine }}</p>
    <p v-if="store.parked.length" class="setup-steps__parked-line" role="status">
      Parked, not counted:
      {{ store.parked.map(item => `${item.title} (${item.stepCount}) until ${item.parkedUntil}`).join('; ') }}
    </p>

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
          <p class="setup-steps__mode">{{ modeLabel(step) }}</p>
          <template v-if="step.kind === 'migrate-encryption-key'">
            <p>{{ step.detail || 'One click copies the existing key into SnackMachine on everland, checked by hash. Nothing is rotated.' }}</p>
            <button
              type="button"
              class="usx-btn usx-btn--primary"
              :disabled="busy"
              @click="migrate(step)"
            >
              <UIcon name="key" />{{ busy ? 'Moving…' : 'Move key to SnackMachine' }}
            </button>
          </template>

          <template v-else-if="step.kind === 'cogsend-api-key'">
            <p>{{ step.detail || 'In CogSend, Settings, API & MCP: make a Read + write key, then paste it here.' }}</p>
            <a
              class="usx-btn"
              :href="`https://usocial.${step.workspace}.workers.dev/`"
              target="_blank"
              rel="noopener noreferrer"
            >
              <UIcon name="open_in_new" />Open CogSend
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
              <UIcon name="save" />{{ busy ? 'Saving…' : 'Save to SnackMachine' }}
            </button>
          </template>

          <template v-else-if="step.kind.startsWith('collections-')">
            <p v-if="step.kind === 'collections-reminders'">
              In <strong>Reminders</strong>, make a list named <code>FST</code>
              and add <code>K04 pilot test — delete me</code> to it.
            </p>
            <p v-else-if="step.kind === 'collections-contacts'">
              In <strong>Contacts</strong>, make a group named <code>FST</code>
              and add one contact to it.
            </p>
            <p v-else-if="step.kind === 'collections-notes'">
              In <strong>Notes</strong>, make a folder named <code>FST</code>
              and add a note titled <code>K04 pilot test — delete me</code>.
            </p>
            <p v-else>
              One click checks all three <code>FST</code> containers, then
              turns the collection on. Baby Shark and Barrel Well stay off.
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
                <UIcon name="check_circle" />{{ busy ? 'Checking…' : 'Check all and turn on' }}
              </button>
            </div>
            <p v-if="verified[step.kind]" class="setup-steps__status" role="status">
              Verified: {{ verified[step.kind] }}
            </p>
          </template>

          <template v-else>
            <p v-if="step.parkedNote" class="setup-steps__parked" role="status">
              {{ step.parkedNote }}
            </p>
            <p v-if="step.detail">{{ step.detail }}</p>
            <p v-else>Paste the value here. It goes straight to SnackMachine.</p>
            <a
              v-if="step.link"
              class="usx-btn"
              :href="step.link"
              target="_blank"
              rel="noopener noreferrer"
            >
              <UIcon name="open_in_new" />{{ step.linkLabel || 'Open provider settings' }}
            </a>
            <div v-if="step.copyText" class="setup-steps__copy">
              <code>{{ step.copyText }}</code>
              <button
                type="button"
                class="usx-btn setup-steps__copy-btn"
                :aria-label="`${copyKind(step.copyText) === 'public-key' ? 'Copy public key' : 'Copy command'}: ${step.copyText}`"
                :title="copyKind(step.copyText) === 'public-key' ? 'Copy public key' : 'Copy command'"
                @click="copyText(step.copyText)"
              >
                <UIcon name="content_copy" />
              </button>
            </div>
            <p v-if="step.copyText && copyKind(step.copyText) === 'public-key'" class="setup-steps__hint">
              Public key — paste it only where a settings page asks for it, not in Terminal.
            </p>
            <p v-else-if="step.copyText" class="setup-steps__hint">
              Copy this into Terminal on {{ step.device || store.device || 'this device' }}.
            </p>
            <div v-if="step.choices?.length" class="setup-steps__actions">
              <button
                v-for="choice in step.choices"
                :key="choice.value"
                type="button"
                class="usx-btn usx-btn--primary"
                :disabled="busy"
                @click="saveChoice(step, choice.value)"
              >
                <UIcon name="check_circle" />{{ busy ? 'Saving…' : choice.label }}
              </button>
            </div>
            <button
              v-if="step.action"
              type="button"
              class="usx-btn usx-btn--primary"
              :disabled="busy"
              @click="runAction(step)"
            >
              <UIcon name="check_circle" />{{ busy ? 'Working…' : (step.actionLabel || 'Run check') }}
            </button>
            <button
              v-else-if="step.doneOnly"
              type="button"
              class="usx-btn usx-btn--primary"
              :disabled="busy"
              @click="markDone(step)"
            >
              <UIcon name="check_circle" />{{ busy ? 'Saving…' : (step.actionLabel || 'Mark done') }}
            </button>
            <template v-if="!step.choices?.length && (!step.action || step.secretFallback) && !step.doneOnly">
              <label class="setup-steps__field">
                <span>{{ step.label }}</span>
                <input
                  v-model="secretValue"
                  type="password"
                  autocomplete="off"
                  @keydown.enter.prevent="saveSecret(step)"
                />
              </label>
              <p class="setup-steps__hint">Straight to SnackMachine, never shown back. Safe to redo.</p>
              <button
                type="button"
                class="usx-btn usx-btn--primary"
                :disabled="busy || !secretValue.trim()"
                @click="saveSecret(step)"
              >
                <UIcon name="save" />{{ busy ? 'Saving…' : 'Save to SnackMachine' }}
              </button>
            </template>
          </template>


          <p v-if="status" class="setup-steps__status" role="status">{{ status }}</p>
          <p v-if="error" class="setup-steps__error" role="alert">{{ error }}</p>
        </div>
      </template>
      <template #footer-center>
        <span>Step {{ current + 1 }} of {{ visibleSteps.length }}</span>
      </template>
    </StoryWizard>
    <p v-else-if="store.loaded" class="setup-steps__empty" role="status">All setup steps complete.</p>
    <p v-else class="setup-steps__empty" role="status">Checking setup steps…</p>
  </section>
</template>

<script setup lang="ts">
/**
 * @component SetupStoriesPanel
 * @description Settings > Setup tab, content titled Setup Steps with
 * the total to complete. USX story-form template (StoryWizard): one
 * step per viewport, completed natively in this page. Each step is
 * one click, paste a value, or manual with a copyable Terminal
 * command — never two ways at once. A jump menu lists every step
 * by story; parked stories are named but not counted.
 * @category surfaces/system
 */
import { computed, onMounted, ref, watch } from 'vue'
import UIcon from '../../skills/atoms/UIcon.vue'
import StoryWizard from '../../skills/organisms/StoryWizard.vue'
import { categoryLabel, useSetupStoriesStore, type SetupStep } from '../../stores/setupStories'
import { useRouter } from 'vue-router'
import { UCORE_BASE } from '../../api/base'

const store = useSetupStoriesStore()
const router = useRouter()
const visibleSteps = computed(() => store.steps)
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
    subtitle: `${step.storyTitle} · ${categoryLabel(step.category)}${step.device ? ` · On ${step.device}` : ''}`,
  })),
)
const jumpGroups = computed(() => {
  const groups: Array<{ storyId: string; storyTitle: string; items: Array<{ index: number; label: string }> }> = []
  visibleSteps.value.forEach((step, index) => {
    let group = groups.find(g => g.storyId === step.storyId)
    if (!group) {
      group = { storyId: step.storyId, storyTitle: step.storyTitle, items: [] }
      groups.push(group)
    }
    group.items.push({ index, label: step.label })
  })
  return groups
})
const peerLine = computed(() => {
  if (!store.peers.length) return ''
  const parts = store.peers.map(peer => {
    if (!peer.known) return `${peer.device}: not synced yet`
    const left = peer.steps === 0 ? 'done' : `${peer.steps} left`
    return peer.aligned ? `${peer.device}: ${left}` : `${peer.device}: ${left} · older setup list`
  })
  return `Other devices — ${parts.join(' · ')}`
})
function jumpTo(event: Event) {
  current.value = Number((event.target as HTMLSelectElement).value)
}
function modeLabel(step: SetupStep): string {
  if (step.mode === 'manual') return 'Manual — do it, then mark done'
  if (step.mode === 'paste') return 'Paste a value'
  return 'One click — done here'
}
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
    const result = await action() as { detail?: string } | undefined
    status.value = result?.detail || done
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
    'Encryption key migrated to SnackMachine and verified.',
  )
}

function saveApiKey(step: SetupStep) {
  const value = apiKey.value
  return run(async () => {
    await post(`/api/setup-stories/${encodeURIComponent(step.storyId)}/cogsend-api-key`, { value })
    apiKey.value = ''
  }, 'CogSend API key saved to SnackMachine.')
}

function saveSecret(step: SetupStep) {
  const value = secretValue.value
  return run(async () => {
    await post(`/api/setup-stories/${encodeURIComponent(step.storyId)}/secret`, {
      namespace: step.namespace,
      value,
    })
    secretValue.value = ''
  }, 'Saved to SnackMachine.')
}

function saveChoice(step: SetupStep, value: string) {
  return run(
    () => post(`/api/setup-stories/${encodeURIComponent(step.storyId)}/secret`, {
      namespace: step.namespace,
      value,
    }),
    'Decision recorded.',
  )
}

function runAction(step: SetupStep) {
  return run(
    () => post(`/api/setup-stories/${encodeURIComponent(step.storyId)}/action`, {
      action: step.action,
      namespace: step.namespace,
    }),
    'Done and verified.',
  )
}

function markDone(step: SetupStep) {
  return run(
    () => post(`/api/setup-stories/${encodeURIComponent(step.storyId)}/secret`, {
      namespace: step.namespace,
      value: 'DONE',
    }),
    'Marked done.',
  )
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

function copyKind(text: string): 'public-key' | 'command' {
  return /^(ssh-(?:ed25519|rsa)|ecdsa-sha2-nistp256) /.test(text.trim())
    ? 'public-key'
    : 'command'
}

async function copyText(text: string) {
  error.value = ''
  try {
    await navigator.clipboard.writeText(text)
    status.value = copyKind(text) === 'public-key'
      ? 'Public key copied — paste it only where a settings page asks for it, not in Terminal.'
      : 'Command copied — paste it in Terminal on this device.'
  } catch {
    error.value = copyKind(text) === 'public-key'
      ? 'Copy failed — select the public key text and copy it manually.'
      : 'Copy failed — select the command text and copy it manually.'
  }
}

function exitStoryMode() {
  router.push('/system?tab=preferences')
}

onMounted(() => store.refresh())
</script>

<style scoped>
/* Story Mode (Fred, 25 Dec): top navigations disappear, each story
   step is one panel. The way out lives in the panel footer. */
:global(.surface:has(> .surface__content .setup-steps) > .surface-tab-nav) {
  display: none;
}
.setup-steps {
  /* One slide panel: heading, categories, wizard and every output
     live inside it; the slide scrolls internally when content
     exceeds the viewport height, nothing stacks above the panel. */
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
  overflow: hidden;
  box-sizing: border-box;
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  background: var(--usx-color-surface);
  /* One column: heading, wizard chrome and step share the prose
     measure and the same outer padding token, instead of the
     heading spanning the surface while the step centres narrower.
     Padding 0 overrides the global section padding that stacked
     with surface-content and step padding (64px inset at 360). */
  width: 100%;
  max-width: var(--usx-prose-width);
  margin-inline: auto;
  margin-bottom: 0;
  padding: var(--usx-spacing-md) 0 0;
  gap: var(--usx-spacing-sm);
}
.setup-steps__heading {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--usx-spacing-md);
  flex-shrink: 0;
  padding-inline: var(--usx-spacing-lg);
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
.setup-steps__jump {
  display: flex;
  align-items: center;
  gap: var(--usx-spacing-sm);
  flex-shrink: 0;
  padding-inline: var(--usx-spacing-lg);
}
.setup-steps__jump-label {
  flex-shrink: 0;
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
  font-weight: var(--usx-font-weight-semibold);
}
.setup-steps__jump-select {
  flex: 1;
  min-width: 0;
  min-height: var(--usx-touch-min-sm);
  padding: var(--usx-spacing-xs) var(--usx-spacing-sm);
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  background: var(--usx-color-surface);
  color: var(--usx-color-on-surface);
  font: inherit;
  font-size: var(--usx-font-size-sm);
}
.setup-steps__parked-line {
  flex-shrink: 0;
  margin: 0;
  padding-inline: var(--usx-spacing-lg);
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
}
.setup-steps__mode {
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
  font-weight: var(--usx-font-weight-semibold);
  text-transform: uppercase;
}
.setup-steps :deep(.story-wizard__stage) {
  min-height: 0;
}
.setup-steps :deep(.story-wizard__slide) {
  height: 100%;
  box-sizing: border-box;
  overflow-y: auto;
  overscroll-behavior: contain;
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
  .setup-steps__jump { flex-wrap: wrap; }
  .setup-steps__jump-select { order: 3; flex-basis: 100%; }
  .setup-steps__exit { margin-inline-start: auto; }
  .setup-steps :deep(.story-wizard__nav) { gap: var(--usx-spacing-sm); }
  .setup-steps :deep(.story-wizard__nav-btn.usx-btn) {
    padding-inline: var(--usx-spacing-md);
  }
}
.setup-steps__parked {
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  padding: var(--usx-spacing-sm) var(--usx-spacing-md);
  color: var(--usx-color-on-surface-muted);
}
.setup-steps__hint {
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
}
.setup-steps__copy {
  display: flex;
  align-items: center;
  gap: var(--usx-spacing-sm);
  width: 100%;
  box-sizing: border-box;
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  padding: var(--usx-spacing-sm) var(--usx-spacing-md);
}
.setup-steps__copy code {
  flex: 1;
  min-width: 0;
}
.setup-steps__copy-btn {
  flex-shrink: 0;
  min-height: var(--usx-touch-min-sm);
  padding: var(--usx-spacing-xs) var(--usx-spacing-sm);
}
.setup-steps__exit {
  min-height: var(--usx-touch-min-sm);
  padding: var(--usx-spacing-xs) var(--usx-spacing-md);
  margin-inline-start: var(--usx-spacing-sm);
}
.setup-steps__empty {
  padding: var(--usx-spacing-lg);
  margin: 0;
}
.setup-steps__status {
  color: var(--usx-color-success);
}
.setup-steps__error {
  color: var(--usx-color-danger);
}
</style>
