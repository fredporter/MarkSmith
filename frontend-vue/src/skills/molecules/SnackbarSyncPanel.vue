<template>
  <section class="sync-panel" aria-label="Snackbar sync">
    <header class="sync-panel__header">
      <div class="sync-panel__heading">
        <span class="sync-panel__icon" aria-hidden="true"><UIcon name="sync" /></span>
        <div>
          <h3>Snackbar sync</h3>
          <p>One coordinator for app connections and local exchange.</p>
        </div>
      </div>
      <div class="sync-panel__actions">
        <button class="usx-btn" @click="router.push('/system?tab=connections')"><UIcon name="apps" />Manage feeds</button>
        <button class="usx-btn" :disabled="busy" @click="load"><UIcon name="refresh" />Refresh</button>
      </div>
    </header>
    <UBadge v-if="conflictsTotal" type="warning" pill size="sm" class="sync-panel__alert">Changes need review: {{ conflictsTotal }}</UBadge>
    <p v-if="error" role="alert" class="sync-panel__error">{{ error }}</p>
    <p v-if="!connections.length" class="sync-panel__empty">No app connections configured. Local tasks and notes remain available.</p>
    <div v-else class="sync-panel__cards">
      <article v-for="item in connections" :key="item.id" class="sync-card">
        <div class="sync-card__top">
          <strong class="sync-card__title">{{ item.health.account || (item.provider==='apple'?'Local Mac apps':'Google Apps connector') }}</strong>
          <UBadge pill size="sm" :type="stateType(item)">{{ stateLabel(item) }}</UBadge>
        </div>
        <small class="sync-card__meta">{{ cadenceLabel(item) }}</small>
        <small v-if="item.health.error" class="sync-card__error">{{ item.health.error }}</small>
        <small v-if="planText(item)">{{ planText(item) }}</small>
        <small v-if="item.health.last_success">Last successful sync {{ new Date(item.health.last_success).toLocaleString() }} · {{ item.health.pulled || 0 }} new · {{ item.health.updated || 0 }} updated · {{ item.health.pushed || 0 }} pushed</small>
        <small v-if="item.health.conflicts"><UBadge type="warning" size="sm">{{ item.health.conflicts }} changes need review</UBadge></small>
        <small v-if="pendingCount(item.id)">{{ pendingCount(item.id) }} interrupted export(s) need review</small>
        <p v-if="limitationText(item)" class="sync-card__limits" :title="limitationText(item)">{{ limitationText(item) }}</p>
        <div class="sync-card__footer">
          <button class="usx-btn usx-btn--primary" :disabled="busy" @click="run(item.id)"><UIcon name="sync" />Sync now</button>
        </div>
      </article>
    </div>
    <p v-if="message" role="status" class="sync-panel__message">{{ message }}</p>
  </section>
