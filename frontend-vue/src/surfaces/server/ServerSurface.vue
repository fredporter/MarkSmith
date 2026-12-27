<template>
  <div class="surface" :class="{'surface--tab-nav-vertical':shell.tabOrientation==='vertical'}">
    <SurfaceTabNav :model-value="tab" :tabs="tabs" :orientation="shell.tabOrientation" @update:model-value="router.replace({query:{tab:$event}})" @toggle-orientation="shell.toggleTabOrientation()" />
    <div class="surface__content">
      <ServerOverviewPanel v-if="tab==='overview'" />
      <ServerNetworkPanel v-else-if="tab==='network'" />
      <ServerServicesPanel v-else-if="tab==='services'" />
      <ServerLogsPanel v-else-if="tab==='logs'" />
      <ServerSystemPagesPanel v-else-if="tab==='pages'" />
    </div>
  </div>
</template>
<script setup lang="ts">
import { computed, onMounted, onBeforeUnmount } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { useShellStore } from '../../stores/shell';
import { useSnackbarOpsStore } from '../../stores/snackbarOps';
import SurfaceTabNav from '../../skills/molecules/SurfaceTabNav.vue';
import ServerOverviewPanel from './ServerOverviewPanel.vue';
import ServerNetworkPanel from './ServerNetworkPanel.vue';
import ServerServicesPanel from './ServerServicesPanel.vue';
import ServerLogsPanel from './ServerLogsPanel.vue';
import ServerSystemPagesPanel from './ServerSystemPagesPanel.vue';
const shell=useShellStore(), srv=useSnackbarOpsStore(),route=useRoute(),router=useRouter();
const tabs=[{id:'overview',label:'Overview',icon:'dns'},{id:'network',label:'Network',icon:'hub'},{id:'services',label:'Services',icon:'settings_applications'},{id:'logs',label:'Logs',icon:'receipt_long'},{id:'pages',label:'System Pages',icon:'dashboard'}];
// Legacy tab=dashboard and tab=system land on Overview; unknown tabs too.
const tab=computed(()=>tabs.some(t=>t.id===route.query.tab)?String(route.query.tab):'overview');
onMounted(()=>{void srv.fetchHealth();void srv.fetchUnifiedServices();void srv.fetchLogs();srv.startHealthPolling(15000);});
onBeforeUnmount(()=>srv.stopHealthPolling());
</script>
