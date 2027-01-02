/**
 * Shared documentation reader state for the Knowledge surface and Finder.
 * The documentation sidebar lives in the global filepicker; this store keeps
 * the tree, selection, outline, and open document in one place.
 */
import { defineStore } from "pinia";
import { computed, ref } from "vue";
import {
  buildDocumentationGroups,
  extractDocumentOutline,
  type DocumentationSelection,
  type DocumentationVault,
} from "../surfaces/documentation/documentationNav";
import udosDocumentation from "../../../docs/UDOS_DOCUMENTATION.md?raw";

export const useDocumentationLibraryStore = defineStore("documentationLibrary", () => {
  const vaults = ref<DocumentationVault[]>([]);
  const treeLoading = ref(false);
  const treeError = ref("");
  const loading = ref(false);
  const content = ref(udosDocumentation);
  const selection = ref<DocumentationSelection | null>(null);
  const outlineRequest = ref("");
  let treeRequest = 0;
  let documentRequest = 0;

  const groups = computed(() => buildDocumentationGroups(vaults.value));
  const outline = computed(() => extractDocumentOutline(content.value));

  async function ensureTree(force = false) {
    if (!force && (vaults.value.length || treeLoading.value)) return;
    const request = ++treeRequest;
    treeLoading.value = true;
    treeError.value = "";
    try {
      const res = await fetch("/api/docs/wiki/tree");
      if (!res.ok) throw new Error(`Documentation tree returned ${res.status}`);
      const data = await res.json();
      if (request === treeRequest) vaults.value = data.vaults ?? [];
    } catch {
      if (request === treeRequest) {
        vaults.value = [];
        treeError.value = "Documentation sources are unavailable. Refresh to retry.";
      }
    } finally {
      if (request === treeRequest) treeLoading.value = false;
    }
  }

  function openOverview() {
    ++documentRequest;
    selection.value = null;
    loading.value = false;
    content.value = udosDocumentation;
  }

  async function openDocument(next: DocumentationSelection) {
    if (
      selection.value?.source === next.source &&
      selection.value?.path === next.path &&
      content.value
    ) {
      return;
    }
    if (next.source === "ucore-docs" && next.path === "UDOS_DOCUMENTATION.md") {
      openOverview();
      return;
    }
    selection.value = next;
    const request = ++documentRequest;
    loading.value = true;
    try {
      const res = await fetch(
        `/api/docs/content?source=${encodeURIComponent(next.source)}&path=${encodeURIComponent(next.path)}`,
        { signal: AbortSignal.timeout(8000) },
      );
      if (!res.ok) throw new Error(`Document request returned ${res.status}`);
      const data = await res.json();
      if (request !== documentRequest) return;
      content.value = data.content || `# Unable to load document\n\nPath: \`${next.path}\``;
    } catch {
      if (request === documentRequest) {
        content.value = `# Unable to load document\n\nPath: \`${next.path}\``;
      }
    } finally {
      if (request === documentRequest) loading.value = false;
    }
  }

  function requestOutline(id: string) {
    outlineRequest.value = id;
  }

  function clearOutlineRequest() {
    outlineRequest.value = "";
  }

  return {
    vaults,
    treeLoading,
    treeError,
    loading,
    content,
    selection,
    outlineRequest,
    groups,
    outline,
    ensureTree,
    openOverview,
    openDocument,
    requestOutline,
    clearOutlineRequest,
  };
});
