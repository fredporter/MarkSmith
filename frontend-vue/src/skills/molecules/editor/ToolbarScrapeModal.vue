<template>
  <Teleport to="body">
    <div class="scrape-overlay" @click.self="emit('close')">
      <section class="scrape-modal" role="dialog" aria-modal="true" aria-labelledby="scrape-title">
        <h2 id="scrape-title">Capture web research</h2>
        <label>URL<input v-model="url" type="url" placeholder="https://…" @keydown.enter.prevent="fetchPreview" /></label>
        <div class="scrape-actions"><button type="button" class="usx-btn" :disabled="loading || !validUrl" @click="fetchPreview">{{ loading ? "Loading…" : "Preview" }}</button></div>
        <div v-if="error" role="alert" class="scrape-error">{{ error }}</div>
        <article v-if="scraped" class="scrape-preview">
          <div class="scrape-preview__head">
            <img v-if="scraped.favicon" :src="scraped.favicon" alt="" class="scrape-preview__favicon" />
            <div>
              <h3>{{ scraped.title }}</h3>
              <p v-if="scraped.description">{{ scraped.description }}</p>
              <p v-if="scraped.canonical" class="scrape-preview__meta">Canonical: <a :href="scraped.canonical" target="_blank" rel="noreferrer">{{ scraped.canonical }}</a></p>
            </div>
          </div>
          <div class="scrape-preview__tabs" role="tablist" aria-label="Preview mode">
            <button type="button" role="tab" :aria-selected="mode === 'rendered'" :class="{ 'is-active': mode === 'rendered' }" @click="mode = 'rendered'">Rendered</button>
            <button type="button" role="tab" :aria-selected="mode === 'markdown'" :class="{ 'is-active': mode === 'markdown' }" @click="mode = 'markdown'">Markdown</button>
            <button type="button" role="tab" :aria-selected="mode === 'html'" :class="{ 'is-active': mode === 'html' }" @click="mode = 'html'">HTML</button>
          </div>
          <FormattedHtmlPreview v-if="mode === 'rendered' && scraped.html" :html="scraped.html" />
          <pre v-else-if="mode === 'html'" class="scrape-preview__source">{{ scraped.html ?? "" }}</pre>
          <pre v-else-if="mode === 'markdown' || !scraped.html" class="scrape-preview__source">{{ markdownPreview }}</pre>
        </article>
        <footer>
          <button type="button" class="usx-btn" @click="emit('close')">Cancel</button>
          <button type="button" class="usx-btn" :disabled="loading || !validUrl" @click="insert">Insert here</button>
          <button type="button" class="usx-btn" :disabled="loading || !validUrl" @click="createDocument">Create document</button>
        </footer>
      </section>
    </div>
  </Teleport>
</template>
<script setup lang="ts">
import { computed, ref } from "vue";
import { useWorkspaceStore } from "../../../stores/workspace";
import { buildResearchDocument, decodeHtmlSource, fetchScrape, scrapedMarkdown, type ScrapedContent } from "../../../utils/webScraper";
import { parseDocument } from "../../../utils/frontmatterParser";
import FormattedHtmlPreview from "./FormattedHtmlPreview.vue";
const emit = defineEmits<{ close: []; insert: [content: string] }>();
const ws = useWorkspaceStore();
const url = ref(""); const loading = ref(false); const error = ref(""); const scraped = ref<ScrapedContent | null>(null);
const mode = ref<"rendered" | "markdown" | "html">("rendered");
const validUrl = computed(() => { try { return ["http:", "https:"].includes(new URL(url.value).protocol); } catch { return false; } });
const markdownPreview = computed(() => scrapedMarkdown(scraped.value));
async function fetchPreview() { if (!validUrl.value) return; loading.value=true;error.value="";try{scraped.value=await fetchScrape(url.value);if(!scraped.value)error.value="Preview unavailable; the URL can still be captured."}finally{loading.value=false} }
function card(){return{title:scraped.value?.title||new URL(url.value).hostname,description:scraped.value?.description||"",url:url.value}}
async function ensureScraped(){if(!scraped.value) scraped.value=await fetchScrape(url.value)}
async function insert(){loading.value=true;try{await ensureScraped();emit("insert",scrapedMarkdown(scraped.value)||`[${card().title}](${url.value})`);emit("close")}finally{loading.value=false}}
async function createDocument(){loading.value=true;try{await ensureScraped();const result=buildResearchDocument(card(),scraped.value);const retained=decodeHtmlSource(parseDocument(result.content).frontmatter._html_source);if(scraped.value?.html&&retained!==scraped.value.html)throw new Error("_html_source could not be retained for this document");const node=await ws.createFile("/research",result.filename);ws.updateFileContent(node.id,result.content);await ws.saveFile(node.path,result.content);emit("close")}catch(exc){error.value=exc instanceof Error?exc.message:"Research document could not be created"}finally{loading.value=false}}
</script>
<style scoped>.scrape-overlay{position:fixed;inset:0;z-index:2200;display:grid;place-items:center;padding:var(--usx-spacing-lg);background:color-mix(in srgb, var(--usx-color-scrim) 50%, transparent)}.scrape-modal{display:grid;gap:var(--usx-spacing-md);width:min(36rem,100%);max-height:90vh;overflow:auto;padding:var(--usx-spacing-lg);border:var(--usx-border-width) solid var(--usx-color-border);border-radius:var(--usx-radius-lg);background:var(--usx-color-surface)}h2,h3{margin:0}label{display:grid;gap:var(--usx-spacing-xs)}input{min-height:var(--usx-touch-min)}footer,.scrape-actions{display:flex;justify-content:flex-end;gap:var(--usx-spacing-sm)}.scrape-error{color:var(--usx-color-danger)}.scrape-preview{display:grid;gap:var(--usx-spacing-sm)}.scrape-preview__head{display:flex;gap:var(--usx-spacing-sm);align-items:flex-start}.scrape-preview__favicon{width:1rem;height:1rem;margin-top:.2rem}.scrape-preview__meta{color:var(--usx-color-on-surface-muted);font-size:var(--usx-font-size-xs)}.scrape-preview__tabs{display:flex;gap:var(--usx-spacing-xs)}.scrape-preview__tabs button{padding:var(--usx-spacing-xs) var(--usx-spacing-sm);border:var(--usx-border-width) solid var(--usx-color-border);border-radius:var(--usx-radius-sm);background:var(--usx-color-surface);color:var(--usx-color-on-surface);cursor:pointer}.scrape-preview__tabs button.is-active{border-color:var(--usx-color-primary);color:var(--usx-color-primary)}.scrape-preview__source{max-height:40vh;overflow:auto;margin:0;padding:var(--usx-spacing-sm);border:1px solid var(--usx-color-border);border-radius:var(--usx-radius-sm);background:var(--usx-color-background);color:var(--usx-color-on-surface);font-family:var(--usx-font-family-mono);font-size:var(--usx-font-size-xs);white-space:pre-wrap;word-break:break-word}</style>
