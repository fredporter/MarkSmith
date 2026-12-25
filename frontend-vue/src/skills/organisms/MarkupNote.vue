<template>
  <div
    v-if="open"
    class="markup-note"
    :style="{ left: x + 'px', top: y + 'px' }"
    role="dialog"
    aria-label="Markup note for Muse"
  >
    <p class="markup-note__summary">{{ elementSummary }}</p>
    <p class="markup-note__coords">{{ coordinateSummary }}</p>
    <figure class="markup-note__shot">
      <img
        v-if="screenshot?.status === 'captured' && screenshot.dataUrl"
        class="markup-note__thumb"
        :src="screenshot.dataUrl"
        alt="Annotated screenshot Muse will receive"
      />
      <figcaption
        class="markup-note__shot-status"
        :class="{ 'markup-note__error': screenshotFailed }"
      >
        {{ screenshotStatus }}
      </figcaption>
    </figure>
    <textarea
      v-model="note"
      rows="3"
      placeholder="Note for Muse… (Enter sends, Shift+Enter new line)"
      autofocus
      @keydown.enter.exact.prevent="send"
      @keydown.escape.prevent="open = false"
    />
    <div class="markup-note__row">
      <button type="button" :disabled="sending" @click="send">
        Send to Muse
      </button>
      <button type="button" :disabled="sending" @click="open = false">
        Cancel
      </button>
      <span v-if="sent">Sent ✓</span>
      <span v-if="error" class="markup-note__error">{{ error }}</span>
    </div>
  </div>
</template>
<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue';
import {
  accessibleName,
  captureMarkupDiagnostics,
  captureMarkupScreenshot,
  componentName,
  implicitRole,
  type JsonValue,
  type ScreenshotResult,
} from './markupDiagnostics';

const open = ref(false); const note = ref(''); const x = ref(0); const y = ref(0);
const sent = ref(false); const sending = ref(false); const error = ref('');
const screenshot = ref<ScreenshotResult | null>(null);
const elementSummary = ref('');
const coordinateSummary = ref('');
let targetText = '';
let clickPoint = { clientX: 0, clientY: 0, pageX: 0, pageY: 0 };
let diagnosticsPromise: Promise<{ [key: string]: JsonValue }> | null = null;
let screenshotPromise: Promise<ScreenshotResult> | null = null;

const screenshotFailed = computed(
  () => screenshot.value !== null && screenshot.value.status !== 'captured',
);
const screenshotStatus = computed(() => {
  if (!screenshot.value) return 'Screenshot: capturing what you saw…';
  if (screenshot.value.status === 'captured') {
    return `Screenshot captured ${screenshot.value.width}×${screenshot.value.height}` +
      ' — red outline is the element, marker is your click.';
  }
  return `Screenshot FAILED (${screenshot.value.error || screenshot.value.status}).` +
    ' The note will still save and say so.';
});

function onContext(e: MouseEvent) {
  if (!(e.altKey || e.metaKey)) return;
  e.preventDefault();
  e.stopPropagation();
  const target = e.target instanceof Element ? e.target : document.body;
  const rect = target.getBoundingClientRect();
  clickPoint = {
    clientX: Math.round(e.clientX), clientY: Math.round(e.clientY),
    pageX: Math.round(e.pageX), pageY: Math.round(e.pageY),
  };
  // Keep the popup on screen near the click (popup position only — the
  // recorded click coordinates are the raw point above).
  x.value = Math.max(8, Math.min(e.clientX, window.innerWidth - 340));
  y.value = Math.max(8, Math.min(e.clientY, window.innerHeight - 600));
  targetText = (target as HTMLElement)?.innerText?.slice(0, 200) || '';
  const name = accessibleName(target);
  const role = implicitRole(target);
  const component = componentName(target);
  elementSummary.value =
    `${target.tagName.toLowerCase()}` +
    (role ? ` [${role}]` : '') +
    (name ? ` “${name.slice(0, 80)}”` : '') +
    (component ? ` · ${component}` : '') +
    ` · ${Math.round(rect.width)}×${Math.round(rect.height)}px`;
  const offsetX = e.clientX - rect.left;
  const offsetY = e.clientY - rect.top;
  coordinateSummary.value =
    `Click ${clickPoint.clientX},${clickPoint.clientY} viewport · ` +
    `${clickPoint.pageX},${clickPoint.pageY} page · ` +
    `${Math.round(offsetX)},${Math.round(offsetY)}px in element` +
    (rect.width && rect.height
      ? ` (${Math.round((offsetX / rect.width) * 100)}%,` +
        `${Math.round((offsetY / rect.height) * 100)}%)`
      : '') +
    ` · viewport ${window.innerWidth}×${window.innerHeight}`;
  // Capture diagnostics and screenshot at click time, before typing or
  // scrolling can change what Fred saw. The box itself is excluded.
  diagnosticsPromise = captureMarkupDiagnostics(e);
  screenshot.value = null;
  screenshotPromise = captureMarkupScreenshot({
    clientX: e.clientX,
    clientY: e.clientY,
    rect: { x: rect.x, y: rect.y, width: rect.width, height: rect.height },
  });
  void screenshotPromise.then((result) => { screenshot.value = result; });
  open.value = true; sent.value = false; error.value = '';
}

