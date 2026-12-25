<template>
  <section class="space-cogsocial" aria-labelledby="space-cogsocial-heading">
    <div class="space-cogsocial__intro">
      <h3 id="space-cogsocial-heading">CogSocial</h3>
      <p>
        CogSocial social config per Space. Drafts only — nothing here
        schedules or publishes. Secrets are presence-only via the
        Snackbar Secret Store; values never show.
      </p>
    </div>

    <p v-if="loading" role="status">Loading CogSocial status…</p>
    <p v-else-if="error" role="alert" class="space-cogsocial__error">{{ error }}</p>

    <template v-else-if="status">
      <p v-if="!status.applicable" role="status">{{ status.reason }}</p>
      <p v-else role="status">
        CogSocial {{ status.installed ? "installed" : "not installed" }} on
        this host. Channels and connections are configured per Space in
        Feedmachine Social; this tab reports each Space's secret presence.
      </p>

      <div class="space-cogsocial__roster">
        <article
          v-for="space in visibleSpaces"
          :key="space.id"
          class="space-cogsocial__card"
        >
          <div class="space-cogsocial__copy">
            <strong>{{ space.name }}</strong>
            <span>{{ space.mode }}</span>
          </div>
          <dl class="space-cogsocial__secrets">
            <template v-for="(present, kind) in space.secrets" :key="kind">
              <dt>{{ kind }}</dt>
              <dd>{{ present === null ? "unknown" : present ? "present" : "missing" }}</dd>
            </template>
          </dl>
        </article>
      </div>

      <div class="space-cogsocial__actions">
        <RouterLink class="usx-btn" to="/feeds?section=social">
          <UIcon name="share" /> Open Feedmachine Social
        </RouterLink>
        <button type="button" class="usx-btn" :disabled="loading" @click="refresh">
          <UIcon name="refresh" /> Re-check
        </button>
      </div>
    </template>
  </section>
</template>

<script setup lang="ts">
/**
 * Space > CogSocial config tab (Fred, 2026-12-25, "if applicable").
 * CogSocial is the Linux/Dell social lane, drafts-only; on macOS the
 * tab says so honestly and still shows per-Space CogSend secret
 * presence. everland (Developer Mode) hides with the other dev
 * settings when Developer Mode is off.
 */
import { computed, onMounted, ref } from "vue";
import { UCORE_BASE } from "../../api/base";
import UIcon from "../../skills/atoms/UIcon.vue";

const props = withDefaults(defineProps<{ developerMode?: boolean }>(), {
  developerMode: false,
});

interface CogSocialStatus {
  applicable: boolean;
  hosted_on: string;
  reason: string | null;
  installed: boolean;
  drafts_only: boolean;
  spaces: Array<{
    id: string;
    name: string;
    mode: string;
    secrets: Record<string, boolean | null>;
  }>;
}

const loading = ref(true);
const error = ref("");
const status = ref<CogSocialStatus | null>(null);
const visibleSpaces = computed(() =>
  (status.value?.spaces ?? []).filter(
    (space) => space.mode !== "Developer Mode" || props.developerMode,
  ),
);

async function refresh() {
  loading.value = true;
  error.value = "";
  try {
    const response = await fetch(`${UCORE_BASE}/api/system/space/cogsocial`);
    if (!response.ok) throw new Error(`CogSocial status failed (${response.status}).`);
    status.value = await response.json();
  } catch (failure) {
    error.value = failure instanceof Error ? failure.message : "Could not load CogSocial status.";
  } finally {
    loading.value = false;
  }
}

onMounted(refresh);
</script>

<style scoped>
.space-cogsocial {
  display: grid;
  gap: var(--usx-spacing-md);
  min-width: 0;
}
.space-cogsocial__intro {
  display: grid;
  gap: var(--usx-spacing-xs);
  min-width: 0;
}
.space-cogsocial h3,
.space-cogsocial p {
  margin: 0;
}
.space-cogsocial__intro p,
.space-cogsocial__copy span {
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
}
.space-cogsocial__error {
  color: var(--usx-color-danger);
}
.space-cogsocial__roster {
  display: grid;
  gap: var(--usx-spacing-sm);
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 16rem), 1fr));
  min-width: 0;
}
.space-cogsocial__card {
  display: grid;
  gap: var(--usx-spacing-sm);
  min-width: 0;
  padding: var(--usx-card-padding);
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  background: var(--usx-color-surface-variant);
}
.space-cogsocial__copy {
  display: grid;
  gap: var(--usx-spacing-xs);
  min-width: 0;
}
.space-cogsocial__secrets {
  display: grid;
  grid-template-columns: auto 1fr;
  gap: var(--usx-spacing-xs) var(--usx-spacing-md);
  margin: 0;
  font-size: var(--usx-font-size-sm);
}
.space-cogsocial__secrets dd {
  margin: 0;
}
.space-cogsocial__actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--usx-spacing-sm);
}
</style>
