/**
 * @module utils/researchToBangle
 * @description Scrape a BrowserUI card URL, save it as a research document
 * under `/research` via the workspace store (`/api/editor/files`), then open
 * it in Bangle (the workflow editor tab). No `create-research-doc` endpoint:
 * the existing scrape + files endpoints already cover the whole flow.
 *
 * Dependencies are injected so the helper is unit-testable without Pinia,
 * a router, or the network. Production callers use `defaultResearchToBangleDeps`.
 */
import { buildResearchDocument, type ScrapedContent } from "./webScraper";
import type { FileNode } from "../stores/workspace";
import { getEditorSurface } from "../composables/useEditorSurface";

export interface ResearchCardInput {
  title: string;
  description: string;
  url: string;
  tags?: string[];
}

export interface ResearchToBangleDeps {
  fetchScrape: (url: string) => Promise<ScrapedContent | null>;
  createFile: (parentPath: string, name: string) => Promise<FileNode>;
  updateFileContent: (id: string, content: string) => void;
  saveFile: (path: string, content: string) => Promise<unknown>;
  selectInWorkflow: (file: {
    id: string;
    path: string;
    filename: string;
    extension: string;
    content: string;
    version?: string;
  }) => void;
  pushEditorRoute: (filePath: string) => Promise<unknown>;
  existingPaths?: () => string[];
  folder?: string;
}

export interface ResearchToBangleResult {
  node: FileNode;
  filename: string;
  content: string;
  /** True when the scrape failed and the saved body is the plain-link fallback. */
  scrapeFailed: boolean;
}

export const RESEARCH_FOLDER = "/research";

function suffixed(filename: string, n: number): string {
  if (n <= 1) return filename;
  const dot = filename.lastIndexOf(".");
  const stem = dot > 0 ? filename.slice(0, dot) : filename;
  const ext = dot > 0 ? filename.slice(dot) : ".md";
  return `${stem}-${n}${ext}`;
}

function isNameCollision(error: unknown): boolean {
  return error instanceof Error && /already exists/i.test(error.message);
}

/**
 * Scrape → build → create (unique name under the research folder) → save →
 * select → route to the editor. A failed scrape falls back to the plain-link
 * document from `buildResearchDocument`; a name-collision create error is
 * retried with the next suffix, and any other create error propagates.
 */
export async function openResearchCardInBangle(
  card: ResearchCardInput,
  deps: ResearchToBangleDeps,
): Promise<ResearchToBangleResult> {
  const folder = deps.folder ?? RESEARCH_FOLDER;
  const scraped = card.url ? await deps.fetchScrape(card.url) : null;
  const { filename, content } = buildResearchDocument(card, scraped);
  const scrapeFailed = !scraped;

  const taken = new Set((deps.existingPaths?.() ?? []).map((p) => p.split("/").pop() ?? p));
  let suffix = 1;
  while (taken.has(suffixed(filename, suffix))) suffix += 1;

  let node: FileNode | null = null;
  let lastError: unknown = null;
  // Bounded walk: the known tree gives a free name up front, and the suffix
  // walk only covers collisions the stale tree did not know about.
  for (let attempt = 0; attempt < 10 && !node; attempt += 1) {
    try {
      node = await deps.createFile(folder, suffixed(filename, suffix));
    } catch (error) {
      if (!isNameCollision(error)) throw error;
      lastError = error;
      suffix += 1;
    }
  }
  if (!node) throw lastError instanceof Error ? lastError : new Error("Research document could not be created");

  deps.updateFileContent(node.id, content);
  await deps.saveFile(node.path, content);
  deps.selectInWorkflow({
    id: node.path,
    path: node.path,
    filename: node.name,
    extension: "md",
    content,
    version: node.version,
  });
  await deps.pushEditorRoute(node.path);

  return { node, filename: node.name, content, scrapeFailed };
}

/**
 * Production dependencies wired to the workspace/workflow stores and the
 * Vue router, mirroring `ConnectionsPanel.openInEditor`: populate the shared
 * editor surface, select in the workflow store, then route to
 * `/workflow?tab=editor&file=…`.
 */
export function defaultResearchToBangleDeps(args: {
  workspace: {
    createFile: (parentPath: string, name: string) => Promise<FileNode>;
    updateFileContent: (id: string, content: string) => void;
    saveFile: (path: string, content: string) => Promise<unknown>;
    tree: FileNode[];
  };
  workflow: {
    selectFile: (file: {
      id: string;
      path: string;
      filename: string;
      extension: string;
      binder: string;
      content: string;
      readOnly: boolean;
      version?: string;
    }) => void;
  };
  router: { push: (location: { path: string; query: Record<string, string> }) => Promise<unknown> };
  fetchScrapeOverride?: (url: string) => Promise<ScrapedContent | null>;
}): ResearchToBangleDeps {
  const collectPaths = (nodes: FileNode[], out: string[] = []): string[] => {
    for (const node of nodes) {
      out.push(node.path);
      if (node.children) collectPaths(node.children, out);
    }
    return out;
  };
  return {
    fetchScrape: args.fetchScrapeOverride ?? (async () => null),
    createFile: (parent, name) => args.workspace.createFile(parent, name),
    updateFileContent: (id, content) => args.workspace.updateFileContent(id, content),
    saveFile: (path, content) => args.workspace.saveFile(path, content),
    selectInWorkflow: (file) => {
      getEditorSurface().openFile({
        path: file.path,
        filename: file.filename,
        content: file.content,
        extension: file.extension,
        version: file.version,
      });
      args.workflow.selectFile({ ...file, binder: "", readOnly: false });
    },
    pushEditorRoute: (filePath) =>
      args.router.push({ path: "/workflow", query: { tab: "editor", file: filePath } }),
    existingPaths: () => collectPaths(args.workspace.tree),
  };
}
