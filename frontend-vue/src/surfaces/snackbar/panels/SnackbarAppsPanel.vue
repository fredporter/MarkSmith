<template>
  <section class="apps" aria-label="Applications">
    <header>
      <div>
        <h3><UIcon name="apps" aria-hidden="true" /> Applications</h3>
        <p v-if="loaded && apps.length" class="summary">{{ summary }}</p>
      </div>
      <div v-if="loaded && apps.length" class="matrix-views" role="group" aria-label="Catalogue view">
        <button type="button" class="usx-btn" :class="{ 'usx-btn--primary': view === 'cards' }"
          :aria-pressed="view === 'cards'" aria-label="Cards view" title="Cards view" @click="view = 'cards'">
          <UIcon name="grid_view" aria-hidden="true" /></button>
        <button type="button" class="usx-btn" :class="{ 'usx-btn--primary': view === 'list' }"
          :aria-pressed="view === 'list'" aria-label="List view" title="List view" @click="view = 'list'">
          <UIcon name="view_list" aria-hidden="true" /></button>
      </div>
    </header>

    <p v-if="error" role="alert">{{ error }}</p>
    <p v-else-if="!loaded" role="status">Reading the reviewed catalogue…</p>
    <p v-else-if="!apps.length" class="empty" role="status">No applications are catalogued.</p>

    <template v-else>
      <section v-if="ollamaRows.length" class="ollama-section" aria-labelledby="ollama-catalogue-heading">
        <h4 id="ollama-catalogue-heading"><UIcon name="smart_toy" aria-hidden="true" /> Ollama · local models</h4>
        <p class="summary">
          {{ ollamaSummary }} · packs are fetched into Depot, verified, then installed into Ollama from there.
        </p>
        <ul class="catalogue" :class="{ 'catalogue--list': view === 'list' }">
          <li v-for="row in ollamaRows" :key="row.id" class="app matrix-card" :class="`app--${row.state}`">
            <header class="app-head">
              <strong>{{ row.name }}</strong>
              <span class="state">{{ row.state }}</span>
            </header>
            <p class="meta">
              {{ row.owner }} · licence {{ row.licence }} · {{ formatBytes(row.requirements.disk_bytes) }}
            </p>
            <p class="meta">
              {{ row.type }} · {{ row.platform.os.join('/') }} {{ row.platform.cpu.join('/') }} ·
              review {{ row.review_status }} · source {{ row.release_source || 'ollama' }}
            </p>
            <p v-if="row.description" class="description">{{ row.description }}</p>
            <p class="meta" role="status">
              <UBadge pill size="sm" :type="row.state === 'ready' ? 'success' : row.state === 'available' ? 'info' : 'neutral'">
                {{ row.state === 'ready' ? 'Installed' : row.state === 'available' ? 'Available to download' : row.state }}
              </UBadge>
              <UBadge v-if="row.review_status === 'reviewed'" pill size="sm" type="success">Reviewed pack</UBadge>
              <UBadge v-else pill size="sm" type="warning">Unqualified</UBadge>
            </p>
            <ul v-if="row.blocking.length" class="blocking">
              <li v-for="reason in row.blocking" :key="`${row.id}-${reason.kind}`">
                <small>{{ reason.kind }}</small> {{ reason.detail }}
              </li>
            </ul>
            <div class="actions">
              <button
                v-if="row.state !== 'ready'"
                type="button"
                class="usx-btn"
                :disabled="busy === row.id"
                :aria-label="`Download ${row.name} via Depot`"
                @click="downloadModel(row)"
              >
                {{ busy === row.id ? 'Downloading…' : 'Download via Depot' }}
              </button>
              <RouterLink class="usx-btn" to="/snackbar?tab=assistant&amp;models=1">
                <UIcon name="smart_toy" aria-hidden="true" /> Model library
              </RouterLink>
              <small v-if="row.requirements.host_tools.length" class="hosts">
                needs {{ row.requirements.host_tools.join(', ') }}
              </small>
            </div>
            <p v-if="installError[row.id]" class="install-error" role="alert">
              {{ installError[row.id] }}
            </p>
            <ol v-if="receipts[row.id]" class="steps">
              <li v-for="step in receipts[row.id]" :key="`${row.id}-${step.step}`">
                <small>{{ step.step }}</small> {{ step.detail }}
              </li>
            </ol>
          </li>
        </ul>
      </section>

      <ul v-if="appRows.length" class="catalogue" :class="{ 'catalogue--list': view === 'list' }">
        <li v-for="row in appRows" :key="row.id" class="app matrix-card" :class="`app--${row.state}`">
          <header class="app-head">
            <strong>{{ row.name }}</strong>
            <span class="state">{{ row.state }}</span>
          </header>

          <p class="meta">
            {{ row.owner }} · licence {{ row.licence }} · {{ formatBytes(row.requirements.disk_bytes) }}
          </p>
          <p class="meta">
            {{ row.type }} · {{ row.platform.os.join('/') }} {{ row.platform.cpu.join('/') }} ·
            review {{ row.review_status }}
          </p>
          <p v-if="row.description" class="description">{{ row.description }}</p>

          <ul v-if="row.blocking.length" class="blocking">
            <li v-for="reason in row.blocking" :key="`${row.id}-${reason.kind}`">
              <small>{{ reason.kind }}</small> {{ reason.detail }}
            </li>
          </ul>

          <div class="actions">
            <button
              type="button"
              class="usx-btn"
              :disabled="row.installable !== true || busy === row.id"
              :aria-label="`Install ${row.name}`"
              @click="install(row.id)"
            >
              {{ busy === row.id ? 'Installing…' : 'Install' }}
            </button>
            <small v-if="row.requirements.host_tools.length" class="hosts">
              needs {{ row.requirements.host_tools.join(', ') }}
            </small>
          </div>

          <div v-if="row.execution" class="run-block">
            <p class="meta">
              runs in a container · {{ row.execution.network }} network ·
              {{ row.execution.mounts.length }} mount{{ row.execution.mounts.length === 1 ? '' : 's' }}
            </p>
            <label
              v-for="mount in row.execution.mounts.filter((m) => m.kind === 'input')"
              :key="`${row.id}-${mount.name}`"
              class="run-input"
            >
              <small>{{ mount.name }} input path</small>
              <input
                v-model="runInputs[row.id + ':' + mount.name]"
                type="text"
                :placeholder="mount.target"
                :aria-label="`${row.name} ${mount.name} input path`"
              />
            </label>
            <div class="actions">
              <button
                type="button"
                class="usx-btn"
                :disabled="!canRun(row)"
                :aria-label="`Run ${row.name}`"
                @click="startRun(row.id)"
              >
                {{ runBusy === row.id ? 'Starting…' : 'Run' }}
              </button>
              <button
                v-if="activeRun(row.id)"
                type="button"
                class="usx-btn"
                :aria-label="`Stop ${row.name} run`"
                @click="stopRun(row.id)"
              >
                Stop
              </button>
              <small v-if="row.state !== 'ready'" class="hosts">
                install and verify first
              </small>
            </div>
            <p v-if="runError[row.id]" class="install-error" role="alert">
              {{ runError[row.id] }}
            </p>
            <template v-if="runState[row.id]">
              <p class="meta">
                run {{ runState[row.id]?.state }}
                <template v-if="runState[row.id]?.error"> · {{ runState[row.id]?.error }}</template>
              </p>
              <ul v-if="runState[row.id]?.outputs?.length" class="steps">
                <li v-for="output in runState[row.id]?.outputs" :key="output.path">
                  <small>output</small> {{ output.path }} ({{ formatBytes(output.bytes) }})
                </li>
              </ul>
              <pre v-if="runLogs[row.id]?.length" class="run-logs">{{ runLogs[row.id].join('\n') }}</pre>
              <div v-if="runState[row.id]?.state === 'completed'" class="actions">
                <input
                  v-model="adoptBinder[row.id]"
                  type="text"
                  placeholder="Binder ID"
                  :aria-label="`Adopt ${row.name} run into Binder`"
                />
                <button
                  type="button"
                  class="usx-btn"
                  :disabled="!adoptBinder[row.id]?.trim() || adoptBusy === row.id"
                  :aria-label="`Adopt ${row.name} run output into Binder`"
                  @click="adoptRun(row.id)"
                >
                  {{ adoptBusy === row.id ? 'Adopting…' : 'Adopt into Binder' }}
                </button>
              </div>
              <p v-if="adoptError[row.id]" class="install-error" role="alert">{{ adoptError[row.id] }}</p>
              <p v-if="adoptReceipt[row.id]" class="meta" role="status">
                adopted {{ adoptReceipt[row.id]!.totals.files }} file(s) into
                {{ adoptReceipt[row.id]!.binder_id }} · {{ adoptReceipt[row.id]!.destination }}
              </p>
            </template>
            <div class="actions">
              <button
                type="button"
                class="usx-btn"
                :disabled="previewBusy === row.id"
                :aria-label="`Preview ${row.name}`"
                @click="previewApp(row.id)"
              >
                {{ previewBusy === row.id ? 'Reading preview…' : 'Preview' }}
              </button>
              <button
                v-if="row.state === 'ready' && row.release_source === 'depot'"
                type="button"
                class="usx-btn"
                :disabled="uninstallBusy === row.id"
                :aria-label="`Uninstall ${row.name}`"
                @click="uninstallApp(row.id)"
              >
                {{ uninstallBusy === row.id ? 'Uninstalling…' : 'Uninstall' }}
              </button>
            </div>
            <p v-if="previewError[row.id]" class="install-error" role="alert">{{ previewError[row.id] }}</p>
            <div v-if="previews[row.id]" class="preview-block" role="status">
              <p class="meta">
                preview · {{ previews[row.id]!.release_source }} ·
                {{ previews[row.id]!.artifactDetail }} ·
                image {{ previews[row.id]!.executionSummary }}
              </p>
              <ul class="steps">
                <li v-for="line in previews[row.id]!.writes" :key="line">
                  <small>writes</small> {{ line }}
                </li>
              </ul>
            </div>
            <p v-if="uninstallReceipt[row.id]" class="meta" role="status">
              uninstalled · install tree moved to {{ uninstallReceipt[row.id] }} · outputs preserved
            </p>
            <p v-if="uninstallError[row.id]" class="install-error" role="alert">{{ uninstallError[row.id] }}</p>
          </div>

          <ol v-if="receipts[row.id]" class="steps">
            <li v-for="step in receipts[row.id]" :key="`${row.id}-${step.step}`">
              <small>{{ step.step }}</small> {{ step.detail }}
            </li>
          </ol>
          <p v-if="installError[row.id]" class="install-error" role="alert">
            {{ installError[row.id] }}
          </p>
        </li>
      </ul>
    </template>
  </section>
