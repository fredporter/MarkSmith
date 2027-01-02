<template>
  <section class="wiki-review usx-prose usx-prose--full" aria-labelledby="wiki-review-title">
    <header class="wiki-review__header">
      <div>
        <h2 id="wiki-review-title">Global Knowledge — Wizard review queue</h2>
        <p>
          Users update the wiki by Submission; nightly-sprint enhancements land here too.
          Accepting stages a patch file for Wizard — no auto-merge, no commit,
          global-knowledge stays read-only until Wizard applies it.
        </p>
      </div>
      <button type="button" class="usx-btn" :disabled="loading" @click="load">
        <UIcon :name="loading ? 'sync' : 'refresh'" aria-hidden="true" /> Refresh
      </button>
    </header>

    <div class="wiki-review__filters" role="group" aria-label="Filter by status">
      <button
        v-for="option in FILTERS"
        :key="option.id"
        type="button"
        class="usx-btn"
        :class="{ 'wiki-review__filter--active': filter === option.id }"
        :aria-pressed="filter === option.id"
        @click="filter = option.id; load()"
      >
        {{ option.label }}
      </button>
    </div>

    <p v-if="error" role="alert" class="wiki-review__error">{{ error }}</p>
    <p v-else-if="loading" role="status">Loading review queue…</p>
    <p v-else-if="!submissions.length">Queue is clear. Nothing awaiting Wizard review.</p>

    <div v-else class="wiki-review__layout">
      <ul class="wiki-review__list">
        <li v-for="item in submissions" :key="item.id">
          <button
            type="button"
            class="wiki-review__item"
            :class="{ 'wiki-review__item--active': selected?.id === item.id }"
            @click="select(item)"
          >
            <span class="wiki-review__item-title">{{ item.title }}</span>
            <span class="wiki-review__item-meta">
              <UBadge :type="badgeType(item.status)" size="sm">{{ item.status }}</UBadge>
              <UBadge type="info" size="sm">{{ item.tier || item.checks?.tier || "published-cloud" }}</UBadge>
              {{ item.author }} · rev {{ item.revision }}
            </span>
            <code>{{ item.target }}</code>
          </button>
        </li>
      </ul>

      <article v-if="selected" class="wiki-review__detail">
        <h3>{{ selected.title }}</h3>
        <p class="wiki-review__meta">
          {{ selected.author }} → <code>{{ selected.target }}</code> ·
          {{ selected.checks?.tier_label || selected.tier }} · submitted {{ selected.created_at }}
        </p>
        <div class="usx-frontmatter-card" aria-label="Quality gate">
          <span class="usx-frontmatter-chip">
            Quality gate: {{ selected.checks?.passed ? "passed" : "failed" }}
          </span>
          <span v-for="tag in selected.checks?.tags || []" :key="tag" class="usx-frontmatter-chip">#{{ tag }}</span>
          <span v-for="link in selected.checks?.wiki_links || []" :key="link" class="usx-frontmatter-chip">[[{{ link }}]]</span>
        </div>
        <ul v-if="selected.checks?.errors?.length" class="wiki-review__errors">
          <li v-for="message in selected.checks.errors" :key="message">{{ message }}</li>
        </ul>
        <ul v-if="selected.checks?.warnings?.length" class="wiki-review__warnings">
          <li v-for="message in selected.checks.warnings" :key="message">{{ message }}</li>
        </ul>
        <pre class="wiki-review__body">{{ selected.body }}</pre>
        <p v-if="selected.review" class="wiki-review__meta">
          Last review: {{ selected.review.action }} by {{ selected.review.reviewer }} — {{ selected.review.note }}
        </p>
        <p v-if="selected.staged_patch" class="wiki-review__meta">
          Staged patch for Wizard: <code>{{ selected.staged_patch }}</code>
        </p>

        <label class="wiki-review__note">
          Review note (required to reject or request resubmit)
          <textarea v-model="note" rows="3" placeholder="What should change, or why this is accepted…" />
        </label>
        <div class="wiki-review__actions">
          <button type="button" class="usx-btn usx-btn--primary" :disabled="busy || !selected.checks?.passed" @click="act('accept')">
            Accept — stage patch
          </button>
          <button type="button" class="usx-btn" :disabled="busy || !note.trim()" @click="act('resubmit')">
            Request resubmit
          </button>
          <button type="button" class="usx-btn" :disabled="busy || !note.trim()" @click="act('reject')">
            Reject
          </button>
        </div>
        <p v-if="outcome" role="status">{{ outcome }}</p>
      </article>
    </div>
  </section>
</template>

<script setup lang="ts">
import { onMounted, ref } from "vue";
import UBadge from "../../skills/atoms/UBadge.vue";
import UIcon from "../../skills/atoms/UIcon.vue";

interface Submission {
  id: string; title: string; body?: string; target: string; author: string;
  tier?: string; status: string; revision: number; created_at: string;
  checks?: { passed: boolean; errors: string[]; warnings: string[]; tags: string[]; wiki_links: string[]; tier?: string; tier_label?: string };
  review?: { action: string; note: string; reviewer: string } | null;
  staged_patch?: string | null;
}

const FILTERS = [
  { id: "", label: "All" },
  { id: "pending", label: "Pending" },
  { id: "needs_changes", label: "Needs changes" },
  { id: "resubmit_requested", label: "Resubmit requested" },
  { id: "accepted", label: "Accepted" },
  { id: "rejected", label: "Rejected" },
];

