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
 <main class="media-surface gridcore-surface">
  <h1>GridCore Media</h1>
  <p>Teletext reader · Sonic device library · HomeNook / Steam / DTV player scaffold. User functions run as Skills; this surface is the assistive front door.</p>
  <section aria-label="Teletext reader">
   <h2>Teletext {{ spread.index+1 }}/{{ spread.spreadCount }}</h2>
   <div class="spread">
    <pre>{{ panelRows(spread.left).join("\n") }}</pre>
    <pre v-if="spread.right">{{ panelRows(spread.right).join("\n") }}</pre>
   </div>
   <button type="button" class="usx-btn" :disabled="!spread.canFlipPrev" @click="spreadIndex--">Prev spread</button>
   <button type="button" class="usx-btn" :disabled="!spread.canFlipNext" @click="spreadIndex++">Next spread</button>
  </section>
  <section aria-label="Media player">
   <h2>Player</h2><p>{{ nowPlaying }}</p>
   <ol>
    <li v-for="item in queue" :key="item.id">
     <strong>{{ SOURCE_LABELS[item.source] }}</strong> {{ item.title }} <em>{{ item.state }}</em>
     <button type="button" class="usx-btn" @click="queue=moveItem(queue,item.id,-1)">Up</button>
     <button type="button" class="usx-btn" @click="queue=moveItem(queue,item.id,1)">Down</button>
    </li>
   </ol>
  </section>
 </main>
</template>
<style scoped>
.media-surface{color:var(--usx-color-on-surface);background:var(--usx-color-background);padding:var(--usx-spacing-md)}
.spread{display:grid;grid-template-columns:1fr 1fr;gap:var(--usx-spacing-sm)}
.spread pre{font-family:var(--usx-font-family-bedstead);background:var(--usx-color-surface);color:var(--usx-color-on-surface);border:var(--usx-border-width) solid var(--usx-color-border);padding:var(--usx-spacing-sm);overflow:auto;white-space:pre}
@media (max-aspect-ratio: 4/3) {
  .spread{grid-template-columns:1fr}
  .spread pre:nth-child(2){display:none}
}
</style>