</template>


<script setup lang="ts">
import { usePanelView } from "../../../composables/usePanelView";
/**
 * @component SnackbarAppsPanel
 * @description The reviewed application catalogue, from `/api/catalogue`.
 *
 * Every row shows what the host resolved: `provided-by-host` for a tool the operator
 * already owns (Ollama), `missing-runtime` when a required tool is absent,
 * `unavailable` when the platform or the disk says no, `ready` when the installed
 * bytes still verify. Install is enabled only for a row that reports
 * `installable === true`; the returned steps are shown, so an install is a receipt
 * rather than a spinner that disappears.
 *
 * `missionId` is an optional explicit prop (F10/A07): when a mounting surface
 * passes one, the install POST carries `{ mission_id }` so a failed attempt
 * is attributed in the unified Queue; otherwise the POST stays bodyless.
 * Successful installs remain app state, not Queue jobs.
 *
 * A02/C05 runs: a row that is `ready` and declares an `execution` block gets a
 * Run button. Entered input paths are sent verbatim; the server stages copies
 * under the run dir and refuses anything outside Vault/Shared/staging (409).
 * The panel polls the run, offers Stop while active, and shows the bounded
 * log tail plus the receipt's output list. The explicit `missionId` prop is
 * forwarded exactly like install — never guessed.
 */
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import { UCORE_BASE } from '../../../api/base'
import UBadge from '../../../skills/atoms/UBadge.vue'
import UIcon from '../../../skills/atoms/UIcon.vue'

