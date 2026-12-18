<script setup lang="ts">
import { ref, computed, nextTick } from 'vue'
import DocumentArticle from '../../skills/molecules/DocumentArticle.vue'
import UIcon from '../../skills/atoms/UIcon.vue'
import type { AuthoringWorkbenchRecipe, CitationSourceItem } from '../recipes'
import { citationGenerator, type CitationFormat } from '../../utils/citationGenerator'

const props = defineProps<{
  recipe: AuthoringWorkbenchRecipe
}>()

// Active Citation Format in Provenance Sidebar
const activeFormat = ref<CitationFormat>(props.recipe.activeCitationFormat || 'uKnowledge')

// Editor View Mode: 'preview' (rendered USX prose) vs 'source' (raw markdown)
const editorMode = ref<'preview' | 'source'>('preview')

// Interactive Document Content State (editable if user types in source mode)
const documentContent = ref<string>(props.recipe.document.content)

// Selected citations for combination
const selectedCitationIds = ref<string[]>(props.recipe.citations.map((c) => c.id))

const markdownTextarea = ref<HTMLTextAreaElement | null>(null)
const provenancePane = ref<HTMLElement | null>(null)

// Copy / Action Feedback
const copiedMessage = ref<string | null>(null)
let copyTimer: number | null = null

function showNotification(msg: string) {
  copiedMessage.value = msg
  if (copyTimer) window.clearTimeout(copyTimer)
  copyTimer = window.setTimeout(() => {
    copiedMessage.value = null
  }, 2500)
}

function getCitationString(source: CitationSourceItem, format: CitationFormat): string {
  return citationGenerator(
    {
      url: source.url || 'local-file',
      title: source.title,
      author: source.author,
      site: source.siteName,
      published: source.publicationDate,
      accessed: source.accessDate,
    },
    format
  )
}

async function copyText(text: string, message: string) {
  try {
    await navigator.clipboard.writeText(text)
    showNotification(message)
  } catch {
    showNotification('Copy failed — select the citation text and copy it manually.')
  }
}

function copyCitation(source: CitationSourceItem) {
  void copyText(
    getCitationString(source, activeFormat.value),
    `Copied ${activeFormat.value} citation for "${source.title.slice(0, 30)}..."`,
  )
}

async function applyInsertion(text: string, message: string) {
  documentContent.value += `${documentContent.value && !documentContent.value.endsWith('\n') ? '\n\n' : '\n'}${text}`
  editorMode.value = 'source'
  await nextTick()
  const textarea = markdownTextarea.value
  if (textarea) {
    textarea.focus()
    textarea.setSelectionRange(textarea.value.length, textarea.value.length)
  }
  showNotification(message)
}

function insertCitationToDocument(source: CitationSourceItem) {
  const citationText = getCitationString(source, activeFormat.value)
  void applyInsertion(citationText, `Inserted ${activeFormat.value} citation into the draft below.`)
}

async function applyFormat(action: 'bold' | 'italic' | 'code' | 'h1' | 'h2' | 'bullet' | 'quote') {
  editorMode.value = 'source'
  await nextTick()
  const textarea = markdownTextarea.value
  if (!textarea) return
  const start = textarea.selectionStart ?? documentContent.value.length
  const end = textarea.selectionEnd ?? start
  const selected = documentContent.value.slice(start, end)
  const snippets: Record<typeof action, { prefix: string; suffix: string; placeholder: string }> = {
    bold: { prefix: '**', suffix: '**', placeholder: 'bold text' },
    italic: { prefix: '*', suffix: '*', placeholder: 'italic text' },
    code: { prefix: '```\n', suffix: '\n```', placeholder: 'code' },
    h1: { prefix: '# ', suffix: '', placeholder: 'Heading 1' },
    h2: { prefix: '## ', suffix: '', placeholder: 'Heading 2' },
    bullet: { prefix: '- ', suffix: '', placeholder: 'List item' },
    quote: { prefix: '> ', suffix: '', placeholder: 'Blockquote' },
  }
  const snippet = snippets[action]
  const replacement = `${snippet.prefix}${selected || snippet.placeholder}${snippet.suffix}`
  documentContent.value =
    documentContent.value.slice(0, start) + replacement + documentContent.value.slice(end)
  await nextTick()
  textarea.focus()
  textarea.setSelectionRange(start, start + replacement.length)
  showNotification('Applied Markdown formatting to the draft below.')
}

