<template>
  <div v-if="open" class="markup-note" :style="{ left: x + 'px', top: y + 'px' }">
    <textarea v-model="note" rows="3" placeholder="Note for Muse…" autofocus @keydown.enter.exact.prevent="send" />
    <div class="markup-note__row">
      <button type="button" @click="send">Send to Muse</button>
      <button type="button" @click="open = false">Cancel</button>
      <span v-if="sent">Sent ✓</span>
    </div>
  </div>
</template>
<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue';
const open = ref(false); const note = ref(''); const x = ref(0); const y = ref(0); const sent = ref(false);
let targetText = '';
function onContext(e: MouseEvent) {
  if (!(e.altKey || e.metaKey)) return;
  e.preventDefault();
  x.value = e.clientX; y.value = e.clientY;
  targetText = (e.target as HTMLElement)?.innerText?.slice(0, 200) || '';
  open.value = true; sent.value = false;
}
async function send() {
  await fetch('/api/markup-note', { method: 'POST', headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ note: note.value, path: location.pathname + location.search, target: targetText, x: x.value, y: y.value }) });
  sent.value = true; note.value = '';
  setTimeout(() => { open.value = false; }, 600);
}
onMounted(() => document.addEventListener('contextmenu', onContext));
onUnmounted(() => document.removeEventListener('contextmenu', onContext));
</script>
<style scoped>
.markup-note { position: fixed; z-index: 9999; background: var(--usx-surface, #fff); border: 1px solid #888; border-radius: 8px; padding: 8px; box-shadow: 0 8px 24px rgba(0,0,0,.25); }
.markup-note textarea { width: 260px; }
.markup-note__row { display: flex; gap: 8px; margin-top: 6px; align-items: center; }
</style>
