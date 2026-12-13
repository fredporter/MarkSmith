<template>
  <Teleport to="body">
    <div v-if="visible" class="scraper-overlay" @click.self="emit('cancel')">
      <div class="scraper-modal" role="dialog" aria-modal="true">
        <!-- Header -->
        <div class="scraper-modal__header">
          <div class="scraper-modal__title">
            <UIcon name="language" />
            <span>Open in Bangle?</span>
          </div>
          <button class="scraper-modal__close" @click="emit('cancel')">
            <UIcon name="close" />
          </button>
        </div>

        <!-- Card preview -->
        <div class="scraper-modal__preview">
          <div class="scraper-modal__site">
            <UIcon name="public" />
            <span>{{ siteLabel }}</span>
          </div>
          <div class="scraper-modal__card-title">{{ card.title }}</div>
          <div v-if="card.description" class="scraper-modal__card-desc">
            {{ card.description }}
          </div>
          <div v-if="card.tags?.length" class="scraper-modal__tags">
            <span
              v-for="tag in card.tags"
              :key="tag"
              class="scraper-modal__tag"
            >
              {{ tag }}
            </span>
          </div>
          <a
            :href="card.url"
            target="_blank"
            rel="noopener"
            class="scraper-modal__url"
          >
            <UIcon name="open_in_new" />
            Open original: {{ card.url }}
          </a>
          <p v-if="error" role="alert" class="scraper-modal__notice scraper-modal__notice--error">
            {{ error }}
          </p>
          <p v-else-if="scrapeFailed" class="scraper-modal__notice">
            The page content could not be fetched — a document with the source
            link and summary will be saved instead.
          </p>
        </div>

        <!-- Loading state -->
        <div v-if="loading" class="scraper-modal__loading">
          <UIcon name="sync" />
          <span>Creating research document…</span>
        </div>

        <!-- Actions -->
        <div v-else class="scraper-modal__actions">
          <button
            class="scraper-modal__btn scraper-modal__btn--primary"
            @click="openInMarkdown"
          >
            <UIcon name="edit_note" />
            Open in Bangle
          </button>
          <button class="scraper-modal__btn" @click="emit('cancel')">
            Cancel
          </button>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { useRouter } from "vue-router";
import UIcon from "../../atoms/UIcon.vue";
import { useWorkspaceStore } from "../../../stores/workspace";
import { useWorkflowStore } from "../../../stores/workflow";
import {
  defaultResearchToBangleDeps,
  openResearchCardInBangle,
  type ResearchToBangleResult,
} from "../../../utils/researchToBangle";
import { fetchScrape } from "../../../utils/webScraper";

interface CardData {
  title: string;
  description: string;
  url: string;
  tags?: string[];
}

const props = defineProps<{ card: CardData; visible: boolean }>();
const emit = defineEmits<{ cancel: []; opened: [result: ResearchToBangleResult] }>();

const router = useRouter();
const ws = useWorkspaceStore();
const workflow = useWorkflowStore();
const loading = ref(false);
const error = ref("");
const scrapeFailed = ref(false);

watch(
  () => props.visible,
  (visible) => {
    if (visible) {
      error.value = "";
      scrapeFailed.value = false;
    }
  },
);

const siteLabel = computed(() => {
  try {
    return new URL(props.card.url).hostname.replace(/^www\./, "");
  } catch {
    return props.card.url;
  }
});

async function openInMarkdown() {
  loading.value = true;
  error.value = "";
  try {
    const result = await openResearchCardInBangle(
      props.card,
      defaultResearchToBangleDeps({ workspace: ws, workflow, router, fetchScrapeOverride: fetchScrape }),
    );
    scrapeFailed.value = result.scrapeFailed;
    emit("opened", result);
  } catch (exc) {
    error.value = exc instanceof Error ? exc.message : "Research document could not be created";
  } finally {
    loading.value = false;
  }
}
</script>

<style scoped>
.scraper-overlay {
  position: fixed;
  inset: 0;
  background-color: color-mix(in srgb, var(--usx-color-scrim) 50%, transparent);
  z-index: 2000;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: var(--usx-spacing-lg);
}