function toggleCitationSelection(id: string) {
  if (selectedCitationIds.value.includes(id)) {
    selectedCitationIds.value = selectedCitationIds.value.filter((item) => item !== id)
  } else {
    selectedCitationIds.value.push(id)
  }
}

// Synthesize research from selected citations
const combinedSynthesisPreview = computed(() => {
  const chosen = props.recipe.citations.filter((c) => selectedCitationIds.value.includes(c.id))
  if (chosen.length === 0) return 'Select at least one source to generate synthesis.'

  const titles = chosen.map((c) => `* **${c.title}** (${c.author || c.siteName || 'Source'})`).join('\n')
  const citations = chosen.map((c) => getCitationString(c, activeFormat.value)).join('\n\n')

  return `### Multi-Source Synthesis Brief\n\nThis synthesis reconciles ${chosen.length} verified provenance nodes:\n\n${titles}\n\n#### Provenance Citations\n\n${citations}`
})

function insertSynthesis() {
  void applyInsertion(combinedSynthesisPreview.value, 'Appended multi-source synthesis brief to the draft below.')
}

async function openProvenancePalette() {
  editorMode.value = 'source'
  await nextTick()
  provenancePane.value?.scrollIntoView({ block: 'start', behavior: 'smooth' })
  provenancePane.value?.querySelector<HTMLElement>('.format-pill-btn')?.focus()
}

// Icon helper for provenance types
function getProvenanceIcon(type: CitationSourceItem['provenanceType']): string {
  switch (type) {
    case 'paper':
      return 'menu_book'
    case 'local_file':
      return 'description'
    case 'git_commit':
      return 'commit'
    case 'web':
    default:
      return 'public'
  }
}
</script>

