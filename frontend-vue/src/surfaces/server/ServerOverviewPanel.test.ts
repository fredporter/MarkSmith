// @vitest-environment jsdom
import { mount } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import ServerOverviewPanel from './ServerOverviewPanel.vue';
import { useSnackbarOpsStore } from '../../stores/snackbarOps';

vi.mock('vue-router', () => ({
  useRouter: () => ({ push: vi.fn(), back: vi.fn() }),
}));

function seedServices() {
  const srv = useSnackbarOpsStore();
  srv.services = [
    { name: 'MarkSmith', status: 'up', port: 8484, uptime: 10, type: 'system', description: '' },
    { name: 'Feedmachine', status: 'down', port: 0, uptime: 0, type: 'system', description: '' },
  ] as never;
  srv.healthPct = 50;
  srv.upCount = 1;
  srv.downCount = 1;
  return srv;
}

describe('ServerOverviewPanel (system status on Overview)', () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  it('offers restart only for unhealthy services and restarts them for real', async () => {
    const srv = seedServices();
    const fetchHealth = vi.spyOn(srv, 'fetchHealth').mockResolvedValue();
    const fetchUnified = vi.spyOn(srv, 'fetchUnifiedServices').mockResolvedValue();
    const restart = vi.spyOn(srv, 'restartService').mockResolvedValue(true);

    const wrapper = mount(ServerOverviewPanel, {
      global: { stubs: { RouterLink: true } },
    });

    const restartButton = wrapper.findAll('button').find((b) => b.text().includes('Restart 1 unhealthy'));
    expect(restartButton).toBeDefined();
    await restartButton!.trigger('click');

    expect(restart).toHaveBeenCalledWith('Feedmachine');
    expect(fetchHealth).toHaveBeenCalled();
    expect(fetchUnified).toHaveBeenCalled();
  });

  it('hides restart when every service is up', () => {
    const srv = useSnackbarOpsStore();
    srv.services = [
      { name: 'MarkSmith', status: 'up', port: 8484, uptime: 10, type: 'system', description: '' },
    ] as never;
    const wrapper = mount(ServerOverviewPanel, {
      global: { stubs: { RouterLink: true } },
    });
    expect(wrapper.findAll('button').some((b) => b.text().includes('Restart'))).toBe(false);
    expect(wrapper.text()).toContain('Refresh Health');
    expect(wrapper.find('.overview-links').exists()).toBe(false);
    expect(wrapper.text()).not.toContain('System Pages');
  });

  it('refreshes health through the store instead of a fake alert', async () => {
    const srv = seedServices();
    const fetchHealth = vi.spyOn(srv, 'fetchHealth').mockResolvedValue();
    const fetchUnified = vi.spyOn(srv, 'fetchUnifiedServices').mockResolvedValue();
    const wrapper = mount(ServerOverviewPanel, {
      global: { stubs: { RouterLink: true } },
    });
    const refresh = wrapper.findAll('button').find((b) => b.text().includes('Refresh Health'));
    expect(refresh).toBeDefined();
    await refresh!.trigger('click');
    expect(fetchHealth).toHaveBeenCalled();
    expect(fetchUnified).toHaveBeenCalled();
  });
});