.scraper-modal {
  background-color: var(--usx-color-surface);
  border: 1px solid var(--usx-color-border);
  border-radius: var(--usx-radius-lg);
  box-shadow: 0 16px 48px color-mix(in srgb, var(--usx-color-scrim) 25%, transparent);
  width: 100%;
  max-width: 480px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

/* ─── Header ──────────────────────────────────────────────────── */

.scraper-modal__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: var(--usx-spacing-md) var(--usx-spacing-lg);
  border-bottom: 1px solid var(--usx-color-border);
  background-color: var(--usx-color-surface-variant);
}

.scraper-modal__title {
  display: flex;
  align-items: center;
  gap: var(--usx-spacing-sm);
  font-size: var(--usx-font-size-base);
  font-weight: var(--usx-font-weight-semibold);
  color: var(--usx-color-on-surface);
}

.scraper-modal__close {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border: none;
  background: transparent;
  cursor: pointer;
  border-radius: var(--usx-radius-sm);
  color: var(--usx-color-on-surface-muted);
}

.scraper-modal__close:hover {
  background-color: var(--usx-color-border);
  color: var(--usx-color-on-surface);
}

/* ─── Preview ─────────────────────────────────────────────────── */

.scraper-modal__preview {
  padding: var(--usx-spacing-lg);
  display: flex;
  flex-direction: column;
  gap: var(--usx-spacing-sm);
}

.scraper-modal__site {
  display: flex;
  align-items: center;
  gap: var(--usx-spacing-xs);
  font-size: var(--usx-font-size-xs);
  color: var(--usx-color-on-surface-muted);
}

.scraper-modal__card-title {
  font-size: var(--usx-font-size-lg);
  font-weight: var(--usx-font-weight-semibold);
  color: var(--usx-color-on-surface);
  line-height: 1.3;
}

.scraper-modal__card-desc {
  font-size: var(--usx-font-size-sm);
  color: var(--usx-color-on-surface-muted);
  line-height: 1.5;
}

.scraper-modal__tags {
  display: flex;
  flex-wrap: wrap;
  gap: var(--usx-spacing-xs);
}

.scraper-modal__tag {
  padding: 2px var(--usx-spacing-sm);
  border-radius: var(--usx-radius-full);
  background-color: color-mix(in srgb, var(--usx-color-info) 12%, transparent);
  color: var(--usx-color-info);
  font-size: var(--usx-font-size-xs);
}

.scraper-modal__url {
  display: flex;
  align-items: center;
  gap: var(--usx-spacing-xs);
  font-size: var(--usx-font-size-xs);
  color: var(--usx-color-primary);
  text-decoration: none;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.scraper-modal__url:hover {
  text-decoration: underline;
}

.scraper-modal__notice {
  margin: 0;
  font-size: var(--usx-font-size-sm);
  line-height: 1.5;
  color: var(--usx-color-on-surface-muted);
}

.scraper-modal__notice--error {
  color: var(--usx-color-danger);
}

/* ─── Loading ─────────────────────────────────────────────────── */

.scraper-modal__loading {
  display: flex;
  align-items: center;
  gap: var(--usx-spacing-sm);
  padding: var(--usx-spacing-md) var(--usx-spacing-lg);
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
  border-top: 1px solid var(--usx-color-border);
}

/* ─── Actions ─────────────────────────────────────────────────── */

.scraper-modal__actions {
  display: flex;
  gap: var(--usx-spacing-sm);
  padding: var(--usx-spacing-md) var(--usx-spacing-lg);
  border-top: 1px solid var(--usx-color-border);
}

.scraper-modal__btn {
  display: flex;
  align-items: center;
  gap: var(--usx-spacing-xs);
  padding: var(--usx-spacing-sm) var(--usx-spacing-lg);
  border: 1px solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  background-color: var(--usx-color-surface-variant);
  color: var(--usx-color-on-surface);
  font-size: var(--usx-font-size-sm);
  font-family: var(--usx-font-family-sans);
  cursor: pointer;
  transition: all 150ms ease;
}

.scraper-modal__btn:hover {
  background-color: var(--usx-color-border);
}

.scraper-modal__btn--primary {
  background-color: var(--usx-color-primary);
  border-color: var(--usx-color-primary);
  color: white;
  flex: 1;
}

.scraper-modal__btn--primary:hover {
  background-color: var(--usx-color-primary-hover);
}
</style>
