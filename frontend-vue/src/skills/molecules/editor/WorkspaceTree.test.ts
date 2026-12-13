// @vitest-environment jsdom
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { mount, flushPromises } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import WorkspaceTree from './WorkspaceTree.vue';
import { useWorkspaceStore, type FileNode } from '../../../stores/workspace';

function fileNode(path: string, name: string, parent?: FileNode): FileNode {
  const node: FileNode = { id: path, name, type: 'file', path, extension: 'md' };
  if (parent) (parent.children ??= []).push(node);
  return node;
}

function folderNode(path: string, name: string, parent?: FileNode): FileNode {
  const node: FileNode = { id: path, name, type: 'folder', path, children: [] };
  if (parent) (parent.children ??= []).push(node);
  return node;
}

beforeEach(() => {
  const storage = new Map<string, string>();
  vi.stubGlobal('localStorage', {
    getItem: (key: string) => storage.get(key) ?? null,
    setItem: (key: string, value: string) => storage.set(key, value),
    removeItem: (key: string) => storage.delete(key),
  });
  setActivePinia(createPinia());
});

afterEach(() => { vi.restoreAllMocks(); vi.unstubAllGlobals(); document.body.innerHTML = ''; });

it('filters files by the search query, keeping matching ancestors', async () => {
  const ws = useWorkspaceStore();
  const docs = folderNode('/Docs', 'Docs');
  fileNode('/Docs/Alpha.md', 'Alpha.md', docs);
  fileNode('/Docs/Beta.md', 'Beta.md', docs);
  ws.tree = [docs];
  ws.toggleFolder('/Docs');

  const wrapper = mount(WorkspaceTree, { attachTo: document.body });
  await flushPromises();
  expect(wrapper.text()).toContain('Alpha.md');
  expect(wrapper.text()).toContain('Beta.md');

  await wrapper.get('input[aria-label="Filter workspace files"]').setValue('alpha');
  await flushPromises();
  expect(wrapper.text()).toContain('Alpha.md');
  expect(wrapper.text()).not.toContain('Beta.md');
  wrapper.unmount();
});

it('persists folder expansion state to localStorage', () => {
  const ws = useWorkspaceStore();
  ws.toggleFolder('/Docs');
  const raw = localStorage.getItem('ucore-workspace-expanded');
  expect(raw).not.toBeNull();
  expect(JSON.parse(raw!)).toContain('/Docs');
});

it('shows the breadcrumb for the selected file', async () => {
  const ws = useWorkspaceStore();
  const docs = folderNode('/Docs', 'Docs');
  const note = fileNode('/Docs/Note.md', 'Note.md', docs);
  ws.tree = [docs];
  const nodes = new Set<string>(['/Docs']);
  const wrapper = mount(WorkspaceTree, { attachTo: document.body });
  ws.selectedId = note.id;
  await flushPromises();
  expect(wrapper.get('.workspace-tree__breadcrumb').text()).toContain('Docs');
  expect(wrapper.get('.workspace-tree__breadcrumb').text()).toContain('Note.md');
  expect(nodes.has('/Docs')).toBe(true);
  wrapper.unmount();
});

it('moves a dropped file to the workspace root', async () => {
  const ws = useWorkspaceStore();
  const moveNode = vi.spyOn(ws, 'moveNode').mockResolvedValue();
  const docs = folderNode('/Docs', 'Docs');
  fileNode('/Docs/Note.md', 'Note.md', docs);
  ws.tree = [docs];

  const wrapper = mount(WorkspaceTree, { attachTo: document.body });
  await flushPromises();
  const event = new Event('drop', { bubbles: true, cancelable: true }) as DragEvent;
  Object.defineProperty(event, 'dataTransfer', {
    value: { getData: (type: string) => (type === 'application/x-ucore-workspace-node' ? '/Docs/Note.md' : '') },
  });
  wrapper.get('.workspace-tree__list').element.dispatchEvent(event);
  await flushPromises();
  expect(moveNode).toHaveBeenCalledWith('/Docs/Note.md', '/');
  wrapper.unmount();
});

it('renders a 1,000-node tree in under 100ms (collapsed folders stay unmounted)', async () => {
  const ws = useWorkspaceStore();
  const roots: FileNode[] = [];
  for (let folder = 0; folder < 10; folder++) {
    const dir = folderNode(`/F${folder}`, `F${folder}`);
    for (let file = 0; file < 100; file++) fileNode(`/F${folder}/f${file}.md`, `f${file}.md`, dir);
    roots.push(dir);
  }
  ws.tree = roots; // 10 folders + 1,000 files; none expanded

  const start = performance.now();
  const wrapper = mount(WorkspaceTree, { attachTo: document.body });
  await flushPromises();
  const elapsed = performance.now() - start;

  expect(elapsed).toBeLessThan(100);
  expect(wrapper.findAll('.tree-node--file')).toHaveLength(0); // collapsed children mount nothing
  wrapper.unmount();
});