<template>
  <div class="authoring-recipe-wrapper">
    <!-- Notification Toast -->
    <transition name="fade">
      <div v-if="copiedMessage" class="workbench-toast">
        <UIcon name="check_circle" class="toast-icon" />
        <span>{{ copiedMessage }}</span>
      </div>
    </transition>

    <!-- Enhanced Bangle Authoring Toolbar -->
    <div class="authoring-toolbar">
      <div class="toolbar-section format-group">
        <button type="button" class="usx-btn tb-btn" title="Bold" @click="applyFormat('bold')">
          <UIcon name="format_bold" />
        </button>
        <button type="button" class="usx-btn tb-btn" title="Italic" @click="applyFormat('italic')">
          <UIcon name="format_italic" />
        </button>
        <button type="button" class="usx-btn tb-btn" title="Code snippet" @click="applyFormat('code')">
          <UIcon name="code" />
        </button>
        <button type="button" class="usx-btn tb-btn" title="Heading 1" @click="applyFormat('h1')">
          <UIcon name="format_h1" />
        </button>
        <button type="button" class="usx-btn tb-btn" title="Heading 2" @click="applyFormat('h2')">
          <UIcon name="format_h2" />
        </button>
        <button type="button" class="usx-btn tb-btn" title="Bullet List" @click="applyFormat('bullet')">
          <UIcon name="format_list_bulleted" />
        </button>
        <button type="button" class="usx-btn tb-btn" title="Blockquote" @click="applyFormat('quote')">
          <UIcon name="format_quote" />
        </button>
      </div>

      <!-- Research & Citation Tools (Sprint 4C) -->
      <div class="toolbar-section research-group">
        <button
          type="button" class="usx-btn tb-btn tb-accent"
          title="Insert Citation"
          @click="openProvenancePalette()"
        >
          <UIcon name="bookmark_add" />
          <span class="tb-label">Cite</span>
        </button>
        <button
          type="button" class="usx-btn tb-btn tb-accent"
          title="Combine Research Sources"
          @click="insertSynthesis()"
        >
          <UIcon name="join_inner" />
          <span class="tb-label">Combine Research</span>
        </button>
      </div>

      <!-- Mode Switcher -->
      <div class="view-mode-toggle" role="group" aria-label="Document view">
        <button
          type="button" class="usx-btn mode-btn"
          aria-label="Rendered" title="Rendered"
          :aria-pressed="editorMode === 'preview'"
          @click="editorMode = 'preview'"
        >
          <UIcon name="preview" />
        </button>
        <button
          type="button" class="usx-btn mode-btn"
          aria-label="Markdown Source" title="Markdown Source"
          :aria-pressed="editorMode === 'source'"
          @click="editorMode = 'source'"
        >
          <UIcon name="edit_note" />
        </button>
      </div>
    </div>

    <!-- Frontmatter Metadata Bar -->
    <div class="authoring-frontmatter">
      <span
        v-for="(val, key) in recipe.document.frontmatter"
        :key="key"
        class="usx-frontmatter-chip"
      >
        <span>{{ key }}:</span>
        <strong>{{ val }}</strong>
      </span>
    </div>

    <!-- Two-Column Authoring Stage -->
    <div class="authoring-layout">
      <!-- Main Document Editor / Viewer -->
      <section class="document-pane">
        <!-- Rendered USX Prose View -->
        <div v-if="editorMode === 'preview'" class="prose-content">
          <!-- Shared reader contract: the live draft, never sample prose. -->
          <DocumentArticle :content="documentContent" />
        </div>

        <!-- Raw Markdown Source Mode -->
        <div v-else class="source-content">
          <textarea
            ref="markdownTextarea"
            v-model="documentContent"
            class="markdown-textarea"
            rows="22"
            spellcheck="false"
          ></textarea>
        </div>
      </section>

      <!-- Right Sidebar: uKnowledge Citation Provenance & Synthesis Graph -->
      <aside ref="provenancePane" class="provenance-pane">
        <div class="provenance-header">
          <div class="provenance-title-row">
            <UIcon name="history_edu" class="provenance-icon" />
            <h3>uKnowledge Provenance</h3>
          </div>
          <span class="provenance-badge">{{ recipe.citations.length }} Sources</span>
        </div>

        <p class="provenance-description">
          All citations originate from local documents or verified web snapshots.
          Select citation format to format attribution strings:
        </p>

        <!-- Format Selector Tabs -->
        <div class="format-pill-selector">
          <button
            v-for="fmt in (['uKnowledge', 'Markdown', 'APA', 'MLA', 'Chicago'] as CitationFormat[])"
            :key="fmt"
            class="format-pill-btn"
            :aria-pressed="activeFormat === fmt"
            @click="activeFormat = fmt"
          >
            {{ fmt }}
          </button>
        </div>

        <!-- Citation Cards List -->
        <div class="citation-cards-list">
          <div
            v-for="item in recipe.citations"
            :key="item.id"
            class="citation-card"
          >
            <div class="card-top-row">
              <div class="type-indicator">
                <span class="material-symbols-outlined type-icon">
                  {{ getProvenanceIcon(item.provenanceType) }}
                </span>
                <span class="type-name">{{ item.provenanceType }}</span>
              </div>
              <label class="combine-checkbox" title="Select for research synthesis">
                <input
                  type="checkbox"
                  :checked="selectedCitationIds.includes(item.id)"
                  @change="toggleCitationSelection(item.id)"
                />
                <span>Combine</span>
              </label>
            </div>

            <h4 class="citation-title">{{ item.title }}</h4>
            <div class="citation-authors" v-if="item.author">
              <UIcon name="person" class="meta-icon" />
              <span>{{ item.author }}</span>
            </div>
            <div class="citation-url" v-if="item.url">
              <UIcon name="link" class="meta-icon" />
              <a :href="item.url" target="_blank" rel="noopener">{{ item.siteName || item.url }}</a>
            </div>

            <p class="citation-note" v-if="item.note">{{ item.note }}</p>

            <!-- Live Formatted Citation String -->
            <div class="formatted-output-box">
              <div class="output-label">
                <span>Output ({{ activeFormat }}):</span>
                <button type="button" class="usx-btn icon-action-btn" @click="copyCitation(item)" title="Copy to clipboard">
                  <UIcon name="content_copy" />
                </button>
              </div>
              <pre class="citation-text"><code>{{ getCitationString(item, activeFormat) }}</code></pre>
            </div>

            <!-- Card Actions -->
            <div class="citation-card-actions">
              <button type="button" class="usx-btn card-btn" @click="copyCitation(item)">
                <UIcon name="content_copy" />
                <span>Copy</span>
              </button>
              <button type="button" class="usx-btn card-btn card-btn-primary" @click="insertCitationToDocument(item)">
                <UIcon name="add_comment" />
                <span>Insert in Document</span>
              </button>
            </div>
          </div>
        </div>

        <!-- Multi-Source Synthesis Section (Sprint 4C Combine Research) -->
        <div class="synthesis-box">
          <div class="synthesis-header">
            <UIcon name="join_inner" />
            <h4>Research Synthesis</h4>
          </div>
          <p class="synthesis-desc">
            Combine {{ selectedCitationIds.length }} selected sources into a structured synthesis brief:
          </p>
          <button
            type="button" class="usx-btn synthesis-action-btn"
            :disabled="selectedCitationIds.length === 0"
            @click="insertSynthesis"
          >
            <UIcon name="post_add" />
            <span>Append Synthesis Section</span>
          </button>
        </div>
      </aside>
    </div>
  </div>
