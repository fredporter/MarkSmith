// @vitest-environment jsdom
import { flushPromises, mount } from '@vue/test-utils';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import ServerNetworkPanel from './ServerNetworkPanel.vue';

const report = {
  generated_at: '2026-12-27T01:00:00Z',
  this_device: 'everland',
  routing_policy: 'LAN-direct first at home; Tailscale fallback when away.',
  tailnet: { available: true, backend_state: 'Running', tailnet: 'x', serve: [] },
  summary: { online: 2, lan_direct: 1, tailscale_fallback: 1, unreachable: 0, sync_attention: 1 },
  devices: [
    {
      id: 'everland', label: 'everland', hardware: 'Dell PC',
      role: 'Linux host, always-on', space: 'wizard', mode: 'Developer Mode',
      user: 'wizard', hostname: 'linux', os: 'Linux Mint',
      lan_hosts: ['everland.local'], lan_ips: ['192.168.20.12'],
      serve_port: 8443, is_self: true, online: true, health: 'online',
      versions: { marksmith: '0.2.0-dev', python: '3.12' },
      config: { code_root: '/home/wizard/Code', canonical_venv: true },
      repos: [{ name: 'MarkSmith', branch: 'main', head: 'abc1234', version: '0.2.0-dev', dirty: 0, ahead: 1, behind: 0, sync: 'ahead' }],
      services: [{ name: 'MarkSmith backend', port: 8484, running: true, ms: 3, detail: 'HTTP 200' }],
      sync_debt: { repos: 1, dirty: 0, ahead: 1, behind: 0, diverged: [], attention: ['MarkSmith'] },
      route: { preferred: 'self', lan: { ok: true, host: 'this device' }, tailnet: { ok: true, host: 'everland.tailc7bdeb.ts.net', serve_url: 'https://everland.tailc7bdeb.ts.net:8443' } },
    },
    {
      id: 'wonderland', label: 'wonderland', hardware: 'MacBook',
      role: 'Workstation', space: 'fredporter', mode: 'User',
      is_self: false, online: true, health: 'degraded',
      note: 'Peer MarkSmith has no Network report yet.',
      repos: [], services: [], sync_debt: null, versions: {},
      route: { preferred: 'tailscale-fallback', lan: { ok: false, host: null, error: 'gaierror' }, tailnet: { ok: true, host: 'wonderland.tailc7bdeb.ts.net', ms: 40, serve_url: 'https://wonderland.tailc7bdeb.ts.net:8443' } },
    },
  ],
};

describe('ServerNetworkPanel', () => {
  beforeEach(() => {
    vi.stubGlobal('fetch', vi.fn(async () => ({
      ok: true, status: 200, json: async () => report,
    })));
  });

  it('shows devices, routing health, repos, services and sync debt', async () => {
    const wrapper = mount(ServerNetworkPanel, {
      global: { stubs: { RouterLink: { template: '<a><slot /></a>' } } },
    });
    await flushPromises();
    const text = wrapper.text();
    expect(text).toContain('everland');
    expect(text).toContain('LAN-direct first');
    expect(text).toContain('Tailscale fallback');
    expect(text).toContain('MarkSmith backend');
    expect(text).toContain('1 ahead');
    expect(text).toContain('Setup story for wonderland');
    expect(text).toContain('no Network report yet');
  });

  it('probes again with fresh=1 instead of serving cache', async () => {
    const wrapper = mount(ServerNetworkPanel, {
      global: { stubs: { RouterLink: { template: '<a><slot /></a>' } } },
    });
    await flushPromises();
    await wrapper.findAll('button')
      .find((b) => b.text().includes('Probe again'))!.trigger('click');
    await flushPromises();
    expect(vi.mocked(fetch).mock.calls.at(-1)?.[0])
      .toContain('/api/server/network?fresh=1');
  });
});
