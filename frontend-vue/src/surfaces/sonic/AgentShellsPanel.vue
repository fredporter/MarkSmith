<template>
  <section class="agent-shells" aria-labelledby="agent-shells-heading">
    <div class="agent-shells__head">
      <div>
        <h3 id="agent-shells-heading">Agent connections</h3>
        <p>Every shell, one Universal contract — live status, skills registry, ecosystem map, generated MCP config. Secrets stay as SnackMachine references.</p>
      </div>
      <div class="agent-shells__actions">
        <RouterLink class="usx-btn" to="/system?tab=setup">Setup story</RouterLink>
        <button type="button" class="usx-btn" :disabled="loading" @click="load">
          <UIcon name="refresh" aria-hidden="true" /> Refresh
        </button>
        <button type="button" class="usx-btn" :disabled="generating" @click="regenerate">
          <UIcon name="build" aria-hidden="true" /> Regenerate + install skills
        </button>
      </div>
    </div>

    <p v-if="loading" role="status">Checking agent connections…</p>
    <p v-else-if="error" role="alert">{{ error }}</p>
    <template v-else>
      <div class="agent-shells__summary" role="status">
        <strong>{{ installedCount }} / {{ shells.length }} installed</strong>
        <span v-if="universal">MCP {{ universal.mcp_server_id }} · {{ universal.mcp_http_url }}</span>
        <span v-if="universal">Instructions {{ universal.generated.join(' · ') }} from {{ universal.instructions_source }}</span>
        <span v-if="universal">Skills {{ universal.skills_canonical }} · token {{ universal.mcp_token_ref }}</span>
        <span v-if="skillsSummary">{{ skillsSummary.count }} canonical skills<template v-if="skillsSummary.invalid.length"> · invalid: {{ skillsSummary.invalid.join(', ') }}</template></span>
        <span v-if="generateStatus" role="status">{{ generateStatus }}</span>
      </div>
      <div v-if="ecosystem" class="agent-shells__summary" role="status">
        <span>Lanes: {{ ecosystem.lanes.map(l => l.name).join(' · ') }}</span>
        <span>Hosts: {{ ecosystem.hosts.map(h => `${h.id} (${h.space})`).join(' · ') }}</span>
        <span>{{ ecosystem.repos.length }} repos · {{ ecosystem.products.length }} products · map docs/ECOSYSTEM-MAP.md</span>
      </div>

      <div class="agent-shells__grid">
        <button v-for="shell in shells" :key="shell.id" type="button" class="agent-shell-card"
          :class="{ 'agent-shell-card--selected': shell.id === selectedId }"
          :aria-pressed="shell.id === selectedId" @click="select(shell.id)">
          <span class="agent-shell-card__top">
            <strong>{{ shell.name }}</strong>
            <span class="agent-shell-card__status">{{ shell.installed ? 'installed' : shell.role }}</span>
          </span>
          <span>{{ shell.role }} · {{ shell.providers.join(', ') }}</span>
          <span>{{ shell.version || 'not installed on this host' }}</span>
        </button>
      </div>

      <section v-if="selected" class="agent-shells__detail" aria-labelledby="agent-shell-detail-heading">
        <h4 id="agent-shell-detail-heading">{{ selected.name }}</h4>
        <p>{{ selected.verdict }}</p>
        <dl>
          <dt>Status</dt><dd>{{ selected.installed ? selected.version || 'installed' : 'not installed' }}{{ selected.path ? ` · ${selected.path}` : '' }}</dd>
          <dt>Role</dt><dd>{{ selected.role }}</dd>
          <dt>Providers</dt><dd>{{ selected.providers.join(', ') }}</dd>
          <dt>Instructions</dt><dd>{{ selected.instructions }}</dd>
          <dt>Skills</dt><dd>{{ selected.skills_dir }} · discovery {{ (selected.skills_discovery || []).join(', ') || 'manual' }} · {{ selected.skills_state?.state || 'unknown' }}</dd>
          <dt>MCP config</dt><dd>{{ selected.mcp_config }}</dd>
          <dt>Install</dt><dd>{{ selected.install }}</dd>
          <dt>Licence</dt><dd>{{ selected.licence }}</dd>
          <dt>Secret refs</dt><dd>{{ selected.secret_refs.length ? selected.secret_refs.join(', ') : 'none' }}</dd>
        </dl>
        <div class="agent-shells__actions">
          <button type="button" class="usx-btn" :disabled="!mcpConfig" @click="copyConfig">
            <UIcon name="content_copy" aria-hidden="true" /> Copy MCP config
          </button>
          <span v-if="copyStatus" role="status">{{ copyStatus }}</span>
        </div>
        <p v-if="configError" role="alert">{{ configError }}</p>
        <pre v-else-if="mcpConfig" class="agent-shells__config">{{ mcpConfig }}</pre>
        <p v-else role="status">Loading MCP config…</p>
      </section>
    </template>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { UCORE_BASE } from '../../api/base'
import UIcon from '../../skills/atoms/UIcon.vue'

interface Universal {
  instructions_source: string
  generated: string[]
  skills_canonical: string
  mcp_server_id: string
  mcp_http_url: string
  mcp_token_ref: string
}
interface Shell {
  id: string; name: string; role: string; licence: string; install: string
  instructions: string; skills_dir: string; skills_discovery?: string[]
  skills_state?: { discovery: string[]; state: string }
  mcp_config: string
  providers: string[]; secret_refs: string[]; verdict: string
  installed: boolean; path: string | null; version: string | null
}
interface Ecosystem {
  lanes: { id: string; name: string }[]
  hosts: { id: string; space: string }[]
  repos: { id: string }[]; products: { id: string }[]
}

