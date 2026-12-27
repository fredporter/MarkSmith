<template>
  <div class="system-catalogue">
    <div v-if="!hideViewToggle" class="catalogue-actions"><ListCardToggle v-model="view" :label="viewLabel" /></div>
    <template v-if="!unavailable">
      <input v-model="query" class="usx-input catalogue-filter" type="search"
        :aria-label="filterLabel" :placeholder="filterLabel + '...'" />
      <p v-if="!sections.length">{{ emptyMessage }}</p>
      <template v-for="group in sections" :key="group.label">
        <h3 v-if="group.label" class="catalogue-heading">{{ group.label }}</h3>
        <ul :aria-label="group.label || undefined" role="list" class="catalogue" :class="`catalogue--${view}`">
          <li v-for="item in group.items" :key="item.id">
            <component :is="item.to ? RouterLink : 'button'" class="catalogue-card usx-btn"
              v-bind="item.to ? { to: item.to } : { type: 'button', 'aria-pressed': selectedId === item.id }"
              @click="!item.to && $emit('select', item.id)">
              <UIcon class="catalogue-card-icon" :name="item.icon" size="1.25em" aria-hidden="true" />
              <span class="catalogue-card-copy">
                <strong>{{ item.title }}</strong>
                <slot name="badge" :id="item.id" />
                <span v-if="item.description" class="catalogue-card-description">{{ item.description }}</span>
              </span>
            </component>
          </li>
        </ul>
      </template>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { RouterLink, type RouteLocationRaw } from "vue-router";
import UIcon from "../../skills/atoms/UIcon.vue";
import ListCardToggle from "../../skills/molecules/ListCardToggle.vue";

type CatalogueItem = { id: string; title: string; description: string; icon: string; to?: RouteLocationRaw };
const props = defineProps<{
  items?: CatalogueItem[];
  groups?: { label: string; items: CatalogueItem[] }[];
  filterLabel: string;
  viewLabel: string;
  emptyMessage: string;
  selectedId?: string;
  unavailable?: boolean;
  defaultView?: "cards" | "list";
  hideViewToggle?: boolean;
}>();
defineEmits<{ select: [id: string] }>();

const sections = computed(() => (props.groups ?? [{ label: "", items: props.items ?? [] }])
  .filter(group => group.items.length));
const query = defineModel<string>("query", { required: true });
const view = defineModel<"cards" | "list">("view", { default: () => "cards" });
if (props.defaultView && view.value === "cards") view.value = props.defaultView;
</script>

<style scoped>
.system-catalogue {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: var(--usx-spacing-sm);
  min-inline-size: 0;
  text-align: start;
}
.catalogue-heading { margin: var(--usx-spacing-sm) 0 0; font-size: var(--usx-font-size-lg); }
.catalogue-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--usx-spacing-sm);
}
.catalogue-actions .usx-btn { margin: 0; }
.catalogue-filter { box-sizing: border-box; inline-size: 100%; min-inline-size: 0; }
.catalogue {
  display: grid;
  gap: var(--usx-catalogue-gap);
  grid-template-columns: minmax(0, 1fr);
  min-inline-size: 0;
  list-style: none;
  padding: 0;
  margin: 0;
}
.catalogue > li { min-inline-size: 0; list-style: none; margin: 0; }
.catalogue--cards {
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 14rem), 1fr));
  grid-auto-rows: 1fr;
}
.catalogue-card.usx-btn {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  gap: var(--usx-spacing-xs);
  align-content: start;
  align-items: start;
  justify-items: stretch;
  box-sizing: border-box;
  inline-size: 100%;
  min-inline-size: 0;
  block-size: 100%;
  line-height: 1.5;
  margin: 0;
  padding: var(--usx-catalogue-card-padding);
  background: var(--usx-color-surface);
  border: 1px solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  text-align: start;
  text-decoration: none;
  white-space: normal;
  overflow-wrap: anywhere;
}
.catalogue-card:is(:hover, [aria-pressed="true"]) { border-color: var(--usx-color-primary); }
.system-catalogue :is(.usx-input, .usx-btn):focus {
  box-shadow: none;
}
.system-catalogue :is(.usx-input, .usx-btn):focus-visible {
  border-color: transparent;
  outline: var(--usx-border-width-thick) solid var(--usx-color-primary);
  outline-offset: calc(-1 * var(--usx-border-width-thick));
}
/* Use the Engineering catalogue icon footprint and center it on the title line. */
.catalogue-card-icon {
  grid-column: 1;
  grid-row: 1;
  inline-size: 1em;
  block-size: 1em;
  margin-block-start: 0.1em;
  color: var(--usx-color-on-surface);
}
.catalogue-card-icon :deep(.u-icon__glyph) { font-size: inherit; }
.catalogue-card-copy {
  grid-column: 2;
  grid-row: 1;
  display: grid;
  gap: var(--usx-spacing-xs);
  min-width: 0;
}
.catalogue-card-description { color: var(--usx-color-on-surface-muted); }
.catalogue--cards .catalogue-card {
  grid-template-columns: minmax(0, 1fr);
  text-align: center;
}
.catalogue--cards .catalogue-card-icon {
  justify-self: center;
  inline-size: 2.5rem;
  block-size: 2.5rem;
  margin: 0 0 var(--usx-spacing-xs);
  color: var(--usx-color-primary);
  background: var(--usx-color-surface-variant);
  border-radius: var(--usx-radius-sm);
}
.catalogue--cards .catalogue-card-copy { grid-column: 1; grid-row: 2; }
.catalogue--cards .catalogue-card-copy > :is(strong, .catalogue-card-description) {
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  overflow: hidden;
}
.catalogue--list .catalogue-card { padding-block: var(--usx-spacing-sm); }
</style>