</template>
<script setup lang="ts">
import { computed,onMounted,ref } from 'vue';import { useRoute, useRouter } from 'vue-router';import { UCORE_BASE } from '../../api/base';import UIcon from '../atoms/UIcon.vue';import UBadge from '../atoms/UBadge.vue';
const router=useRouter(),route=useRoute(),connections=ref<any[]>([]),plans=ref<Record<string,any>>({}),capabilities=ref<Record<string,any>>({}),conflictsTotal=ref(0),pendingTotal=ref(0),busy=ref(false),error=ref(''),message=ref('');
// F10/A07 explicit mission only: tagged when the route names one (?mission=),
// never guessed from the active mission or any ambient context.
async function api(body?:object){const response=await fetch(`${UCORE_BASE}/api/snackbar/sync`,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{});if(!response.ok)throw Error((await response.text()).slice(0,200));return response.json();}
function stateLabel(item:any):string{const s=String(item.health.state||'unknown').replaceAll('_',' ');return s.charAt(0).toUpperCase()+s.slice(1);}
function stateType(item:any):'success'|'warning'|'error'|'neutral'{
  const s=String(item.health.state||'');
  if(s==='connected'||s==='success'||s==='ok'||s==='synced')return 'success';
  if(s.includes('error')||s.includes('fail')||item.health.error)return 'error';
  if(s.includes('review')||s.includes('pending')||s.includes('conflict'))return 'warning';
  return 'neutral';
}
function cadenceLabel(item:any):string{
  if(item.provider==='google')return 'Manual only — Advanced direct cloud';
  if(item.provider==='apple'&&item.config?.enabled)return `Scheduled local intake · every ${item.config.interval||300}s`;
  return 'Manual only';
}
function planText(item:any):string{
  const plan=plans.value[item.id];if(!plan)return '';
  const parts=Object.entries(plan).map(([kind,p]:[string,any])=>{
    const lists=p.lists?.length===1?'1 list':`${p.lists?.length||0} lists`;
    const records=p.selection==='records'?`${p.records_selected||0} chosen records`:'all matching';
    const base=`${kind}: ${p.direction==='both'?'push and pull':'pull'} ${lists} · ${records}`;
    return p.direction==='both'?`${base} · ${p.outbound||0} to write`:base;
  });
  return parts.length?`Plan — ${parts.join(' · ')}`:'';
}
function pendingCount(cid:string):number{return pendingExports.value.filter((p:any)=>p.connection===cid).length;}
const pendingExports=ref<any[]>([]);
function limitationText(item:any):string{
  const caps=capabilities.value[item.provider];if(!caps)return '';
  const texts=Object.entries(caps.collections||{})
    .filter(([,c]:[string,any])=>c?.limitations)
    .map(([kind,c]:[string,any])=>`${kind}: ${c.limitations}`);
  return texts.length?texts.join(' '):'';
}
async function load(){busy.value=true;try{const data=await api();connections.value=data.connections||[];plans.value=data.plans||{};capabilities.value=data.capabilities||{};conflictsTotal.value=typeof data.conflicts==='number'?data.conflicts:0;pendingExports.value=Array.isArray(data.pending_exports)?data.pending_exports:[];pendingTotal.value=pendingExports.value.length;error.value='';}catch(e){error.value=e instanceof Error?e.message:'Sync status unavailable';}finally{busy.value=false;}}
async function run(connection:string){busy.value=true;error.value='';try{const missionId=typeof route.query.mission==='string'&&route.query.mission.trim()?route.query.mission.trim():'';const result=await api(missionId?{connection,mission_id:missionId}:{connection});message.value=result.error||`Sync: ${result.state}`;await load();}catch(e){error.value=e instanceof Error?e.message:'Sync unavailable';}finally{busy.value=false;}}
onMounted(load);
</script>
<style scoped>
.sync-panel { display:grid; gap:var(--usx-spacing-sm); min-width:0; text-align:left; }
.sync-panel__header { display:flex; align-items:flex-start; justify-content:space-between; gap:var(--usx-spacing-sm); flex-wrap:wrap; }
.sync-panel__heading { display:flex; align-items:center; gap:var(--usx-spacing-sm); min-width:0; flex:1 1 16rem; }
.sync-panel__heading > div { min-width:0; }
.sync-panel__icon {
  flex:0 0 auto; width:2.5rem; height:2.5rem; border-radius:var(--usx-radius-md);
  display:flex; align-items:center; justify-content:center;
  background:var(--usx-color-surface-variant); color:var(--usx-color-primary);
  border:var(--usx-border-width) solid var(--usx-color-border);
}
.sync-panel h3 { margin:0; font-size:var(--usx-font-size-base); font-weight:var(--usx-font-weight-semibold); overflow-wrap:anywhere; }
.sync-panel__heading p { margin:var(--usx-spacing-xs) 0 0; }
.sync-panel p, .sync-panel small { font-size:var(--usx-font-size-sm); color:var(--usx-color-on-surface-muted); overflow-wrap:anywhere; }
.sync-panel__actions { display:flex; gap:var(--usx-spacing-xs); flex-wrap:wrap; flex:0 1 auto; min-width:0; }
.sync-panel__actions .usx-btn { margin:0; flex:0 0 auto; white-space:nowrap; }
.sync-panel__alert { justify-self:start; }
.sync-panel__error { color:var(--usx-color-danger) !important; margin:0; }
.sync-panel__empty, .sync-panel__message { margin:0; }
.sync-panel__cards { display:grid; gap:var(--usx-spacing-sm); align-items:start; grid-template-columns:repeat(auto-fit,minmax(min(100%,15rem),1fr)); }
.sync-card {
  display:grid; gap:var(--usx-spacing-xs); align-content:start; min-width:0; height:100%; box-sizing:border-box;
  padding:var(--usx-spacing-sm); border-radius:var(--usx-radius-md);
  background:var(--usx-color-surface); border:var(--usx-border-width) solid var(--usx-color-border);
}
.sync-card__top { display:flex; align-items:flex-start; justify-content:space-between; gap:var(--usx-spacing-sm); }
.sync-card__title { font-size:var(--usx-font-size-sm); font-weight:var(--usx-font-weight-semibold); overflow-wrap:anywhere; }
.sync-card__meta { color:var(--usx-color-on-surface-muted); }
.sync-card__error { color:var(--usx-color-danger); }
.sync-card__limits {
  margin:0; font-size:var(--usx-font-size-xs); line-height:var(--usx-line-height-normal);
  display:-webkit-box; -webkit-line-clamp:3; -webkit-box-orient:vertical; overflow:hidden;
}
.sync-card__footer { margin-top:auto; padding-top:var(--usx-spacing-sm); }
.sync-card__footer .usx-btn { margin:0; width:100%; justify-content:center; }
@media (max-width:30rem) {
  .sync-panel__header { align-items:stretch; }
  .sync-panel__actions { flex-basis:100%; }
  .sync-panel__actions .usx-btn { flex:1 1 0; }
}
</style>
