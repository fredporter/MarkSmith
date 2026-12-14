// @vitest-environment jsdom
import { mount, flushPromises } from '@vue/test-utils';
import { createPinia } from 'pinia';
import { afterEach, expect, it, vi } from 'vitest';
import BinderConnections from './BinderConnections.vue';

afterEach(() => vi.unstubAllGlobals());

it('opens a linked note and shows only trusted Sheets web links for this binder', async () => {
  const url = 'https://docs.google.com/spreadsheets/d/abc/edit';
  const data = {
    sheets: [{title:'Tour',url}, {title:'Invalid',url:'https://example.org'}],
    contacts: [{id:'c',title:'Press',emails:['press@example.org'],phones:[]}],
    notes: [{id:'n',title:'Timing',path:'/Connections/profile/n.md'}],
  };
  vi.stubGlobal('fetch',vi.fn(async (path:string) => ({
    ok:true, json: async () => path.endsWith('/tour') ? data : {sheets:[],contacts:[],notes:[]},
  })));
  const wrapper = mount(BinderConnections,{props:{binder:'tour'}, global:{plugins:[createPinia()]}});
  await flushPromises();
  expect(wrapper.findAll('a').map(a=>a.attributes('href'))).toEqual([url]);
  expect(wrapper.text()).toContain('press@example.org');
  await wrapper.get('button').trigger('click');
  expect(wrapper.emitted('open-note')?.[0]).toEqual([{path:data.notes[0].path, filename:'Timing.md'}]);
  await wrapper.setProps({binder:'theatre'});
  await flushPromises();
  expect(wrapper.find('a').exists()).toBe(false);
  expect(wrapper.text()).not.toContain('press@example.org');
  wrapper.unmount();
});
