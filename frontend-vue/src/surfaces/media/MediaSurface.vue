<script setup lang="ts">
import {computed,ref} from "vue";
import {bookSpread,panelRows,SAMPLE_PAGES} from "./teletextSpread";
import {moveItem,SAMPLE_QUEUE,SOURCE_LABELS,type MediaItem} from "./mediaQueue";
const spreadIndex=ref(0);
const spread=computed(()=>bookSpread(SAMPLE_PAGES,spreadIndex.value));
const queue=ref<MediaItem[]>([...SAMPLE_QUEUE]);
const nowPlaying=ref("Nothing playing — sources are placeholders");
</script>
<template>
 <main class="media-surface">
  <h1>GridCore Media</h1>
  <p>Teletext reader · Sonic device library · HomeNook / Steam / DTV player scaffold. User functions run as Skills; this surface is the assistive front door.</p>
  <section aria-label="Teletext reader">
   <h2>Teletext {{ spread.index+1 }}/{{ spread.spreadCount }}</h2>
   <div class="spread">
    <pre>{{ panelRows(spread.left).join("\n") }}</pre>
    <pre>{{ panelRows(spread.right).join("\n") }}</pre>
   </div>
   <button type="button" class="usx-btn" :disabled="!spread.canFlipPrev" @click="spreadIndex--">‹ Prev spread</button>
   <button type="button" class="usx-btn" :disabled="!spread.canFlipNext" @click="spreadIndex++">Next spread ›</button>
  </section>
  <section aria-label="Media player">
   <h2>Player</h2><p>{{ nowPlaying }}</p>
   <ol>
    <li v-for="item in queue" :key="item.id">
     <strong>{{ SOURCE_LABELS[item.source] }}</strong> {{ item.title }} <em>{{ item.state }}</em>
     <button type="button" class="usx-btn" @click="queue=moveItem(queue,item.id,-1)">↑</button>
     <button type="button" class="usx-btn" @click="queue=moveItem(queue,item.id,1)">↓</button>
    </li>
   </ol>
  </section>
 </main>
</template>
<style scoped>
.media-surface{color:var(--usx-text);background:var(--usx-bg);padding:var(--usx-space-4,1rem)}
.spread{display:grid;grid-template-columns:1fr 1fr;gap:var(--usx-space-2,.5rem)}
.spread pre{font-family:var(--usx-font-mono,monospace);background:var(--usx-surface);color:var(--usx-text);border:1px solid var(--usx-border);padding:var(--usx-space-2,.5rem);overflow:auto;white-space:pre}
</style>
