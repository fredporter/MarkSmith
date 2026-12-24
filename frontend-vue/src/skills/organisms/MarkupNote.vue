<template>
  <div v-if="open" class="markup-note" :style="{ left: x + 'px', top: y + 'px' }">
    <textarea v-model="note" rows="3" placeholder="Note for Muse…" autofocus @keydown.enter.exact.prevent="send" />
    <label class="markup-note__screenshot">
      <UsxToggle v-model="includeScreenshot" aria-label="Include screenshot" />
      Include screenshot (browser will ask)
    </label>
    <div class="markup-note__row">
      <button type="button" :disabled="sending" @click="send">Send to Muse</button>
      <button type="button" :disabled="sending" @click="open = false">Cancel</button>
      <span v-if="sent">Sent ✓</span>
      <span v-if="error" class="markup-note__error">{{ error }}</span>
    </div>
  </div>
</template>
<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue';
import UsxToggle from '../molecules/UsxToggle.vue';
import {
  captureMarkupDiagnostics,
  captureScreenshot,
  type JsonValue,
} from './markupDiagnostics';

const open = ref(false); const note = ref(''); const x = ref(0); const y = ref(0);
const sent = ref(false); const sending = ref(false); const error = ref('');
const includeScreenshot = ref(false);
let targetText = '';
let diagnosticsPromise: Promise<{ [key: string]: JsonValue }> | null = null;

function onContext(e: MouseEvent) {
  if (!(e.altKey || e.metaKey)) return;
  e.preventDefault();
  // Keep the popup on screen near the click.
  x.value = Math.max(8, Math.min(e.clientX, window.innerWidth - 300));
  y.value = Math.max(8, Math.min(e.clientY, window.innerHeight - 190));
  targetText = (e.target as HTMLElement)?.innerText?.slice(0, 200) || '';
  // Capture at click time, before the popup itself changes the layout.
  diagnosticsPromise = captureMarkupDiagnostics(e);
  open.value = true; sent.value = false; error.value = '';
}

async function send() {
  if (sending.value) return;
  sending.value = true; error.value = '';
  try {
    const diagnostics = diagnosticsPromise ? await diagnosticsPromise : null;
    const screenshot = includeScreenshot.value
      ? await captureScreenshot()
      : { status: 'not-requested' as const };
    const response = await fetch('/api/markup-note', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({
        schemaVersion: 2,
        note: note.value,
        path: location.pathname + location.search + location.hash,
        target: targetText,
        x: Math.round(x.value),
        y: Math.round(y.value),
        diagnostics,
        screenshot,
      }),
    });
    if (!response.ok) throw new Error(`markup-note failed: ${response.status}`);
    sent.value = true; note.value = ''; includeScreenshot.value = false;
    setTimeout(() => { open.value = false; }, 600);
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'Send failed';
  } finally {
    sending.value = false;
  }
}
onMounted(() => document.addEventListener('contextmenu', onContext));
onUnmounted(() => document.removeEventListener('contextmenu', onContext));
</script>
<style scoped>
.markup-note { position: fixed; z-index: 9999; background: var(--usx-surface, #fff); border: 1px solid #888; border-radius: 8px; padding: 8px; box-shadow: 0 8px 24px rgba(0,0,0,.25); }
.markup-note textarea { width: 260px; }
.markup-note__screenshot { display: flex; gap: 6px; align-items: center; margin-top: 6px; font-size: 0.85em; }
.markup-note__row { display: flex; gap: 8px; margin-top: 6px; align-items: center; }
.markup-note__error { color: var(--usx-danger, #b3261e); }
</style>
