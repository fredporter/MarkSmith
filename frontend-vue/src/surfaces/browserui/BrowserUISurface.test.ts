// @vitest-environment jsdom
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { shallowMount, flushPromises } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import BrowserUISurface from './BrowserUISurface.vue';
import { startResearch, listResearchJobs, addBinder } from './ApiBridge';
import { useWorkflowStore } from '../../stores/workflow';
import { ucoreApi } from '../../api/client';

vi.mock('vue-router', () => ({
  useRoute: () => ({ query: {} }),
  useRouter: () => ({ replace: vi.fn(), push: vi.fn() }),
}));
vi.mock('./ApiBridge', () => ({
  startResearch: vi.fn(async () => ({ job_id: 'job-1' })),
  listResearchJobs: vi.fn(async () => []),
  addBinder: vi.fn(), fetchScrape: vi.fn(), searchResearch: vi.fn(),
  searchGrounded: vi.fn(), getActiveSafariTab: vi.fn(), exportToAppleNotes: vi.fn(),
}));
vi.mock('../../stores/chat', () => ({ useChatStore: () => ({ sendMessage: vi.fn() }) }));

beforeEach(() => {
  setActivePinia(createPinia());
  localStorage.clear();
  vi.clearAllMocks();
  vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify({ documents: [], items: [], gaps: [] }))));
});
afterEach(() => { vi.restoreAllMocks(); vi.unstubAllGlobals(); });

it('loads only the selected Binder jobs and keeps new jobs in that context', async () => {
  const wrapper = shallowMount(BrowserUISurface, { props: { embedded: true, queueOnly: true, binderId: 'garden' } });
  await flushPromises();
  expect(listResearchJobs).toHaveBeenCalledWith(undefined, 'garden', undefined);
  wrapper.findComponent({ name: 'ResearchDashboard' }).vm.$emit('startResearch', { url: 'https://example.com', binder: 'other' });
  await flushPromises();
  expect(startResearch).toHaveBeenCalledWith('https://example.com', 'garden', [], 'full', undefined);
  wrapper.unmount();
});

it('keeps the cross-workspace Queue unfiltered', async () => {
  const wrapper = shallowMount(BrowserUISurface, { props: { embedded: true, queueOnly: true } });
  await flushPromises();
  expect(listResearchJobs).toHaveBeenCalledWith(undefined, undefined, undefined);
  wrapper.unmount();
});


it('passes an empty binder for mission-tagged research so the mission binder resolves server-side', async () => {
  const MISSION = 'b03bbc72-3588-413c-a398-4d2da1efaa2c';
  const wrapper = shallowMount(BrowserUISurface, { props: { embedded: true, queueOnly: true, missionId: MISSION } });
  await flushPromises();
  expect(listResearchJobs).toHaveBeenCalledWith(undefined, undefined, MISSION);
  wrapper.findComponent({ name: 'ResearchDashboard' }).vm.$emit('startResearch', { url: 'https://example.com', binder: 'other' });
  await flushPromises();
  // binderId wins over payload; with no binderId the payload binder is left
  // empty (not the literal "research") so mission resolution is not pre-empted.
  expect(startResearch).toHaveBeenCalledWith('https://example.com', '', [], 'full', MISSION);
  wrapper.unmount();
});
it('saves into the selected Binder without creating another Binder', async () => {
  vi.spyOn(useWorkflowStore(), 'openVaultDocument').mockResolvedValue();
  const imported = vi.spyOn(ucoreApi.userWorkflow, 'importMarkdown').mockResolvedValue({ ok: true, status: 200, data: { path: '/notes/research.md' } });
  const wrapper = shallowMount(BrowserUISurface, { props: { embedded: true, binderId: 'garden' } });
  await flushPromises();
  await (wrapper.vm as any).saveToBinder({ title: 'Seeds', content: 'Plant in spring', tags: ['#garden'] });
  expect(imported).toHaveBeenCalledWith(expect.objectContaining({ binder: 'garden', require_existing_binder: true, content: 'Plant in spring' }));
  expect(addBinder).not.toHaveBeenCalled();
  wrapper.unmount();
});

it('opens the Bangle confirm for a card and closes it on cancel', async () => {
  const wrapper = shallowMount(BrowserUISurface, { props: { embedded: true } });
  await flushPromises();
  const vm = wrapper.vm as any;
  expect(wrapper.findComponent({ name: 'WebScraperModal' }).exists()).toBe(false);

  vm.openBangleConfirm({ id: 'c1', title: 'Story', description: 'Desc', url: 'https://example.com/story', tags: ['#research'] });
  await wrapper.vm.$nextTick();

  const modal = wrapper.findComponent({ name: 'WebScraperModal' });
  expect(modal.exists()).toBe(true);
  expect(modal.props()).toMatchObject({
    card: { title: 'Story', description: 'Desc', url: 'https://example.com/story', tags: ['#research'] },
    visible: true,
  });

  // Cards without a URL cannot be scraped into Bangle.
  vm.openBangleConfirm({ id: 'c2', title: 'Local note', description: '', tags: [] });
  await wrapper.vm.$nextTick();
  expect(wrapper.findComponent({ name: 'WebScraperModal' }).props('visible')).toBe(true);

  await modal.vm.$emit('cancel');
  await wrapper.vm.$nextTick();
  expect(wrapper.findComponent({ name: 'WebScraperModal' }).exists()).toBe(false);
  wrapper.unmount();
});

it('closes the confirm and surfaces a notice when the modal reports opened', async () => {
  const wrapper = shallowMount(BrowserUISurface, { props: { embedded: true } });
  await flushPromises();
  const vm = wrapper.vm as any;
  vm.openBangleConfirm({ id: 'c1', title: 'Story', description: 'Desc', url: 'https://example.com/story', tags: [] });
  await wrapper.vm.$nextTick();

  await wrapper.findComponent({ name: 'WebScraperModal' }).vm.$emit('opened', { filename: 'story.md', scrapeFailed: false });
  await wrapper.vm.$nextTick();

  expect(wrapper.findComponent({ name: 'WebScraperModal' }).exists()).toBe(false);
  expect(vm.researchNotice).toBe('Research document opened in Bangle.');
  wrapper.unmount();
});
