<template>
  <section class="supervisor" :class="{ 'supervisor--compact': compact }" aria-label="Cronova supervisor">
    <header>
      <div class="supervisor__heading">
        <span class="supervisor__icon" aria-hidden="true"><UIcon name="schedule" /></span>
        <div class="supervisor__titles">
          <h3>Cronova</h3>
          <p class="supervisor__subtitle"><span v-if="configured" class="supervisor__version">{{ supervisor.pin_ok ? `pinned ${supervisor.version || 'unknown'}` : `${supervisor.version || 'version unknown'} vs expected ${supervisor.expected_version || 'unknown'}` }} · </span>Scheduled sync supervisor</p>
        </div>
      </div>
      <UBadge v-if="badgeLabel" pill size="sm" :type="badgeType">{{ badgeLabel }}</UBadge>
    </header>
    <p v-if="statusText && !compact" :class="statusClass">{{ statusText }}</p>

    <p v-if="error" role="alert">{{ error }}</p>
    <p v-else-if="!loaded" role="status">Reading supervisor…</p>

    <template v-else-if="configured">
      <ul class="facts">
        <li><small>Next wakeup</small><strong>{{ nextWakeup }}</strong></li>
        <li><small>Last run</small><strong>{{ lastRun }}</strong></li>
        <li><small>Dags</small><strong>{{ dags }} · {{ activity }} recent</strong></li>
      </ul>

      <p v-if="!compact && reasons.length" class="reasons">
        <small>{{ reasons.join(' · ') }}</small>
      </p>

      <ul v-if="!compact && failures.length" class="failures">
        <li v-for="failure in failures" :key="failure.run_id">
          <strong>{{ failure.dag_id || 'Cronova' }}</strong>
          <small>{{ failure.run_id }}</small>
          <small v-if="failure.finished">Finished {{ failure.finished }}</small>
          <template v-if="attempt.run_id === failure.run_id && attempt.tail">
            <p class="tail-label">
              Attempt {{ attempt.try_number }} of {{ (attempt.max_retries ?? 0) + 1 }} · {{ attempt.task_id }}
            </p>
            <pre>{{ attempt.tail }}</pre>
          </template>
        </li>
      </ul>

      <p v-if="!compact && notes.length" class="notes">
        <small v-for="note in notes" :key="note">{{ note }}</small>
      </p>
    </template>
  </section>
</template>


<script setup lang="ts">
/**
 * @component CronovaSupervisor
 * @description Read-only view of the Cronova supervisor from `/api/system/ops`.
 *
 * Two render modes. `compact` is the one dashboard line; the full block lives in
 * the Routines tab and adds failing runs with their attempt tail.
 *
 * There is deliberately no control here — no button, no link, no POST. The
 * permitted actions for this surface are "look" and "reload the page"; a
 * trigger path would have to be added to the markup before it could be wired
 * up, and milestone 4 owns drain, cancel and rollback.
 */
import { computed, onMounted, ref } from 'vue'
import { UCORE_BASE } from '../../../api/base'
import UIcon from '../../../skills/atoms/UIcon.vue'
import UBadge from '../../../skills/atoms/UBadge.vue'

const props = withDefaults(defineProps<{ compact?: boolean }>(), { compact: false })

interface Failure {
  dag_id: string
  run_id: string
  finished: string
}

interface Attempt {
  task_id?: string
  run_id?: string
  try_number?: number
  max_retries?: number
  state?: string
  tail?: string
}

interface Supervisor {
  status: string
  version?: string
  expected_version?: string
  pin_ok?: boolean
  next_wakeup?: string
  last_state?: string
  last_run?: string
  dags?: number
  activity?: number
  failing?: number
  reasons?: string[]
  notes?: string[]
  failures?: Failure[]
  attempt?: Attempt
}

const supervisor = ref<Supervisor>({ status: 'not-configured' })
const loaded = ref(false)
const error = ref('')

const configured = computed(() => supervisor.value.status !== 'not-configured')
const dags = computed(() => supervisor.value.dags ?? 0)
const activity = computed(() => supervisor.value.activity ?? 0)
const failures = computed(() => supervisor.value.failures ?? [])
const reasons = computed(() => supervisor.value.reasons ?? [])
const notes = computed(() => supervisor.value.notes ?? [])
const attempt = computed<Attempt>(() => supervisor.value.attempt ?? {})

const nextWakeup = computed(() => supervisor.value.next_wakeup || 'not reported')
const lastRun = computed(() => supervisor.value.last_state || 'not reported')

const statusClass = computed(() => `status status--${supervisor.value.status || 'down'}`)

// Pill carries the word, not just colour (USX: status meaningful without colour).
const badgeType = computed<'success' | 'warning' | 'error' | 'neutral'>(() => {
  switch (supervisor.value.status) {
    case 'up': return 'success'
    case 'degraded': return 'warning'
    case 'down': return 'error'
    default: return 'neutral'
  }
})
const badgeLabel = computed(() => {
  if (error.value || !loaded.value) return ''
  const status = supervisor.value.status
  if (status === 'not-configured') return 'Not configured'
  if (status === 'up') return 'Up'
  if (status === 'degraded') return supervisor.value.failing ? `Degraded · ${supervisor.value.failing} failing` : 'Degraded'
  return status ? status[0].toUpperCase() + status.slice(1) : 'Unknown'
})

