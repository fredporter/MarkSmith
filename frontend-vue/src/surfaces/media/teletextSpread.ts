/** Teletext book spread scaffold — mirrors uCode spread.ts (40x25, Fred 2026-12-24). */
export const PANEL_COLS=40, PANEL_ROWS=25;
export interface TeletextPage{id:string;title:string;rows:string[]}
export function spreadCount(n:number){return Math.ceil(Math.max(0,n)/2)}
export function bookSpread(pages:readonly TeletextPage[],index:number){
  const count=spreadCount(pages.length);
  const i=count===0?0:Math.min(count-1,Math.max(0,Math.floor(index)));
  return {index:i,left:pages[i*2]??null,right:pages[i*2+1]??null,spreadCount:count,
    canFlipNext:i<count-1,canFlipPrev:i>0};
}
export function panelRows(page:TeletextPage|null):string[]{
  const rows=page?.rows??[];
  return Array.from({length:PANEL_ROWS},(_,r)=>(rows[r]??"").padEnd(PANEL_COLS).slice(0,PANEL_COLS));
}
export const SAMPLE_PAGES:TeletextPage[]=[
 {id:"p100",title:"HomeNook",rows:["HOMENOOK TELETEXT","","Dell heart · Steam · DTV","","100 Index","200 Media player","300 Device library"]},
 {id:"p200",title:"Media",rows:["MEDIA PLAYER","","Playlist / queue scaffold","Sources are placeholders","until each lane is wired."]},
 {id:"p300",title:"Devices",rows:["SONIC DEVICE LIBRARY","","sonic library catalogue","--json","","Unverified model records;","no flash claims."]},
];