interface BlockingReason {
  kind: string
  detail: string
}

interface ExecutionMount {
  name: string
  kind: string
  target: string
  access: string
}

interface ExecutionBlock {
  kind: string
  image: string
  network: string
  mounts: ExecutionMount[]
}

interface RunOutput {
  path: string
  bytes: number
}

interface RunState {
  id: string
  state: string
  error?: string | null
  outputs: RunOutput[]
}

interface AppRow {
  id: string
  name: string
  type: string
  owner: string
  licence: string
  description?: string
  review_status: string
  state: string
  installable: boolean
  blocking: BlockingReason[]
  platform: { os: string[]; cpu: string[] }
  requirements: { host_tools: string[]; runtime: string; disk_bytes: number; memory_bytes?: number }
  execution?: ExecutionBlock
  release_source?: string
  release?: { source?: string; model_ref?: string }
}

interface PreviewState {
  release_source: string
  artifactDetail: string
  executionSummary: string
  writes: string[]
}

interface AdoptReceipt {
  binder_id: string
  destination: string
  totals: { files: number; bytes: number }
}

interface Step {
  step: string
  state: string
  detail: string
}

const props = defineProps<{ missionId?: string }>()
// Explicit mission only (F10/A07): forwarded to the install POST when a
// mounting surface passes one (e.g. route ?mission=); omitted otherwise so
// bodyless installs stay valid. Never guessed from any active/shared context.
const explicitMissionId = computed(() => props.missionId?.trim() || "")