</template>

<style scoped>

.authoring-recipe-wrapper {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: var(--usx-spacing-md);
  width: 100%;
  container-type: inline-size;
}

/* Floating Notification Toast */
.workbench-toast {
  position: fixed;
  top: 1.5rem;
  right: 1.5rem;
  z-index: 100;
  display: flex;
  align-items: center;
  gap: 0.5rem;
  background: var(--usx-color-surface-hover);
  color: var(--usx-color-primary);
  border: 1px solid var(--usx-color-primary);
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.4);
  padding: 0.75rem 1.25rem;
  border-radius: var(--usx-radius-md);
  font-size: var(--usx-font-size-sm);
  font-weight: 500;
}
.toast-icon {
  font-size: var(--usx-font-size-xl);
  color: var(--usx-color-primary);
}
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease, transform 0.2s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
  transform: translateY(-8px);
}

/* Frontmatter Bar */
.authoring-frontmatter {
  margin-block: 0;
  display: flex;
  flex-wrap: wrap;
  gap: var(--usx-spacing-xs);
}
.usx-frontmatter-chip {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  padding: 0.2rem 0.5rem;
  border-radius: var(--usx-radius-sm);
  background: var(--usx-color-surface);
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: var(--usx-font-size-xs);
  color: var(--usx-color-on-surface-muted);
}
.usx-frontmatter-chip strong {
  color: var(--usx-color-primary);
}

/* Enhanced Bangle Toolbar */
.authoring-toolbar,
.toolbar-section,
.view-mode-toggle[role="group"] {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--usx-spacing-xs);
  margin: 0;
  padding: 0;
}

.view-mode-toggle[role="group"] {
  flex: 0 0 auto;
  width: auto;
  border: 0;
  box-shadow: none;
}

.authoring-toolbar .usx-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--usx-spacing-xs);
  box-sizing: border-box;
  margin: 0;
  min-inline-size: var(--usx-touch-min-sm);
  block-size: var(--usx-touch-min-sm);
  min-block-size: var(--usx-touch-min-sm);
  padding: 0 var(--usx-spacing-xs);
  border: 0;
  border-radius: var(--usx-radius-sm);
  background: transparent;
  box-shadow: none;
  font-size: var(--usx-font-size-sm);
}

