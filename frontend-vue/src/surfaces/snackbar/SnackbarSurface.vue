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
              <p>Connections, schedules and local exchange — every tool below, in one place.</p>
            </div>
          </div>
        </header>

        <nav class="snackbar-dashboard__nav" aria-label="Snackbar sections">
          <RouterLink v-for="link in navCards" :key="link.to" class="snackbar-nav-card" :to="link.to">
            <span class="snackbar-nav-card__icon" aria-hidden="true"><UIcon :name="link.icon" /></span>
            <span class="snackbar-nav-card__label">{{ link.label }}</span>
            <UIcon name="arrow_forward" class="snackbar-nav-card__arrow" aria-hidden="true" />
          </RouterLink>
        </nav>

        <div class="snackbar-dashboard__grid">
          <CronovaSupervisor compact class="snackbar-dashboard__cronova" />
          <SnackbarSyncPanel class="snackbar-dashboard__sync" />
          <SnackbarMenu />
          <SnackbarKanbanPanel />
          <CloudOfficeHandoff />
          <MacFileMonitor />
          <ThunderbirdIntake />
          <StandardHandoffIntake />
        </div>
      </template>
      <ClipboardPanel v-else-if="tab==='clipboard'" :quick="route.query.quick === '1'" />
      <SnackbarInstall v-else-if="tab==='install'" />
      <FeedsPanel v-else-if="tab==='feeds'" />
      <template v-else-if="tab==='lists'">
        <RouterLink class="usx-btn" to="/workflow?tab=tasks">Open Lists</RouterLink>
      </template>
      <SnackbarContactsPanel v-else-if="tab==='contacts'" />
      <SnackbarSnacksPanel v-else-if="tab==='snacks'" />
      <SnackbarAppsPanel v-else-if="tab==='apps'" />
      <SnackbarRoutinesPanel v-else-if="tab==='automation'" />
      <SnackbarLogsPanel v-else-if="tab==='logs'" />
      <SnackbarInboxPanel v-else-if="tab==='inbox'" />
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
import ClipboardPanel from './panels/ClipboardPanel.vue';
import SnackbarInstall from './panels/SnackbarInstall.vue';
import ThunderbirdIntake from "./panels/ThunderbirdIntake.vue";
import StandardHandoffIntake from "./panels/StandardHandoffIntake.vue";
import MacFileMonitor from "./panels/MacFileMonitor.vue";
import CloudOfficeHandoff from "./panels/CloudOfficeHandoff.vue";
import SnackbarMenu from './panels/SnackbarMenu.vue';
import SnackbarKanbanPanel from './panels/SnackbarKanbanPanel.vue';
import SnackbarSyncPanel from '../../skills/molecules/SnackbarSyncPanel.vue';
import FeedsPanel from '../workflow/panels/FeedsPanel.vue';
import SnackbarContactsPanel from './panels/SnackbarContactsPanel.vue';
import SnackbarSnacksPanel from './panels/SnackbarSnacksPanel.vue';
import SnackbarAppsPanel from './panels/SnackbarAppsPanel.vue';
import SnackbarRoutinesPanel from './panels/SnackbarRoutinesPanel.vue';
import SnackbarLogsPanel from './panels/SnackbarLogsPanel.vue';
import SnackbarInboxPanel from './panels/SnackbarInboxPanel.vue';
import CronovaSupervisor from './panels/CronovaSupervisor.vue';
const shell=useShellStore(),srv=useSnackbarOpsStore(),route=useRoute(),router=useRouter();
const tabs = [
  { id: 'dashboard', label: 'Snackbar', icon: 'storefront' },
  { id: 'lists', label: 'Lists', icon: 'list_alt' },
  { id: 'contacts', label: 'Contacts', icon: 'contacts' },
  { id: 'feeds', label: 'Feeds', icon: 'rss_feed' },
  { id: 'clipboard', label: 'Clipboard', icon: 'content_paste' },
  { id: 'snacks', label: 'Snacks', icon: 'restaurant_menu' },
  { id: 'apps', label: 'Applications', icon: 'apps' },
  { id: 'automation', label: 'Routines', icon: 'auto_mode' },
  { id: 'install', label: 'Install', icon: 'install_desktop' },
  { id: 'inbox', label: 'Inbox', icon: 'inbox' },
];
const navCards=[
  { label:'Lists', icon:'list_alt', to:'/snackbar?tab=lists' },
  { label:'Contacts', icon:'contacts', to:'/snackbar?tab=contacts' },
  { label:'Feeds', icon:'rss_feed', to:'/snackbar?tab=feeds' },
  { label:'Clipboard', icon:'content_paste', to:'/snackbar?tab=clipboard' },
  { label:'Snacks', icon:'restaurant_menu', to:'/snackbar?tab=snacks' },
  { label:'Applications', icon:'apps', to:'/snackbar?tab=apps' },
  { label:'Routines', icon:'auto_mode', to:'/snackbar?tab=automation' },
  { label:'Inbox', icon:'inbox', to:'/snackbar?tab=inbox' },
  { label:'Install', icon:'install_desktop', to:'/snackbar?tab=install' },
];
const tab=computed(()=>tabs.some(t=>t.id===route.query.tab)?String(route.query.tab):route.query.tab==='logs'?'logs':'dashboard');
watch(()=>route.query.tab,value=>{if(['tasks','contacts','notes'].includes(String(value)))void router.replace({path:'/vault',query:{...route.query,tab:undefined,collection:String(value)}});if(value==='services')void router.replace('/server?tab=services');if(value==='skills'||value==='ai')void router.replace({path:'/workflow',query:{...route.query,tab:String(value)}});if(value==='extensions')void router.replace('/snackbar?tab=snacks');},{immediate:true});
watch(tab,value=>{if(value==='snacks')void srv.fetchExecutables();if(value==='logs')void srv.fetchLogs();},{immediate:true});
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