const submissions = ref<Submission[]>([]);
const selected = ref<Submission | null>(null);
const filter = ref("pending");
const loading = ref(false);
const busy = ref(false);
const error = ref("");
const note = ref("");
const outcome = ref("");

function badgeType(status: string) {
  return status === "accepted" ? "success" : status === "rejected" ? "error" : "warning";
}

async function load() {
  loading.value = true;
  error.value = "";
  try {
    const query = filter.value ? `?status=${encodeURIComponent(filter.value)}` : "";
    const res = await fetch(`/api/docs/wiki/submissions${query}`);
    if (!res.ok) throw new Error(`Review queue returned ${res.status}`);
    submissions.value = (await res.json()).submissions ?? [];
    if (selected.value && !submissions.value.some((item) => item.id === selected.value?.id)) {
      selected.value = null;
    }
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "Review queue unavailable";
  } finally {
    loading.value = false;
  }
}

async function select(item: Submission) {
  outcome.value = "";
  note.value = "";
  try {
    const res = await fetch(`/api/docs/wiki/submissions/${encodeURIComponent(item.id)}`);
    selected.value = res.ok ? await res.json() : item;
  } catch {
    selected.value = item;
  }
}

async function act(action: "accept" | "reject" | "resubmit") {
  if (!selected.value) return;
  busy.value = true;
  outcome.value = "";
  try {
    const res = await fetch(`/api/docs/wiki/submissions/${encodeURIComponent(selected.value.id)}/review`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action, note: note.value, reviewer: "Wizard" }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || `Review returned ${res.status}`);
    selected.value = data;
    outcome.value = action === "accept"
      ? `Accepted. Patch staged at ${data.staged_patch} for Wizard to apply — nothing merged or committed.`
      : action === "reject" ? "Rejected with note." : "Resubmit requested with note.";
    note.value = "";
    await load();
  } catch (cause) {
    outcome.value = cause instanceof Error ? cause.message : "Review action failed";
  } finally {
    busy.value = false;
  }
}

onMounted(load);
</script>

<style scoped>
.wiki-review { display: flex; flex-direction: column; gap: var(--usx-spacing-md); box-sizing: border-box; inline-size: min(100%, 96rem); margin-inline: auto; padding: var(--usx-spacing-lg); font-family: var(--usx-font-family-sans); }
.wiki-review__header { display: flex; flex-wrap: wrap; align-items: start; justify-content: space-between; gap: var(--usx-spacing-md); }
.wiki-review__header h2 { margin-block: 0 var(--usx-spacing-xs); }
.wiki-review__header p { max-inline-size: var(--usx-prose-width); color: var(--usx-color-on-surface-muted); }
.wiki-review__filters, .wiki-review__actions { display: flex; flex-wrap: wrap; gap: var(--usx-spacing-sm); }
.wiki-review__filter--active { border-color: var(--usx-color-primary); color: var(--usx-color-primary); }
.wiki-review__error, .wiki-review__errors { color: var(--usx-color-danger); }
.wiki-review__warnings { color: var(--usx-color-warning); }
.wiki-review__layout { display: grid; grid-template-columns: minmax(16rem, 24rem) 1fr; gap: var(--usx-spacing-md); align-items: start; }
.wiki-review__list { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: var(--usx-spacing-sm); }
.wiki-review__item { display: flex; flex-direction: column; gap: var(--usx-spacing-xs); inline-size: 100%; padding: var(--usx-spacing-md); border: var(--usx-border-width) solid var(--usx-color-border); border-radius: var(--usx-radius-md); background: var(--usx-color-surface); color: var(--usx-color-on-surface); text-align: start; cursor: pointer; font-family: var(--usx-font-family-sans); }
.wiki-review__item--active { border-color: var(--usx-color-primary); background: var(--usx-color-surface-hover); }
.wiki-review__item-title { font-weight: var(--usx-font-weight-semibold); }
.wiki-review__item-meta { display: flex; flex-wrap: wrap; align-items: center; gap: var(--usx-spacing-xs); color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-sm); }
.wiki-review__detail { display: flex; flex-direction: column; gap: var(--usx-spacing-sm); padding: var(--usx-spacing-md); border: var(--usx-border-width) solid var(--usx-color-border); border-radius: var(--usx-radius-md); background: var(--usx-color-surface); }
.wiki-review__detail h3 { margin: 0; }
.wiki-review__meta { color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-sm); }
.wiki-review__body { max-block-size: 24rem; overflow: auto; padding: var(--usx-spacing-md); border-radius: var(--usx-radius-sm); background: var(--usx-color-background); font-family: var(--usx-font-family-mono); font-size: var(--usx-font-size-sm); white-space: pre-wrap; overflow-wrap: anywhere; }
.wiki-review__note { display: flex; flex-direction: column; gap: var(--usx-spacing-xs); font-size: var(--usx-font-size-sm); }
.wiki-review__note textarea { padding: var(--usx-spacing-sm); border: var(--usx-border-width) solid var(--usx-color-border); border-radius: var(--usx-radius-sm); background: var(--usx-color-background); color: var(--usx-color-on-surface); font-family: var(--usx-font-family-sans); }
@media (max-width: 60rem) { .wiki-review__layout { grid-template-columns: 1fr; } }
</style>