.authoring-toolbar .research-group .tb-btn {
  gap: var(--usx-spacing-sm);
  padding-inline: var(--usx-spacing-md);
  border: var(--usx-border-width) solid var(--usx-color-border);
}

.authoring-toolbar :is(.format-group .tb-btn, .mode-btn) {
  flex: 0 0 auto;
  inline-size: var(--usx-touch-min-sm);
  padding: 0;
}

.authoring-toolbar :deep(.u-icon) {
  inline-size: var(--usx-icon-size-sm);
  block-size: var(--usx-icon-size-sm);
  font-size: var(--usx-icon-size-sm);
}

.authoring-toolbar .usx-btn:hover,
.authoring-toolbar .usx-btn:active,
.authoring-toolbar .usx-btn[aria-pressed="true"] {
  background: var(--usx-color-surface-hover);
}

.authoring-toolbar .usx-btn:focus-visible {
  outline: var(--usx-border-width-thick) solid var(--usx-color-primary);
  outline-offset: -2px;
}

.authoring-toolbar :is(.tb-accent, .mode-btn[aria-pressed="true"]) {
  color: var(--usx-color-primary);
}

/* Workbench Two-Column Layout */
.authoring-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: var(--usx-spacing-md);
  align-items: start;
}

@container (min-width: 960px) {
  .authoring-layout {
    grid-template-columns: minmax(0, 1fr) 340px;
  }
}

/* Document Pane */
.document-pane {
  min-width: 0;
  margin: 0;
  padding: 0;
}
.source-content {
  width: 100%;
}
.markdown-textarea {
  width: 100%;
  min-height: 440px;
  background: var(--usx-color-surface);
  color: var(--usx-color-on-surface);
  font-family: var(--usx-font-family-mono);
  font-size: var(--usx-font-size-sm);
  line-height: var(--usx-line-height-code);
  border: 1px solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  padding: 1rem;
  resize: vertical;
}

.footnote-ref {
  font-size: var(--usx-font-size-xs);
  color: var(--usx-color-primary);
  font-weight: bold;
  cursor: pointer;
}
/* Right Provenance Sidebar */
.provenance-pane {
  display: flex;
  flex-direction: column;
  gap: var(--usx-spacing-md);
  min-width: 0;
}
.provenance-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.provenance-title-row {
  display: flex;
  align-items: center;
  gap: 0.4rem;
}
.provenance-icon {
  color: var(--usx-color-primary);
  font-size: var(--usx-font-size-xl);
}
.provenance-header h3 {
  font-size: var(--usx-font-size-base);
  font-weight: 600;
  margin: 0;
  color: var(--usx-color-on-surface);
}
.provenance-badge {
  background: var(--usx-color-surface-hover);
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-xs);
  padding: 0.2rem 0.5rem;
  border-radius: var(--usx-radius-full);
  font-weight: 500;
}
.provenance-description {
  font-size: var(--usx-font-size-xs);
  color: var(--usx-color-on-surface-muted);
  line-height: 1.4;
  margin: 0;
}

/* Format Pill Selector */
.format-pill-selector {
  display: flex;
  flex-wrap: wrap;
  gap: 0.35rem;
}
.format-pill-btn {
  padding: 0.25rem 0.6rem;
  font-size: var(--usx-font-size-xs);
  border-radius: var(--usx-radius-full);
  border: 1px solid var(--usx-color-border);
  background: var(--usx-color-surface);
  color: var(--usx-color-on-surface-muted);
  cursor: pointer;
  transition: all 0.15s ease;
}
.format-pill-btn[aria-pressed="true"] {
  background: var(--usx-color-surface-hover);
  color: var(--usx-color-primary);
  border-color: var(--usx-color-primary);
  font-weight: 600;
}