const statusText = computed(() => {
  if (error.value || !loaded.value) return ''
  if (!configured.value) return 'Cronova not configured'
  const version = supervisor.value.version || 'version unknown'
  if (props.compact) {
    const parts = [`Cronova ${supervisor.value.status}`]
    parts.push(supervisor.value.pin_ok ? `pinned ${version}` : `${version} unpinned`)
    if (supervisor.value.next_wakeup) parts.push(`next wakeup ${supervisor.value.next_wakeup}`)
    if (supervisor.value.last_state) parts.push(`last run ${supervisor.value.last_state}`)
    if (supervisor.value.failing) parts.push(`${supervisor.value.failing} failing`)
    return parts.join(' · ')
  }
  const parts = [supervisor.value.status]
  parts.push(supervisor.value.pin_ok
    ? `pinned ${version}`
    : `${version} vs expected ${supervisor.value.expected_version || 'unknown'}`)
  return parts.join(' · ')
})

async function load() {
  try {
    const response = await fetch(`${UCORE_BASE}/api/system/ops`, {
      cache: 'no-store',
      signal: AbortSignal.timeout(8000),
    })
    if (!response.ok) throw new Error('Supervisor status unavailable.')
    const data = await response.json()
    const payload = data?.supervisor
    if (!payload || typeof payload.status !== 'string') {
      throw new Error('The supervisor status was not reported.')
    }
    supervisor.value = payload
  } catch {
    error.value = 'Could not reach uCore to read the Cronova supervisor.'
  } finally {
    loaded.value = true
  }
}

onMounted(() => {
  void load()
})
</script>

<style scoped>
.supervisor { display: grid; gap: var(--usx-spacing-sm); min-width: 0; align-content: start; }
.supervisor--compact { gap: var(--usx-spacing-xs); }
.supervisor--compact .supervisor__icon { width: 2rem; height: 2rem; }
.supervisor__version { color: var(--usx-color-on-surface-muted); }
.supervisor header { display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: var(--usx-spacing-sm); }
.supervisor__heading { display: flex; align-items: center; gap: var(--usx-spacing-sm); min-width: 0; }
.supervisor__icon {
  flex: 0 0 auto; width: 2.5rem; height: 2.5rem; border-radius: var(--usx-radius-md);
  display: flex; align-items: center; justify-content: center;
  background: var(--usx-color-surface-variant); color: var(--usx-color-primary);
  border: var(--usx-border-width) solid var(--usx-color-border);
}
.supervisor__titles { display: grid; gap: 2px; min-width: 0; }
.supervisor h3 { margin: 0; font-size: var(--usx-font-size-base); font-weight: var(--usx-font-weight-semibold); }
.supervisor__subtitle { color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-xs); margin: 0; }
.supervisor p { margin: 0; }
.status { font-size: var(--usx-font-size-sm); }
.status--up { color: var(--usx-color-success); }
.status--degraded { color: var(--usx-color-warning); }
.status--down { color: var(--usx-color-danger); }
.status--not-configured { color: var(--usx-color-on-surface-muted); }
.facts { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: var(--usx-spacing-md); list-style: none; margin: 0; padding: var(--usx-spacing-sm) 0 0; border-top: var(--usx-border-width) solid var(--usx-color-border); }
.facts li { display: grid; gap: 2px; min-width: 0; }
.facts small, .reasons small, .notes small { color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-xs); }
.facts span, .facts strong { font-size: var(--usx-font-size-sm); font-weight: var(--usx-font-weight-semibold); overflow-wrap: anywhere; }
.supervisor--compact .facts { grid-template-columns: repeat(3, minmax(0, 1fr)); border-top: 0; padding-top: 0; }
@media (max-width: 30rem) {
  .facts, .supervisor--compact .facts { grid-template-columns: minmax(0, 1fr); }
}
.failures { display: grid; gap: var(--usx-spacing-sm); list-style: none; margin: 0; padding: 0; }
.failures li { display: grid; gap: 2px; padding: var(--usx-spacing-sm) 0; border-bottom: 1px solid var(--usx-color-border); min-width: 0; }
.failures strong { color: var(--usx-color-danger); font-size: var(--usx-font-size-sm); overflow-wrap: anywhere; }
.failures small, .tail-label { color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-xs); }
.failures pre { margin: 0; padding: var(--usx-spacing-sm); max-height: 12rem; overflow: auto; white-space: pre-wrap; overflow-wrap: anywhere; font-family: var(--usx-font-family-mono, monospace); font-size: var(--usx-font-size-xs); background: var(--usx-color-surface-variant); border-radius: var(--usx-radius-sm); }
.notes { display: grid; gap: 2px; }
</style>

