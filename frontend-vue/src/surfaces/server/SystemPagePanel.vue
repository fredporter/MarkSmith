<template>
  <SystemPageRecipeView :recipe="systemPageRecipe" @action="handleAction" />
</template>

<script setup lang="ts">
import { computed } from 'vue';
import SystemPageRecipeView from '../../recipes/components/SystemPageRecipeView.vue';
import type { SystemPageRecipe } from '../../recipes/recipes';
import { useToast } from '../../composables/useToast';
import { useSnackbarOpsStore } from '../../stores/snackbarOps';

const props = defineProps<{
  srv: ReturnType<typeof useSnackbarOpsStore>
}>();

const srv = props.srv;
const { toast } = useToast();

const systemPageRecipe = computed<SystemPageRecipe>(() => {
  const healthPct = srv.healthPct;
  const upCount = srv.upCount;
  const downCount = srv.downCount;
  const degradedCount = srv.degradedCount;
  const totalServices = srv.services.length;

  // Determine health code based on health percentage
  let code = 'S100';
  let heading = 'System Healthy';
  let summary = 'All services are operating normally.';

  if (healthPct < 50) {
    code = 'S500';
    heading = 'System Critical';
    summary = 'Multiple services are down or degraded. Immediate attention required.';
  } else if (healthPct < 80) {
    code = 'S300';
    heading = 'System Degraded';
    summary = 'Some services are experiencing issues. Investigation recommended.';
  } else if (healthPct < 100) {
    code = 'S101';
    heading = 'System Partially Healthy';
    summary = 'Most services operational with minor issues.';
  }

  const unhealthy = srv.services.filter((service) => service.status !== 'up');
  const actions: SystemPageRecipe['actions'] = [
    { label: 'Refresh Health', variant: 'primary', action: 'refresh' },
  ];
  if (unhealthy.length) {
    actions.push({
      label: `Restart ${unhealthy.length} unhealthy service${unhealthy.length === 1 ? '' : 's'}`,
      variant: 'danger',
      action: 'restart-unhealthy',
    });
  }

  return {
    id: 'server-system-page',
    recipe: 'system-page',
    paradigm: 'usx',
    version: 1,
    title: 'Server System Status',
    description: 'Real-time system health and service status overview',
    code,
    icon: 'health_and_safety',
    heading,
    summary,
    facts: [
      { label: 'Health Score', value: `${healthPct}%` },
      { label: 'Services Online', value: `${upCount} of ${totalServices}` },
      { label: 'Services Degraded', value: degradedCount.toString() },
      { label: 'Services Offline', value: downCount.toString() },
      { label: 'Last Check', value: new Date().toLocaleString() },
    ],
    steps: [
      'Review service statuses in the Services tab',
      'Check logs for error details in the Logs tab',
      'Restart degraded services if needed',
      'Verify Ollama and uCore processes are running',
    ],
    suggestions: [
      { label: 'View Services', to: '/server?tab=services' },
      { label: 'View Logs', to: '/server?tab=logs' },
      { label: 'Open Dashboard', to: '/server?tab=dashboard' },
    ],
    actions,
    footnote: 'System health is polled every 15 seconds. Data reflects last successful probe.',
  };
});

async function handleAction(action: string) {
  if (action === 'refresh') {
    await Promise.all([srv.fetchHealth(), srv.fetchUnifiedServices()]);
    toast('Health refreshed.', 'info');
    return;
  }
  if (action === 'restart-unhealthy') {
    const unhealthy = srv.services.filter((service) => service.status !== 'up');
    if (!unhealthy.length) {
      toast('Every service is already up; nothing was restarted.', 'info');
      return;
    }
    const restarted: string[] = [];
    const failed: string[] = [];
    for (const service of unhealthy) {
      const ok = await srv.restartService(service.name);
      (ok ? restarted : failed).push(service.name);
    }
    await Promise.all([srv.fetchHealth(), srv.fetchUnifiedServices()]);
    if (failed.length) {
      toast(`Restart failed for ${failed.join(', ')}.`, 'error');
    } else {
      toast(`Restarted ${restarted.join(', ')}.`, 'success');
    }
  }
}
</script>