/* Citation Cards */
.citation-cards-list {
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
}
.citation-card {
  background: var(--usx-color-surface);
  border: 1px solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  padding: 0.85rem;
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
}
.card-top-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.type-indicator {
  display: flex;
  align-items: center;
  gap: 0.25rem;
  font-size: var(--usx-font-size-xs);
  text-transform: uppercase;
  color: var(--usx-color-on-surface-muted);
  font-weight: 600;
}
.type-icon {
  font-size: var(--usx-font-size-base);
}
.combine-checkbox {
  display: flex;
  align-items: center;
  gap: 0.3rem;
  font-size: var(--usx-font-size-xs);
  color: var(--usx-color-on-surface-muted);
  cursor: pointer;
}
.citation-title {
  font-size: var(--usx-font-size-sm);
  font-weight: 600;
  margin: 0;
  color: var(--usx-color-on-surface);
}
.citation-authors,
.citation-url {
  display: flex;
  align-items: center;
  gap: 0.3rem;
  font-size: var(--usx-font-size-xs);
  color: var(--usx-color-on-surface-muted);
}
.meta-icon {
  font-size: var(--usx-font-size-sm);
  color: var(--usx-color-on-surface-muted);
}
.citation-url a {
  color: var(--usx-color-primary);
  text-decoration: underline;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.citation-note {
  font-size: var(--usx-font-size-xs);
  color: var(--usx-color-on-surface-muted);
  font-style: italic;
  margin: 0;
}

/* Formatted Output Box */
.formatted-output-box {
  margin-top: 0.25rem;
  background: var(--usx-color-surface-hover);
  border: 1px solid var(--usx-color-border);
  border-radius: var(--usx-radius-sm);
  padding: 0.45rem 0.6rem;
}
.output-label {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: var(--usx-font-size-xs);
  color: var(--usx-color-on-surface-muted);
  margin-bottom: 0.25rem;
}
.icon-action-btn {
  background: transparent;
  border: none;
  cursor: pointer;
  color: var(--usx-color-on-surface-muted);
  padding: 0;
  display: flex;
}
.icon-action-btn .material-symbols-outlined {
  font-size: var(--usx-font-size-sm);
}
.citation-text,
.citation-text code {
  background: var(--usx-color-background);
  color: var(--usx-color-on-surface);
}

.citation-text {
  margin: 0;
  font-size: var(--usx-font-size-xs);
  white-space: pre-wrap;
  word-break: break-word;
  color: var(--usx-color-on-surface);
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
}

/* Card Actions */
.citation-card-actions {
  display: flex;
  gap: 0.4rem;
  margin-top: 0.35rem;
}
.card-btn {
  flex: 1;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.25rem;
  padding: 0.3rem 0.5rem;
  font-size: var(--usx-font-size-xs);
  border-radius: var(--usx-radius-sm);
  border: 1px solid var(--usx-color-border);
  background: var(--usx-color-surface-hover);
  color: var(--usx-color-on-surface);
  cursor: pointer;
}
.card-btn .material-symbols-outlined {
  font-size: var(--usx-font-size-sm);
}
.card-btn-primary {
  background: var(--usx-color-surface-hover);
  color: var(--usx-color-primary);
  border-color: var(--usx-color-primary);
}

/* Synthesis Box */
.synthesis-box {
  background: var(--usx-color-surface);
  border: 1px solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  padding: 0.85rem;
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
}
.synthesis-header {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  color: var(--usx-color-primary);
}
.synthesis-header h4 {
  margin: 0;
  font-size: var(--usx-font-size-sm);
}
.synthesis-desc {
  font-size: var(--usx-font-size-xs);
  color: var(--usx-color-on-surface-muted);
  margin: 0;
}
.synthesis-action-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.35rem;
  padding: 0.45rem 0.75rem;
  border-radius: var(--usx-radius-sm);
  border: none;
  background: var(--usx-color-surface-hover);
  color: var(--usx-color-primary);
  font-size: var(--usx-font-size-xs);
  font-weight: 600;
  cursor: pointer;
  transition: opacity 0.15s ease;
}
.synthesis-action-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
</style>
