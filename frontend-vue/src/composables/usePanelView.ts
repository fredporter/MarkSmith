import { ref, watch } from "vue";

export function usePanelView(panel: string, fallback: "list" | "cards") {
  const key = "ucore.view." + panel;
  const view = ref(fallback);
  try {
    const saved = localStorage.getItem(key);
    if (saved === "list" || saved === "cards") view.value = saved;
  } catch { /* Storage may be disabled. */ }
  watch(view, value => {
    try { localStorage.setItem(key, value); } catch { /* Keep the live selection. */ }
  }, { flush: "sync" });
  return view;
}