const apps = ref<AppRow[]>([])
const reviewStamp = ref('')
const loaded = ref(false)
const error = ref('')
const busy = ref('')
const receipts = ref<Record<string, Step[]>>({})
const installError = ref<Record<string, string>>({})

const summary = computed(() => {
  const count = apps.value.length
  const installable = apps.value.filter((row) => row.installable).length
  const provided = apps.value.filter((row) => row.state === 'provided-by-host').length
  const parts = [`${count} application${count === 1 ? '' : 's'}`]
  if (reviewStamp.value) parts.push(`reviewed ${reviewStamp.value}`)
  parts.push(`${installable} installable`, `${provided} provided by the host`)
  return parts.join(' · ')
})

// USX Recipe cards/list view (CardMatrix pattern): persisted per surface.
const VIEW_KEY = 'ucore:snackbar-apps:view'
const view = usePanelView("apps", "cards")
try {
  view.value = localStorage.getItem(VIEW_KEY) === 'list' ? 'list' : 'cards'
} catch { /* storage unavailable; cards remain the default */ }
watch(view, (value) => {
  try { localStorage.setItem(VIEW_KEY, value) } catch { /* keep the in-memory view */ }
})

const isOllamaRow = (row: AppRow) =>
  row.type === 'model' || row.release_source === 'ollama' || row.release?.source === 'ollama'
const ollamaRows = computed(() => apps.value.filter(isOllamaRow))
const appRows = computed(() => apps.value.filter((row) => !isOllamaRow(row)))
const ollamaSummary = computed(() => {
  const ready = ollamaRows.value.filter((row) => row.state === 'ready').length
  return `${ollamaRows.value.length} model pack${ollamaRows.value.length === 1 ? '' : 's'} · ${ready} installed`
})

async function downloadModel(row: AppRow) {
  const ref = row.release?.model_ref
  if (!ref) {
    installError.value = { ...installError.value, [row.id]: 'No model reference is recorded for this pack.' }
    return
  }
  if (!window.confirm(`Download ${ref} into Depot and install it into Ollama from there? This uses internet data and local disk space.`)) return
  busy.value = row.id
  installError.value = { ...installError.value, [row.id]: '' }
  try {
    const response = await fetch(`${UCORE_BASE}/api/assistant/models/pull`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        model: ref, confirm: true, pack_id: row.id,
        ...(explicitMissionId.value ? { mission_id: explicitMissionId.value } : {}),
      }),
      signal: AbortSignal.timeout(30000),
    })
    const data = await response.json().catch(() => null)
    if (!response.ok) {
      installError.value = { ...installError.value, [row.id]: String(data?.error ?? 'The Depot download was refused.') }
      return
    }
    receipts.value = {
      ...receipts.value,
      [row.id]: [{ step: 'depot-download', state: 'queued', detail: `${ref} queued — fetched into Depot, verified, then installed from the pack.` }],
    }
    await load()
  } catch {
    installError.value = { ...installError.value, [row.id]: 'Could not reach uCore to start the Depot download.' }
  } finally {
    busy.value = ''
  }
}

