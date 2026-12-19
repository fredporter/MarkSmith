<template>
  <section class="collections" aria-label="Collections picker">
    <h3>Collections</h3>
    <p class="collections__intro">Per-binder Apple lists, groups, folders and message chat allowlists (read-only, empty = none). Saving writes Snackbar collections.toml.</p>
    <ul class="collections__grid">
      <li v-for="row in drafts" :key="row.slug" class="collections__card">
        <header>
          <strong>{{ row.slug }}</strong>
          <label class="collections__toggle">
            <input v-model="row.enabled" type="checkbox" :aria-label="`Enable ${row.slug} collection`" />
            {{ row.enabled ? 'Enabled' : 'Disabled' }}
          </label>
        </header>
        <label>Reminders list <input v-model="row.reminders_list" type="text" /></label>
        <label>Contacts group <input v-model="row.contacts_group" type="text" /></label>
        <label>Notes folder <input v-model="row.notes_folder" type="text" /></label>
        <label>iMessage chats (comma-separated, empty = none) <input v-model="row.imessage_chats" type="text" /></label>
        <label>WhatsApp chats <input v-model="row.whatsapp_chats" type="text" /></label>
        <label>Messenger threads <input v-model="row.messenger_threads" type="text" /></label>
        <label>Instagram threads <input v-model="row.instagram_threads" type="text" /></label>
        <button type="button" class="usx-btn usx-btn--primary" @click="save(row)">Save {{ row.slug }}</button>
        <span v-if="saved === row.slug" role="status">Saved</span>
      </li>
    </ul>
  </section>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue';

export interface CollectionRow {
  slug: string; reminders_list: string; contacts_group: string;
  notes_folder: string; enabled: boolean;
  imessage_chats: string; whatsapp_chats: string;
  messenger_threads: string; instagram_threads: string;
}
const props = defineProps<{ collections: CollectionRow[] }>();
const emit = defineEmits<{ saved: [CollectionRow] }>();
const drafts = ref<CollectionRow[]>([]);
const saved = ref('');
watch(() => props.collections, (rows) => { drafts.value = rows.map((r) => ({ ...r })); }, { immediate: true });

async function save(row: CollectionRow) {
  const r = await fetch('/api/snackbar/collections', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(row),
  });
  if (!r.ok) return;
  saved.value = row.slug;
  emit('saved', { ...row });
}
</script>

<style scoped>
.collections { display: grid; gap: var(--usx-spacing-sm); }
.collections h3 { margin: 0; font-size: var(--usx-font-size-lg); }
.collections__intro { margin: 0; color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-sm); }
.collections__grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 16rem), 1fr)); gap: var(--usx-spacing-sm); margin: 0; padding: 0; list-style: none; }
.collections__card { display: grid; gap: var(--usx-spacing-sm); padding: var(--usx-card-padding); background: var(--usx-color-surface-variant); border: var(--usx-border-width) solid var(--usx-color-border); border-radius: var(--usx-radius-lg); }
.collections__card header { display: flex; justify-content: space-between; gap: var(--usx-spacing-sm); }
.collections__card label { display: grid; gap: var(--usx-spacing-xs); font-size: var(--usx-font-size-sm); color: var(--usx-color-on-surface-muted); }
.collections__toggle { display: flex !important; align-items: center; }
.collections__card input[type='text'] { min-height: var(--usx-touch-min); padding-inline: var(--usx-spacing-sm); border: var(--usx-border-width) solid var(--usx-color-border); border-radius: var(--usx-radius-md); background: var(--usx-color-surface); color: var(--usx-color-on-surface); }
</style>
