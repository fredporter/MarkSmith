// @vitest-environment jsdom
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { mount, shallowMount, flushPromises } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import NotebookBinderPanel from './NotebookBinderPanel.vue';
import { useWorkflowStore } from '../../../stores/workflow';
vi.mock('../../../utils/diagramHydrator', () => ({ hydrateDiagrams: vi.fn() }));
const document = { filename: 'seeds.md', path: '/Binders/garden/docs/seeds.md' };
const content = '---\ntitle: Garden\ntags: [planting]\n---\n# Garden\n## Plan\n### Tasks\n<img src="x" onerror="alert(1)">\n\n[Seeds](docs/seeds.md)';
beforeEach(() => {
  setActivePinia(createPinia());
  const wf = useWorkflowStore();
  wf.binders = [{ id: 'garden', title: 'Garden' }];
  wf.showBinder('garden');
  vi.spyOn(wf, 'fetchBinders').mockResolvedValue();
  vi.stubGlobal('fetch', vi.fn(async (url: string) => new Response(JSON.stringify(url.includes('/dispatch/') ? { dispatches: [] } : { binder: { metadata: { id: 'garden', title: 'Garden', state: 'draft_brief' }, brief: content, draft: content, documents: [document], sources: [], requirements: [], decisions: [], evidence: [], editions: [] } }))));
});
afterEach(() => { vi.restoreAllMocks(); vi.unstubAllGlobals(); });

it('shares safe properties, contents and prose between Binder brief and draft', async () => {
  const wrapper = mount(NotebookBinderPanel);
  await flushPromises();
  expect(wrapper.find('.document-renderer').exists()).toBe(true);
  expect(wrapper.find('[aria-label="Document properties"]').text()).toContain('planting');
  // Open the Contents details to access the nav
  await wrapper.get('.reading-contents summary').trigger('click');
  expect(wrapper.find('[aria-label="Document contents"]').text()).toContain('Plan');
  expect(wrapper.find('img[onerror]').exists()).toBe(false);
  useWorkflowStore().binderStage = 'draft';
  await flushPromises();
  expect(wrapper.find('.document-renderer').exists()).toBe(true);
  expect(wrapper.find('img[onerror]').exists()).toBe(false);
  wrapper.unmount();
});

it('opens attached documents through the shared Editor and rejects unrelated links', async () => {
  const open = vi.spyOn(useWorkflowStore(), 'openVaultDocument').mockResolvedValue();
  const wrapper = mount(NotebookBinderPanel);
  await flushPromises();
  await wrapper.get('a[href="docs/seeds.md"]').trigger('click');
  await flushPromises();
  expect(open).toHaveBeenCalledWith(document.path, document.filename, 'garden');
  open.mockClear();
  await (wrapper.vm as any).openBinderLink('../../other/private.md');
  expect(open).not.toHaveBeenCalled();
  expect(wrapper.text()).toContain('not attached to the selected Mission');
  wrapper.unmount();
});

const acceptedEdition = {
  edition: 1,
  file_name: 'edition_1.md',
  reviewer_notes: 'Approved for publishing.',
  sha256: 'a'.repeat(64),
  sources_count: 1,
  created_at: '2026-12-11T00:00:00Z',
};

const publishBinder = {
  metadata: { id: 'garden', title: 'Garden', state: 'accepted' },
  brief: '# Garden',
  draft: '# Garden',
  draft_sha256: 'base-hash',
  documents: [document],
  sources: [],
  requirements: [],
  decisions: [],
  evidence: [],
  editions: [acceptedEdition],
};

function stubPublishFetch(previewBody: unknown, previewOk = true, receipt?: unknown) {
  return vi.fn(async (url: string, init?: RequestInit) => {
    const target = String(url);
    if (target.includes('/publish')) {
      const body = JSON.parse(String(init?.body ?? '{}'));
      if (body.preview) {
        return new Response(JSON.stringify(previewBody), { status: previewOk ? 200 : 400 });
      }
      return new Response(JSON.stringify(receipt ?? { published: true, receipt: {} }), { status: receipt ? 200 : 400 });
    }
    if (target.includes('/dispatch/')) return new Response(JSON.stringify({ dispatches: [] }));
    return new Response(JSON.stringify({ binder: publishBinder }));
  });
}

async function mountPublishStage() {
  const store = useWorkflowStore();
  store.binderStage = 'publish';
  const wrapper = mount(NotebookBinderPanel);
  await flushPromises();
  return wrapper;
}