function formatBytes(bytes: number) {
  if (!Number.isFinite(bytes) || bytes <= 0) return 'size not declared'
  if (bytes < 1024) return `${bytes} B`
  const units = ['KB', 'MB', 'GB', 'TB']
  let value = bytes / 1024
  let index = 0
  while (value >= 1024 && index < units.length - 1) {
    value /= 1024
    index += 1
  }
  return `${value.toFixed(value < 10 ? 1 : 0)} ${units[index]}`
}

const RUN_TERMINAL = new Set(['completed', 'failed', 'cancelled', 'timed_out'])
const runInputs = ref<Record<string, string>>({})
const runBusy = ref('')
const runError = ref<Record<string, string>>({})
const runState = ref<Record<string, RunState>>({})
const runLogs = ref<Record<string, string[]>>({})
const pollTimers = ref<Record<string, ReturnType<typeof setInterval>>>({})

function normalizeExecution(raw: unknown): ExecutionBlock | undefined {
  if (!raw || typeof raw !== 'object') return undefined
  const block = raw as Partial<ExecutionBlock>
  const mounts = Array.isArray(block.mounts)
    ? block.mounts.map((mount) => ({
        name: String(mount?.name ?? ''),
        kind: String(mount?.kind ?? ''),
        target: String(mount?.target ?? ''),
        access: String(mount?.access ?? ''),
      })).filter((mount) => mount.name)
    : []
  return {
    kind: String(block.kind ?? 'container'),
    image: String(block.image ?? ''),
    network: String(block.network ?? 'none'),
    mounts,
  }
}

function canRun(row: AppRow): boolean {
  return row.state === 'ready' && !!row.execution && runBusy.value !== row.id && !activeRun(row.id)
}

function activeRun(id: string): boolean {
  const run = runState.value[id]
  return !!run && !RUN_TERMINAL.has(run.state)
}

function normalize(row: Partial<AppRow>): AppRow {
  const requirements = row.requirements ?? ({} as AppRow['requirements'])
  const platform = row.platform ?? ({} as AppRow['platform'])
  return {
    id: String(row.id ?? ''),
    name: String(row.name ?? row.id ?? ''),
    type: String(row.type ?? 'application'),
    owner: String(row.owner ?? 'owner not recorded'),
    licence: String(row.licence ?? 'unknown'),
    description: row.description ? String(row.description) : undefined,
    review_status: String(row.review_status ?? 'unknown'),
    state: String(row.state ?? 'unavailable'),
    installable: row.installable === true,
    blocking: Array.isArray(row.blocking)
      ? row.blocking.map((reason) => ({
          kind: String(reason?.kind ?? 'unknown'),
          detail: String(reason?.detail ?? ''),
        }))
      : [],
    platform: {
      os: Array.isArray(platform.os) ? platform.os.map(String) : [],
      cpu: Array.isArray(platform.cpu) ? platform.cpu.map(String) : [],
    },
    requirements: {
      host_tools: Array.isArray(requirements.host_tools)
        ? requirements.host_tools.map(String)
        : [],
      runtime: String(requirements.runtime ?? 'undeclared'),
      disk_bytes: Number(requirements.disk_bytes ?? 0),
      memory_bytes: requirements.memory_bytes !== undefined ? Number(requirements.memory_bytes) : undefined,
    },
    execution: normalizeExecution((row as AppRow).execution),
    release_source: String((row as { release?: { source?: string } }).release?.source ?? ''),
    release: (row as AppRow).release
      ? {
          source: String((row as AppRow).release?.source ?? ''),
          model_ref: (row as AppRow).release?.model_ref ? String((row as AppRow).release?.model_ref) : undefined,
        }
      : undefined,
  }
}

