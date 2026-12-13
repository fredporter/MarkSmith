// @vitest-environment jsdom
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { mount, flushPromises } from '@vue/test-utils';
import WorkspaceTreeNode from './WorkspaceTreeNode.vue';
import type { FileNode } from '../../../stores/workspace';

const fileNode: FileNode = { id: '/Note.md', name: 'Note.md', type: 'file', path: '/Note.md', extension: 'md' };

beforeEach(() => {
  vi.useFakeTimers();
  document.body.innerHTML = '';
  const rect = { left: 10, bottom: 40, width: 100, right: 110, top: 20, height: 20, x: 10, y: 20, toJSON: () => ({}) };
  vi.spyOn(Element.prototype, 'getBoundingClientRect').mockReturnValue(rect as DOMRect);
});

afterEach(() => { vi.useRealTimers(); vi.restoreAllMocks(); });

it('emits open on double-click', async () => {
  const wrapper = mount(WorkspaceTreeNode, { props: { node: fileNode, depth: 0, selectedId: null, expandedIds: new Set<string>() }, attachTo: document.body });
  await wrapper.get('.tree-node--file').trigger('dblclick');
  expect(wrapper.emitted('open')).toEqual([[fileNode]]);
  wrapper.unmount();
});

it('opens the context menu on touch long-press', async () => {
  const wrapper = mount(WorkspaceTreeNode, { props: { node: fileNode, depth: 0, selectedId: null, expandedIds: new Set<string>() }, attachTo: document.body });
  const item = wrapper.get('.tree-node--file');
  await item.trigger('pointerdown', { pointerType: 'touch', clientX: 24, clientY: 36 });
  vi.advanceTimersByTime(600);
  await flushPromises();
  expect(document.body.querySelector('.tree-context-menu')).not.toBeNull();
  expect(document.body.textContent).toContain('Rename');
  wrapper.unmount();
});

it('opens the context menu from the keyboard ContextMenu key', async () => {
  const wrapper = mount(WorkspaceTreeNode, { props: { node: fileNode, depth: 0, selectedId: null, expandedIds: new Set<string>() }, attachTo: document.body });
  await wrapper.get('.tree-node--file').trigger('keydown', { key: 'ContextMenu' });
  await flushPromises();
  expect(document.body.querySelector('.tree-context-menu')).not.toBeNull();
  wrapper.unmount();
});

it('asks for confirmation before emitting delete', async () => {
  vi.spyOn(window, 'confirm').mockReturnValue(false);
  const wrapper = mount(WorkspaceTreeNode, { props: { node: fileNode, depth: 0, selectedId: null, expandedIds: new Set<string>() }, attachTo: document.body });
  await wrapper.get('.tree-node--file').trigger('contextmenu', { clientX: 10, clientY: 10 });
  await flushPromises();
  const danger = document.body.querySelector('.tree-context-menu__item--danger') as HTMLButtonElement;
  expect(danger).not.toBeNull();
  danger.click();
  await flushPromises();
  expect(window.confirm).toHaveBeenCalled();
  expect(wrapper.emitted('delete')).toBeUndefined();
  wrapper.unmount();
});
