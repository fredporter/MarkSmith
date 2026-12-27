<template>
  <!-- The one Documentation catalogue card: wiki topics, Public libraries,
       uCode lessons and guides all render through this, styled only by
       canonical USX tokens (usx.css) so in-app and published articles match. -->
  <article class="doc-card" :class="{ 'doc-card--active': active }">
    <button
      v-if="!$slots.actions"
      type="button"
      class="doc-card__main"
      :aria-current="active ? 'page' : undefined"
      @click="emit('open')"
    >
      <span v-if="icon" class="doc-card__icon"><UIcon :name="icon" aria-hidden="true" /></span>
      <span class="doc-card__body">
        <span class="doc-card__title">{{ title }}</span>
        <span v-if="meta" class="doc-card__meta">{{ meta }}</span>
        <span v-if="hint" class="doc-card__hint">{{ hint }}</span>
        <span v-if="chips?.length" class="doc-card__chips">
          <span v-for="chip in chips" :key="chip" class="usx-frontmatter-chip">{{ chip }}</span>
        </span>
      </span>
    </button>
    <template v-else>
      <div class="doc-card__main doc-card__main--static">
        <span v-if="icon" class="doc-card__icon"><UIcon :name="icon" aria-hidden="true" /></span>
        <span class="doc-card__body">
          <span class="doc-card__title">{{ title }}</span>
          <span v-if="meta" class="doc-card__meta">{{ meta }}</span>
          <span v-if="hint" class="doc-card__hint">{{ hint }}</span>
          <span v-if="chips?.length" class="doc-card__chips">
            <span v-for="chip in chips" :key="chip" class="usx-frontmatter-chip">{{ chip }}</span>
          </span>
          <slot />
        </span>
      </div>
      <div class="doc-card__actions"><slot name="actions" /></div>
    </template>
  </article>
</template>

<script setup lang="ts">
import UIcon from "../../../skills/atoms/UIcon.vue";

defineProps<{
  title: string;
  icon?: string;
  meta?: string;
  hint?: string;
  chips?: string[];
  active?: boolean;
}>();
const emit = defineEmits<{ open: [] }>();
</script>

<style>
/* Shared Documentation primitives — token-only, on canonical usx.css.
   One card catalogue, one LHS sidebar, one prose reader, every section. */
.doc-card-grid {
  list-style: none;
  margin: var(--usx-spacing-sm) 0 0;
  padding: 0;
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(100%, 16rem), 1fr));
  gap: var(--usx-catalogue-gap);
}
.doc-card {
  display: flex;
  flex-direction: column;
  gap: var(--usx-spacing-sm);
  block-size: 100%;
  box-sizing: border-box;
  padding: var(--usx-catalogue-card-padding);
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  background: var(--usx-color-surface);
  color: var(--usx-color-on-surface);
  font-family: var(--usx-font-family-sans);
}
.doc-card:hover, .doc-card:focus-within { border-color: var(--usx-color-primary); background: var(--usx-color-surface-hover); }
.doc-card--active { border-color: var(--usx-color-primary); background: var(--usx-color-surface-hover); }
.doc-card__main {
  display: flex;
  gap: var(--usx-spacing-sm);
  inline-size: 100%;
  padding: 0;
  border: 0;
  background: transparent;
  color: inherit;
  text-align: start;
  cursor: pointer;
  font-family: var(--usx-font-family-sans);
}
.doc-card__main--static { cursor: default; }
.doc-card__icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex: 0 0 auto;
  inline-size: var(--usx-touch-min);
  block-size: var(--usx-touch-min);
  border-radius: var(--usx-radius-sm);
  background: var(--usx-color-surface-variant);
  color: var(--usx-color-primary);
  font-size: var(--usx-icon-size-lg);
}
.doc-card__body { display: flex; flex-direction: column; gap: var(--usx-spacing-xs); min-inline-size: 0; flex: 1; }
.doc-card__title { font-size: var(--usx-font-size-base); font-weight: var(--usx-font-weight-semibold); }
.doc-card__meta, .doc-card__hint { color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-sm); overflow-wrap: anywhere; }
.doc-card__chips { display: flex; flex-wrap: wrap; gap: var(--usx-spacing-xs); }
.doc-card__actions { display: flex; flex-wrap: wrap; gap: var(--usx-spacing-sm); }

/* One LHS sidebar + reader pane for wiki, guides and documentation. */
.doc-sidebar {
  flex: 0 0 var(--usx-reader-sidebar-width);
  box-sizing: border-box;
  min-inline-size: 0;
  min-block-size: 0;
  overflow-y: auto;
  font-family: var(--usx-font-family-sans);
  font-size: var(--usx-font-size-sm);
  color: var(--usx-color-on-surface);
  background: var(--usx-color-surface);
  border-inline-end: var(--usx-border-width) solid var(--usx-color-border);
}
.doc-reader-pane {
  min-inline-size: 0;
  min-block-size: 0;
  overflow-y: auto;
  padding: var(--usx-reader-padding-block) var(--usx-reader-padding-inline);
  background: var(--usx-color-background);
  color: var(--usx-color-on-surface);
}
.doc-prose {
  /* Measure only: the reader pane owns the inset, prose adds none. */
  max-inline-size: var(--usx-prose-width);
  margin-inline: auto;
  padding: 0;
}
</style>