const adoptBinder = ref<Record<string, string>>({})
const adoptBusy = ref('')
const adoptError = ref<Record<string, string>>({})
const adoptReceipt = ref<Record<string, AdoptReceipt>>({})
const previewBusy = ref('')
const previews = ref<Record<string, PreviewState>>({})
const previewError = ref<Record<string, string>>({})
const uninstallBusy = ref('')
const uninstallReceipt = ref<Record<string, string>>({})
const uninstallError = ref<Record<string, string>>({})


async function load() {
  try {
    const response = await fetch(`${UCORE_BASE}/api/catalogue`, {
      cache: 'no-store',
      signal: AbortSignal.timeout(10000),
    })
    if (!response.ok) throw new Error('Catalogue unavailable.')
    const data = await response.json()
    if (!Array.isArray(data?.entries)) throw new Error('The catalogue was not reported.')
    apps.value = data.entries
      .filter((row: unknown) => !!row)
      .map((row: Partial<AppRow>) => normalize(row))
    reviewStamp.value = String(data?.reviewed ?? '')
  } catch {
    error.value = 'Could not reach uCore to read the application catalogue.'
  } finally {
    loaded.value = true
  }
}

async function install(id: string) {
  busy.value = id
  installError.value = { ...installError.value, [id]: '' }
  try {
    const response = await fetch(`${UCORE_BASE}/api/catalogue/${id}/install`, {
      method: 'POST',
      headers: explicitMissionId.value ? { 'Content-Type': 'application/json' } : undefined,
      body: explicitMissionId.value ? JSON.stringify({ mission_id: explicitMissionId.value }) : undefined,
      signal: AbortSignal.timeout(120000),
    })
    const data = await response.json()
    if (!response.ok || data?.success !== true) {
      installError.value = {
        ...installError.value,
        [id]: String(data?.error ?? 'The install was refused.'),
      }
      return
    }
    const steps: Step[] = Array.isArray(data.steps)
      ? data.steps.map((step: Partial<Step>) => ({
          step: String(step.step ?? ''),
          state: String(step.state ?? ''),
          detail: String(step.detail ?? ''),
        }))
      : []
    receipts.value = { ...receipts.value, [id]: steps }
    await load()
  } catch {
    installError.value = { ...installError.value, [id]: 'Could not reach uCore to install.' }
  } finally {
    busy.value = ''
  }
}

function normalizeRun(data: Record<string, unknown>): RunState {
  const outputs = Array.isArray(data.outputs)
    ? data.outputs.map((output) => ({
        path: String((output as RunOutput)?.path ?? ''),
        bytes: Number((output as RunOutput)?.bytes ?? 0),
      })).filter((output) => output.path)
    : []
  return {
    id: String(data.id ?? data.run_id ?? ''),
    state: String(data.state ?? ''),
    error: data.error ? String(data.error) : null,
    outputs,
  }
}

function stopPolling(id: string) {
  const timer = pollTimers.value[id]
  if (timer) {
    clearInterval(timer)
    delete pollTimers.value[id]
  }
}

async function pollRun(id: string, runId: string) {
  try {
    const [runResponse, logResponse] = await Promise.all([
      fetch(`${UCORE_BASE}/api/catalogue/${id}/runs/${runId}`, { cache: 'no-store' }),
      fetch(`${UCORE_BASE}/api/catalogue/${id}/runs/${runId}/logs?tail=200`, { cache: 'no-store' }),
    ])
    if (!runResponse.ok) throw new Error('run unavailable')
    const run = normalizeRun(await runResponse.json())
    runState.value = { ...runState.value, [id]: run }
    if (logResponse.ok) {
      const logs = await logResponse.json()
      const lines = Array.isArray(logs?.lines) ? logs.lines.map(String) : []
      runLogs.value = { ...runLogs.value, [id]: lines }
    }
    if (RUN_TERMINAL.has(run.state)) stopPolling(id)
  } catch {
    stopPolling(id)
  }
}

