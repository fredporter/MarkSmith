<template>
  <div class="binder-links">
    <p v-if="error" role="alert">{{ error }}</p>
    <template v-for="sheet in links.sheets" :key="sheet.title">
      <a v-if="sheet.url && isSheet(sheet.url)" :href="sheet.url" target="_blank" rel="noopener noreferrer" class="usx-btn">
        <UIcon name="open_in_new" /> {{ sheet.title }} · Google Sheets
      </a>
      <span v-else>{{ sheet.title }} · Enable uCoreGoo to open Google Sheets.</span>
    </template>
    <button v-for="note in links.notes" :key="note.id" class="usx-btn"
      @click="emit('open-note', { path: note.path, filename: note.title + '.md' })">
      <UIcon name="description" /> {{ note.title }}
    </button>
    <details v-if="links.contacts.length">
      <summary>Linked contacts ({{ links.contacts.length }})</summary>
      <ul>
        <li v-for="contact in links.contacts" :key="contact.id">
          <strong>{{ contact.title }}</strong> {{ [...contact.emails, ...contact.phones].join(' · ') }}
        </li>
      </ul>
    </details>
    <details @toggle="expanded = ($event.target as HTMLDetailsElement).open">
      <summary>Apple sync settings</summary>
      <p>Select Contacts groups, Reminders lists or Notes folders for this mission. Scheduling starts off. Notes share one Markdown file across missions.</p>
      <ConnectionsPanel v-if="expanded" :key="identity.activeProfileId" connections-only
        provider-mode="local" :binder-scope="binder" @changed="refresh" />
    </details>
    <button class="usx-btn" @click="refresh"><UIcon name="refresh" /> Refresh links</button>
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from "vue";
import ConnectionsPanel from "../../system/ConnectionsPanel.vue";
import UIcon from "../../../skills/atoms/UIcon.vue";
import { UCORE_BASE } from "../../../api/base";
import { useIdentityStore } from "../../../stores/identity";

const props = defineProps<{binder: string}>();
const emit = defineEmits<{ "open-note": [document: {path: string; filename: string}] }>();
const identity = useIdentityStore();
type Links = {
  contacts: {id:string; title:string; emails:string[]; phones:string[]}[];
  notes: {id:string; title:string; path:string}[];
  sheets: {title:string; url:string | null}[];
};
const empty = (): Links => ({contacts: [], notes: [], sheets: []});
const links = ref<Links>(empty());
const expanded = ref(false);
const error = ref("");
let revision = 0;

function isSheet(url: string) {
  return /^https:\/\/docs\.google\.com\/spreadsheets\/d\/[\w-]+\/edit(?:\?|$)/.test(url);
}

async function refresh() {
  const current = ++revision;
  links.value = empty();
  error.value = "";
  if (!props.binder) return;
  try {
    const response = await fetch(`${UCORE_BASE}/api/connections/binders/${encodeURIComponent(props.binder)}`);
    if (!response.ok) throw new Error();
    const result = await response.json();
    if (current === revision && result.contacts && result.notes && result.sheets) links.value = result;
  } catch {
    if (current === revision) error.value = "Could not load mission connections.";
  }
}
watch(() => [props.binder, identity.activeProfileId], refresh, {immediate: true});
</script>

<style scoped>
.binder-links { display: grid; gap: 0.6rem; justify-items: start; overflow-wrap: anywhere; }
.binder-links details { width: 100%; min-width: 0; }
.binder-links summary { cursor: pointer; }
.binder-links .usx-btn { max-width: 100%; white-space: normal; text-align: left; }
</style>