.snackbar-dashboard__nav {
  display:grid; gap:var(--usx-spacing-sm); margin-bottom:var(--usx-spacing-md);
  grid-template-columns:repeat(auto-fill,minmax(min(100%,10rem),1fr));
}
.snackbar-nav-card {
  display:flex; align-items:center; gap:var(--usx-spacing-sm);
  min-height:var(--usx-touch-min); padding:var(--usx-spacing-sm) var(--usx-spacing-md);
  border-radius:var(--usx-radius-md); text-decoration:none;
  background:var(--usx-color-surface-variant); color:var(--usx-color-on-surface);
  border:var(--usx-border-width) solid var(--usx-color-border);
  transition:background var(--usx-transition-base),border-color var(--usx-transition-base);
}
.snackbar-nav-card:hover { background:var(--usx-color-surface-hover); border-color:var(--usx-color-primary); }
.snackbar-nav-card:focus-visible { outline:2px solid var(--usx-color-primary); outline-offset:2px; }
.snackbar-nav-card__icon { display:flex; color:var(--usx-color-primary); flex:0 0 auto; }
.snackbar-nav-card__label { font-weight:var(--usx-font-weight-semibold); font-size:var(--usx-font-size-sm); overflow-wrap:anywhere; }
.snackbar-nav-card__arrow { margin-inline-start:auto; color:var(--usx-color-on-surface-muted); flex:0 0 auto; }

/* Panels become cards in a fluid matrix: 1 col on narrow, more as width allows.
   Cards size to their content (no height:100% stretch) so short panels like
   Cronova stay compact instead of sitting empty beside taller neighbours. */
.snackbar-dashboard__grid {
  display:grid; gap:var(--usx-spacing-md); align-items:start;
  grid-template-columns:repeat(auto-fill,minmax(min(100%,20rem),1fr));
}
.snackbar-dashboard__grid > * { min-width:0; }
/* Sync panel spans a full row so its connection cards can actually spread
   across the row (four across on a wide shell, wrapping as space shrinks). */
.snackbar-dashboard__grid .snackbar-dashboard__sync { grid-column:1 / -1; }
.snackbar-dashboard__grid :deep(.supervisor),
.snackbar-dashboard__grid :deep(.sync-panel),
.snackbar-dashboard__grid :deep(details),
.snackbar-dashboard__grid :deep(.surface__panel) {
  box-sizing:border-box; margin:0; overflow:hidden;
  padding:var(--usx-card-padding);
  background:var(--usx-color-surface-variant);
  border:var(--usx-border-width) solid var(--usx-color-border);
  border-radius:var(--usx-radius-lg);
}
.snackbar-dashboard__grid :deep(.supervisor) { padding:var(--usx-spacing-md); }
.snackbar-dashboard__grid :deep(h3) { font-size:var(--usx-font-size-lg); margin:0; overflow-wrap:anywhere; }
.snackbar-dashboard__grid :deep(summary) {
  cursor:pointer; font-weight:var(--usx-font-weight-semibold);
  font-size:var(--usx-font-size-base); min-height:var(--usx-touch-min);
  display:flex; align-items:center;
}
.snackbar-dashboard__grid :deep(p) { overflow-wrap:anywhere; }
.snackbar-dashboard__grid :deep(.usx-btn) { max-width:100%; }
.snackbar-dashboard__grid :deep(input:not([type="checkbox"]):not([type="radio"])) {
  max-width:100%; box-sizing:border-box; width:100%;
}
@media (max-width:480px) {
  .snackbar-dashboard__grid { grid-template-columns:minmax(0,1fr); }
}
</style>