async function startRun(id: string) {
  const row = apps.value.find((candidate) => candidate.id === id)
  if (!row || !canRun(row)) return
  runBusy.value = id
  runError.value = { ...runError.value, [id]: '' }
  const inputs = (row.execution?.mounts ?? [])
    .filter((mount) => mount.kind === 'input')
    .map((mount) => ({
      mount: mount.name,
      path: (runInputs.value[`${id}:${mount.name}`] ?? '').trim(),
    }))
    .filter((input) => input.path)
  const payload: Record<string, unknown> = { inputs }
  if (explicitMissionId.value) payload.mission_id = explicitMissionId.value
  try {
    const response = await fetch(`${UCORE_BASE}/api/catalogue/${id}/runs`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
      signal: AbortSignal.timeout(30000),
    })
    const data = await response.json()
    if (!response.ok || !data?.run_id) {
      runError.value = {
        ...runError.value,
        [id]: String(data?.error ?? 'The run was refused.'),
      }
      return
    }
    const runId = String(data.run_id)
    runState.value = { ...runState.value, [id]: normalizeRun(data) }
    stopPolling(id)
    pollTimers.value[id] = setInterval(() => { void pollRun(id, runId) }, 2000)
    void pollRun(id, runId)
  } catch {
    runError.value = { ...runError.value, [id]: 'Could not reach uCore to start the run.' }
  } finally {
    runBusy.value = ''
  }
}

async function stopRun(id: string) {
  const run = runState.value[id]
  if (!run) return
  try {
    await fetch(`${UCORE_BASE}/api/catalogue/${id}/runs/${run.id}/cancel`, {
      method: 'POST',
      signal: AbortSignal.timeout(30000),
    })
    await pollRun(id, run.id)
  } catch {
    runError.value = { ...runError.value, [id]: 'Could not stop the run.' }
  }
}

async function adoptRun(id: string) {
  const run = runState.value[id]
  const binderId = adoptBinder.value[id]?.trim() ?? ''
  if (!run || !binderId) return
  adoptBusy.value = id
  adoptError.value = { ...adoptError.value, [id]: '' }
  try {
    const response = await fetch(`${UCORE_BASE}/api/catalogue/${id}/runs/${run.id}/adopt`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ binder_id: binderId }),
      signal: AbortSignal.timeout(30000),
    })
    const data = await response.json()
    if (!response.ok) {
      adoptError.value = { ...adoptError.value, [id]: String(data?.error ?? 'Adoption was refused.') }
      return
    }
    adoptReceipt.value = {
      ...adoptReceipt.value,
      [id]: {
        binder_id: String(data.binder_id ?? binderId),
        destination: String(data.destination ?? ''),
        totals: { files: Number(data.totals?.files ?? 0), bytes: Number(data.totals?.bytes ?? 0) },
      },
    }
  } catch {
    adoptError.value = { ...adoptError.value, [id]: 'Could not reach uCore to adopt the run output.' }
  } finally {
    adoptBusy.value = ''
  }
}

async function previewApp(id: string) {
  previewBusy.value = id
  previewError.value = { ...previewError.value, [id]: '' }
  try {
    const response = await fetch(`${UCORE_BASE}/api/catalogue/${id}/preview`, { cache: 'no-store' })
    const data = await response.json()
    if (!response.ok) {
      previewError.value = { ...previewError.value, [id]: String(data?.error ?? 'Preview was refused.') }
      return
    }
    const artifact = (data.artifact ?? {}) as Record<string, unknown>
    const artifactDetail = artifact.matches_catalogue === true
      ? 'artifact verified'
      : artifact.detail
        ? String(artifact.detail)
        : artifact.present === false
          ? 'artifact absent'
          : 'artifact unverified'
    previews.value = {
      ...previews.value,
      [id]: {
        release_source: String(data.release_source ?? ''),
        artifactDetail,
        executionSummary: data.execution?.image ? String(data.execution.image) : 'none declared',
        writes: Array.isArray(data.writes) ? data.writes.map(String) : [],
      },
    }
  } catch {
    previewError.value = { ...previewError.value, [id]: 'Could not reach uCore to preview.' }
  } finally {
    previewBusy.value = ''
  }
}

