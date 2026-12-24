/** GridCore media queue scaffold. Sources honest placeholders, no playback claims. */
export type MediaSource="homenook"|"steam"|"dtv";
export interface MediaItem{id:string;title:string;source:MediaSource;state:"placeholder"|"ready"}
export const SOURCE_LABELS:Record<MediaSource,string>={homenook:"HomeNook",steam:"Steam",dtv:"DTV"};
export const SAMPLE_QUEUE:MediaItem[]=[
 {id:"hn-1",title:"HomeNook library (placeholder)",source:"homenook",state:"placeholder"},
 {id:"st-1",title:"Steam library (placeholder)",source:"steam",state:"placeholder"},
 {id:"dtv-1",title:"DTV tuner (placeholder)",source:"dtv",state:"placeholder"},
];
export function moveItem(q:readonly MediaItem[],id:string,dir:-1|1):MediaItem[]{
  const a=[...q],i=a.findIndex(x=>x.id===id),j=i+dir;
  if(i<0||j<0||j>=a.length)return a;
  [a[i],a[j]]=[a[j],a[i]];return a;
}
export function nextReady(q:readonly MediaItem[]){return q.find(x=>x.state==="ready")??null}