async function send() {
  if (sending.value) return;
  sending.value = true; error.value = '';
  try {
    const diagnostics = diagnosticsPromise ? await diagnosticsPromise : null;
    const shot = screenshotPromise
      ? await screenshotPromise
      : { status: 'error' as const, error: 'screenshot was never started' };
    screenshot.value = shot;
    const response = await fetch('/api/markup-note', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({
        schemaVersion: 3,
        note: note.value,
        path: location.pathname + location.search + location.hash,
        target: targetText,
        x: clickPoint.clientX,
        y: clickPoint.clientY,
        click: clickPoint,
        diagnostics,
        screenshot: shot,
      }),
    });
    if (!response.ok) throw new Error(`markup-note failed: ${response.status}`);
    sent.value = true; note.value = '';
    setTimeout(() => { open.value = false; }, 600);
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'Send failed';
  } finally {
    sending.value = false;
  }
}
// Capture phase: surfaces that stopPropagation their own contextmenu
// (tree nodes, editors) must not swallow Fred's markup gesture. Safari
// fires contextmenu with altKey/metaKey for Option/Cmd + right-click.
onMounted(() => document.addEventListener('contextmenu', onContext, true));
onUnmounted(() => document.removeEventListener('contextmenu', onContext, true));
</script>
<style scoped>
.markup-note {
  position: fixed;
  z-index: 9999;
  width: 320px;
  max-height: calc(100vh - 16px);
  overflow-y: auto;
  background: var(--usx-color-surface);
  color: var(--usx-color-on-surface);
  border: 1px solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  padding: var(--usx-spacing-sm);
  box-shadow: 0 var(--usx-spacing-sm) var(--usx-spacing-lg)
    var(--usx-color-border-dark);
}
.markup-note textarea { width: 100%; box-sizing: border-box; }
.markup-note__summary {
  margin: 0 0 var(--usx-spacing-xs);
  font-size: var(--usx-font-size-sm);
  font-weight: var(--usx-font-weight-semibold);
  overflow-wrap: anywhere;
}
.markup-note__coords {
  margin: 0 0 var(--usx-spacing-sm);
  font-size: var(--usx-font-size-xs);
  color: var(--usx-color-on-surface-muted);
  overflow-wrap: anywhere;
}
.markup-note__shot { margin: 0 0 var(--usx-spacing-sm); }
.markup-note__thumb {
  display: block;
  width: 100%;
  max-height: 140px;
  object-fit: contain;
  object-position: top left;
  border: 1px solid var(--usx-color-border);
  border-radius: var(--usx-radius-sm);
}
.markup-note__shot-status {
  margin-top: var(--usx-spacing-xs);
  font-size: var(--usx-font-size-xs);
  color: var(--usx-color-on-surface-muted);
  overflow-wrap: anywhere;
}
.markup-note__row {
  display: flex;
  gap: var(--usx-spacing-sm);
  margin-top: var(--usx-spacing-sm);
  align-items: center;
}
.markup-note__error { color: var(--usx-color-danger); }
</style>