async function uninstallApp(id: string) {
  uninstallBusy.value = id
  uninstallError.value = { ...uninstallError.value, [id]: '' }
  try {
    const response = await fetch(`${UCORE_BASE}/api/catalogue/${id}`, {
      method: 'DELETE',
      signal: AbortSignal.timeout(30000),
    })
    const data = await response.json()
    if (!response.ok || data?.success !== true) {
      uninstallError.value = {
        ...uninstallError.value,
        [id]: String(data?.error ?? data?.reason ?? 'Uninstall was refused.'),
      }
      return
    }
    uninstallReceipt.value = {
      ...uninstallReceipt.value,
      [id]: String(data.moved_to ?? data.install_root ?? id),
    }
    await load()
  } catch {
    uninstallError.value = { ...uninstallError.value, [id]: 'Could not reach uCore to uninstall.' }
  } finally {
    uninstallBusy.value = ''
  }
}

onMounted(() => {
  void load()
})

onBeforeUnmount(() => {
  Object.keys(pollTimers.value).forEach(stopPolling)
})
</script>

<style scoped>
.apps { display: grid; gap: var(--usx-spacing-sm); min-width: 0; }
.apps header { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: var(--usx-spacing-sm); }
.apps h3 { display: inline-flex; align-items: center; gap: var(--usx-spacing-xs); margin: 0; font-size: var(--usx-font-size-sm); }
.apps p { margin: 0; }
.summary, .meta { color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-xs); }
.matrix-views { display: flex; gap: var(--usx-spacing-xs); }
.matrix-views > .usx-btn { flex: 1; margin: 0; }
.ollama-section { display: grid; gap: var(--usx-spacing-xs); }
.ollama-section h4 { display: inline-flex; align-items: center; gap: var(--usx-spacing-xs); margin: 0; font-size: var(--usx-font-size-sm); }
.catalogue { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 17.5rem), 1fr)); gap: 1rem; list-style: none; margin: 0; padding: 0; }
.catalogue--list { grid-template-columns: minmax(0, 1fr); }
.catalogue--list .matrix-card { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: var(--usx-spacing-sm); padding: var(--usx-spacing-sm) var(--usx-spacing-md); }
.catalogue--list .app-head { grid-column: 1 / -1; }
.matrix-card {
  display: flex; flex-direction: column; gap: 4px; min-width: 0;
  padding: 1.25rem; border-radius: var(--usx-radius-lg);
  background: var(--usx-color-surface-container, rgba(255, 255, 255, 0.04));
  border: 1px solid var(--usx-color-outline-variant, rgba(255, 255, 255, 0.08));
  transition: transform 0.15s ease, box-shadow 0.15s ease, background 0.15s ease;
}
.matrix-card:hover {
  background: var(--usx-color-surface-container-high, rgba(255, 255, 255, 0.07));
  border-color: var(--usx-color-outline, rgba(255, 255, 255, 0.2));
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.25);
}
.app-head { display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: var(--usx-spacing-sm); }
.app-head strong { font-size: var(--usx-font-size-sm); overflow-wrap: anywhere; }
.state { font-size: var(--usx-font-size-xs); }
.app--ready .state, .app--provided-by-host .state { color: var(--usx-color-success); }
.app--missing-runtime .state, .app--unavailable .state, .app--failed .state { color: var(--usx-color-warning); }
.app--unverified .state { color: var(--usx-color-danger); }
.description { font-size: var(--usx-font-size-xs); overflow-wrap: anywhere; }
.blocking, .steps { display: grid; gap: 2px; list-style: none; margin: 0; padding: 0; font-size: var(--usx-font-size-xs); }
.blocking small, .steps small { color: var(--usx-color-on-surface-muted); }
.actions { display: flex; flex-wrap: wrap; align-items: center; gap: var(--usx-spacing-sm); }
.hosts { color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-xs); }
.install-error { color: var(--usx-color-danger); font-size: var(--usx-font-size-xs); overflow-wrap: anywhere; }
.run-block { display: grid; gap: 4px; }
.run-input { display: grid; gap: 2px; font-size: var(--usx-font-size-xs); color: var(--usx-color-on-surface-muted); }
.run-input input { min-width: 0; }
.run-logs { margin: 0; padding: var(--usx-spacing-sm); background: var(--usx-color-surface-raised, transparent); border: 1px solid var(--usx-color-border); font-size: var(--usx-font-size-xs); overflow-x: auto; white-space: pre-wrap; overflow-wrap: anywhere; }
</style>

