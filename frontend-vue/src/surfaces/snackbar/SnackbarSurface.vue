<template>
  <div class="surface" :class="{'surface--tab-nav-vertical':shell.tabOrientation==='vertical'}">
    <SurfaceTabNav :model-value="tab" :tabs="tabs" :orientation="shell.tabOrientation" @update:model-value="router.replace({query:{tab:$event}})" @toggle-orientation="shell.toggleTabOrientation()" />
    <div class="surface__content snackbar-content">
      <template v-if="tab==='dashboard'">
        <header class="snackbar-dashboard__header">
          <div class="snackbar-dashboard__title">
            <span class="snackbar-dashboard__avatar" aria-hidden="true"><UIcon name="storefront" /></span>
            <div>
              <h2>Snackbar</h2>
              <p>Device sync, Snacks and Routines — status at a glance.</p>
            </div>
          </div>
        </header>

        <SnackbarStatusPanel />
        <SnackbarSyncPanel class="snackbar-dashboard__sync" />
      </template>
      <SnackbarDevicePanel v-else-if="tab==='device'" />
      <template v-else-if="tab==='snacks'"><SnackbarDeviceSkillsPanel /><SnackbarSnacksPanel /></template>
      <SnackbarSecretStorePanel v-else-if="tab==='secrets'" />
      <SnackbarRoutinesPanel v-else-if="tab==='automation'" />
      <SnackbarLogsPanel v-else-if="tab==='logs'" />
    </div>
  </div>
</template>
<script setup lang="ts">
import { computed, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { useShellStore } from '../../stores/shell';
import { useSnackbarOpsStore } from '../../stores/snackbarOps';
import UIcon from '../../skills/atoms/UIcon.vue';
import SurfaceTabNav from '../../skills/molecules/SurfaceTabNav.vue';
import SnackbarDevicePanel from './panels/SnackbarDevicePanel.vue';
import SnackbarSnacksPanel from './panels/SnackbarSnacksPanel.vue';
import SnackbarDeviceSkillsPanel from './panels/SnackbarDeviceSkillsPanel.vue';
import SnackbarSyncPanel from '../../skills/molecules/SnackbarSyncPanel.vue';
import SnackbarRoutinesPanel from './panels/SnackbarRoutinesPanel.vue';
import SnackbarSecretStorePanel from './panels/SnackbarSecretStorePanel.vue';
import SnackbarLogsPanel from './panels/SnackbarLogsPanel.vue';
import SnackbarStatusPanel from './panels/SnackbarStatusPanel.vue';
const shell=useShellStore(),srv=useSnackbarOpsStore(),route=useRoute(),router=useRouter();
const tabs = [
  { id: 'dashboard', label: 'Snackbar', icon: 'storefront' },
  { id: 'device', label: 'Device', icon: 'devices' },
  { id: 'snacks', label: 'Snacks', icon: 'cookie' },
  { id: 'secrets', label: 'Secrets', icon: 'key' },
  { id: 'automation', label: 'Routines', icon: 'auto_mode' },
  { id: 'logs', label: 'Logs', icon: 'receipt_long' },
];
const tab=computed(()=>tabs.some(t=>t.id===route.query.tab)?String(route.query.tab):'dashboard');
watch(()=>route.query.tab,value=>{if(['tasks','notes'].includes(String(value)))void router.replace({path:'/vault',query:{...route.query,tab:undefined,collection:String(value)}});if(['lists','contacts','clipboard','apps','install','inbox'].includes(String(value)))void router.replace({path:'/snackbar',query:{...route.query,tab:'device',section:String(value)}});if(value==='services')void router.replace('/server?tab=services');if(value==='skills')void router.replace({path:'/snackbar',query:{...route.query,tab:'snacks'}});if(value==='ai')void router.replace({path:'/workflow',query:{...route.query,tab:String(value)}});if(value==='extensions')void router.replace('/snackmachine?tab=skills');if(value==='feeds')void router.replace('/feeds');},{immediate:true});
watch(tab,value=>{if(value==='logs')void srv.fetchLogs();},{immediate:true});
</script>
<style scoped>
.snackbar-content { padding:var(--usx-spacing-md); }
h2 { font-size:var(--usx-font-size-xl); margin:0; }

/* Dashboard — USX card-matrix pattern (USX-STYLE-SPEC: browsing/opening a surface) */
.snackbar-dashboard__header { margin-bottom: var(--usx-spacing-md); }
.snackbar-dashboard__title { display:flex; align-items:center; gap:var(--usx-spacing-md); min-width:0; }
.snackbar-dashboard__title p { margin:var(--usx-spacing-xs) 0 0; color:var(--usx-color-on-surface-muted); font-size:var(--usx-font-size-sm); }
.snackbar-dashboard__avatar {
  flex:0 0 auto; width:2.75rem; height:2.75rem; border-radius:var(--usx-radius-lg);
  display:flex; align-items:center; justify-content:center;
  background:var(--usx-color-surface-variant); color:var(--usx-color-primary);
  border:var(--usx-border-width) solid var(--usx-color-border);
}

.snackbar-dashboard__sync {
  box-sizing:border-box; margin:var(--usx-spacing-md) 0 0; overflow:hidden;
  padding:var(--usx-card-padding);
  background:var(--usx-color-surface-variant);
  border:var(--usx-border-width) solid var(--usx-color-border);
  border-radius:var(--usx-radius-lg);
}
</style>