const shells = ref<Shell[]>([])
const universal = ref<Universal | null>(null)
const selectedId = ref('')
const loading = ref(false)
const error = ref('')
const mcpConfig = ref('')
const configError = ref('')
const copyStatus = ref('')
const skillsSummary = ref<{ count: number; invalid: string[] } | null>(null)
const ecosystem = ref<Ecosystem | null>(null)
const generating = ref(false)
const generateStatus = ref('')
const selected = computed(() => shells.value.find(shell => shell.id === selectedId.value))
const installedCount = computed(() => shells.value.filter(shell => shell.installed).length)

async function loadConfig(id: string) {
  mcpConfig.value = ''
  configError.value = ''
  copyStatus.value = ''
  try {
    const response = await fetch(`${UCORE_BASE}/api/agent-shells/${encodeURIComponent(id)}/mcp-config`, {
      signal: AbortSignal.timeout(8000),
    })
    if (!response.ok) throw new Error(`MCP config ${response.status}`)
    mcpConfig.value = await response.text()
  } catch {
    configError.value = 'Could not load generated MCP config for this shell.'
  }
}

async function select(id: string) {
  selectedId.value = id
  await loadConfig(id)
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    const response = await fetch(`${UCORE_BASE}/api/agent-shells`, {
      signal: AbortSignal.timeout(8000),
    })
    if (!response.ok) throw new Error(`agent-shells ${response.status}`)
    const data = await response.json()
    if (!Array.isArray(data.shells)) throw new Error('invalid agent-shells payload')
    shells.value = data.shells
    universal.value = data.universal ?? null
    skillsSummary.value = data.skills ?? null
    ecosystem.value = data.ecosystem ?? null
    const keep = shells.value.some(shell => shell.id === selectedId.value)
    await select(keep ? selectedId.value : shells.value[0]?.id ?? '')
  } catch {
    error.value = 'Agent connections unavailable on this host. Reload to try again.'
    shells.value = []
  } finally {
    loading.value = false
  }
}

async function copyConfig() {
  try {
    await navigator.clipboard.writeText(mcpConfig.value)
    copyStatus.value = 'MCP config copied.'
  } catch {
    copyStatus.value = 'Copy unavailable — select the config text manually.'
  }
}

async function regenerate() {
  generating.value = true
  generateStatus.value = ''
  try {
    const response = await fetch(`${UCORE_BASE}/api/agent-shells/generate`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ confirm: true }),
      signal: AbortSignal.timeout(15000),
    })
    if (!response.ok) throw new Error(`generate ${response.status}`)
    const result = await response.json()
    generateStatus.value = result.conflicts?.length
      ? `Generated with conflicts (not clobbered): ${result.conflicts.join(', ')}`
      : `Regenerated ${result.changed?.length ?? 0} file(s); skills installed per shell.`
    await load()
  } catch {
    generateStatus.value = 'Regenerate failed on this host — run scripts/generate_agent_shells.py.'
  } finally {
    generating.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.agent-shells { display: grid; gap: var(--usx-spacing-sm); min-inline-size: 0; }
.agent-shells__head { display: flex; justify-content: space-between; gap: var(--usx-spacing-sm); flex-wrap: wrap; }
.agent-shells h3, .agent-shells h4, .agent-shells p { margin: 0; }
.agent-shells__head p, .agent-shells__summary { color: var(--usx-color-on-surface-muted); }
.agent-shells__actions { display: flex; gap: var(--usx-spacing-xs); flex-wrap: wrap; align-items: center; }
.agent-shells__summary { display: flex; gap: var(--usx-spacing-sm); flex-wrap: wrap; }
.agent-shells__grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 14rem), 1fr)); gap: var(--usx-spacing-xs); }
.agent-shell-card { display: grid; gap: var(--usx-spacing-xs); text-align: start; padding: var(--usx-spacing-sm); border: 1px solid var(--usx-color-border); border-radius: var(--usx-radius-md); background: var(--usx-color-surface); color: var(--usx-color-on-surface); cursor: pointer; overflow-wrap: anywhere; }
.agent-shell-card--selected { border-color: var(--usx-color-primary); }
.agent-shell-card__top { display: flex; justify-content: space-between; gap: var(--usx-spacing-xs); flex-wrap: wrap; }
.agent-shell-card__status { color: var(--usx-color-primary); }
.agent-shells__detail { display: grid; gap: var(--usx-spacing-sm); padding: var(--usx-spacing-md); border: 1px solid var(--usx-color-border); border-radius: var(--usx-radius-md); min-inline-size: 0; }
.agent-shells dl { display: grid; grid-template-columns: minmax(0, max-content) minmax(0, 1fr); gap: var(--usx-spacing-xs) var(--usx-spacing-sm); margin: 0; overflow-wrap: anywhere; }
.agent-shells dt { font-weight: 600; }
.agent-shells dd { margin: 0; }
.agent-shells__config { margin: 0; padding: var(--usx-spacing-sm); overflow: auto; border: 1px solid var(--usx-color-border); border-radius: var(--usx-radius-md); background: var(--usx-color-surface-muted, var(--usx-color-surface)); white-space: pre-wrap; overflow-wrap: anywhere; }
</style>