it('reviews edition links with all four status labels', async () => {
  const links = [
    { target: '#Overview', label: 'Overview link', status: 'heading_found' },
    { target: '#Missing Section', label: 'Missing link', status: 'missing_heading' },
    { target: '#Duplicate', label: 'Duplicate link', status: 'ambiguous_heading' },
    { target: 'folder/private.md#Secret', label: 'Outside link', status: 'outside_edition' },
  ];
  const fetchMock = stubPublishFetch({ preview: { edition: 1, links } });
  vi.stubGlobal('fetch', fetchMock);
  const wrapper = await mountPublishStage();

  const review = wrapper.findAll('button').find(button => button.text().includes('Review links'));
  expect(review).toBeDefined();
  await review!.trigger('click');
  await flushPromises();

  expect(wrapper.text()).toContain('Link manifest preview');
  expect(wrapper.text()).toContain('4 links');
  expect(wrapper.text()).toContain('Heading found in source');
  expect(wrapper.text()).toContain('Heading missing');
  expect(wrapper.text()).toContain('More than one matching heading');
  expect(wrapper.text()).toContain('Outside this edition');
  expect(wrapper.text()).toContain('Overview link');
  const publishCall = fetchMock.mock.calls.find(([, init]) => String(init?.body ?? '').includes('"preview":true'));
  expect(publishCall).toBeDefined();
  wrapper.unmount();
});

it('shows the server error when edition link review fails', async () => {
  vi.stubGlobal('fetch', stubPublishFetch({ error: 'Accepted edition not found.' }, false));
  const wrapper = await mountPublishStage();

  const review = wrapper.findAll('button').find(button => button.text().includes('Review links'));
  expect(review).toBeDefined();
  await review!.trigger('click');
  await flushPromises();

  expect(wrapper.text()).toContain('Accepted edition not found.');
  expect(wrapper.find('.edition-link-preview').exists()).toBe(false);
  wrapper.unmount();
});

it('renders the publication receipt after exporting to Public', async () => {
  const receipt = {
    binder_id: 'garden',
    edition: 1,
    target: 'local_static',
    published_at: '2026-12-11T00:00:00Z',
    output_path: '/tmp/Public/editions/garden/edition-1/index.html',
  };
  const fetchMock = stubPublishFetch({ preview: { edition: 1, links: [] } }, true, { published: true, receipt });
  vi.stubGlobal('fetch', fetchMock);
  const wrapper = await mountPublishStage();

  const exportButton = wrapper.findAll('button').find(button => button.text().includes('Export to Public'));
  expect(exportButton).toBeDefined();
  await exportButton!.trigger('click');
  await flushPromises();

  expect(wrapper.text()).toContain('Publication receipt');
  expect(wrapper.text()).toContain('local_static');
  expect(wrapper.text()).toContain('/tmp/Public/editions/garden/edition-1/index.html');
  expect(wrapper.text()).toContain('Edition 1 exported to the local Public editions folder.');
  const publishCall = fetchMock.mock.calls.find(([, init]) => String(init?.body ?? '').includes('"target":"local_static"'));
  expect(publishCall).toBeDefined();
  wrapper.unmount();
});

it('opens the selected binder draft in the shared Editor with its conflict hash', async () => {
  setActivePinia(createPinia());
  const store = useWorkflowStore();
  store.binders = [{ id: 'project', title: 'Project' }];
  store.activeBinderId = 'project';
  vi.spyOn(store, 'fetchBinders').mockResolvedValue();
  vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify({ binder: {
    metadata: { title: 'Project', state: 'draft_brief' }, brief: '# Brief', draft: '# Draft', draft_sha256: 'base-hash',
    requirements: [], sources: [], plan: [], evidence: [], decisions: [], editions: [],
  }, dispatches: [], items: [], catalog: [] }))));
  const wrapper = shallowMount(NotebookBinderPanel, { global: { stubs: { teleport: true } } });
  await flushPromises();
  const open = wrapper.findAll('button').find(button => button.text() === 'Open draft in Editor');
  expect(open).toBeDefined();
  await open!.trigger('click');
  expect(store.activeTab).toBe('editor');
  expect(store.binderDocument?.binderId).toBe('project');
  expect(store.binderDocument?.baseHash).toBe('base-hash');
  expect(store.selectedFile?.content).toBe('# Draft');
  store.binderCreateRequested = true;
  await flushPromises();
  expect(wrapper.find('.modal-backdrop').exists()).toBe(true);
  expect(store.binderCreateRequested).toBe(false);
  wrapper.unmount();
});
