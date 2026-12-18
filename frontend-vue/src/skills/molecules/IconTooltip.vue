<template>
  <Teleport to="body">
    <div v-if="label" ref="tip" class="icon-tooltip" role="tooltip">{{ label }}</div>
  </Teleport>
</template>

<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref } from "vue";

const tip = ref<HTMLElement>();
const label = ref("");
let active: HTMLElement | null = null;

function hide() {
  active = null;
  label.value = "";
}

async function show(event: Event) {
  if (event instanceof PointerEvent && event.pointerType === "touch") return;
  const control = event.target instanceof Element
    ? event.target.closest<HTMLElement>('button, a, [role="tab"], [role="button"], summary')
    : null;
  if (!control || !control.querySelector(".u-icon") ||
      (event.type === "focusin" && !control.matches(":focus-visible"))) return;
  if (control === active) return;
  active = control;
  label.value = control.getAttribute("aria-label") || control.title ||
    control.querySelector(".u-icon")?.getAttribute("aria-label") || "";
  await nextTick();
  if (!tip.value || active !== control) return;
  const box = control.getBoundingClientRect();
  const { width, height } = tip.value.getBoundingClientRect();
  const left = Math.max(0, Math.min(innerWidth - width, box.left + (box.width - width) / 2));
  const top = box.bottom + height <= innerHeight ? box.bottom : Math.max(0, box.top - height);
  tip.value.style.left = left + "px";
  tip.value.style.top = top + "px";
}

function leave(event: Event) {
  if (event instanceof MouseEvent || event instanceof FocusEvent) {
    if (event.relatedTarget instanceof Node && active?.contains(event.relatedTarget)) return;
  }
  hide();
}

const events = { pointerover: show, focusin: show, pointerout: leave, focusout: leave,
  pointerdown: hide, keydown: hide, scroll: hide, resize: hide, blur: hide };
onMounted(() => {
  for (const [name, handler] of Object.entries(events)) window.addEventListener(name, handler, true);
});
onBeforeUnmount(() => {
  for (const [name, handler] of Object.entries(events)) window.removeEventListener(name, handler, true);
});
</script>

<style scoped>
.icon-tooltip {
  position: fixed;
  pointer-events: none;
  z-index: var(--usx-zindex-chat-overlay);
  max-width: 100vw;
  box-sizing: border-box;
  overflow-wrap: anywhere;
  padding: var(--usx-spacing-xs) var(--usx-spacing-sm);
  border-radius: var(--usx-radius-sm);
  box-shadow: var(--usx-shadow-sm);
  background: var(--usx-color-on-surface);
  color: var(--usx-color-surface);
  font-size: var(--usx-font-size-sm);
}
</style>
