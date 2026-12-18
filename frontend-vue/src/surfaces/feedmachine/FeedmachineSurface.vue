<template>
  <div
    class="surface"
    :class="{ 'surface--tab-nav-vertical': shell.tabOrientation === 'vertical' }"
  >
    <SurfaceTabNav
      :model-value="section"
      :tabs="FEEDMACHINE_TABS"
      :orientation="shell.tabOrientation"
      @update:model-value="selectSection($event as FeedmachineSection)"
      @toggle-orientation="shell.toggleTabOrientation()"
    />
    <div class="surface__content feedmachine-content">
      <UsxTopRow
        title="Feedmachine"
        kicker="Feedmachine"
        :description="descriptions[section]"
        :view="showViewToggle ? viewMode : undefined"
        view-label="Workspace and dispatch list or card view"
        @update:view="viewMode = $event"
      />

      <FeedsPanel v-if="section === 'feeds'" />

      <section v-else-if="section === 'interests'" class="feedmachine-section">
        <InterestsSettingsPanel />
      </section>

      <section v-else-if="section === 'workspaces'" class="feedmachine-section"
        aria-labelledby="feedmachine-workspaces-heading">
        <div class="feedmachine-section__intro">
          <h3 id="feedmachine-workspaces-heading">Workspaces</h3>
          <p>
            Workspaces are owned by Feedmachine. Settings below write to the
            selected workspace; user and workspace secrets stay in separate lists.
          </p>
        </div>
        <div class="feedmachine-workspaces" :class="`feedmachine-workspaces--${viewMode}`">
          <article v-for="workspace in FEEDMACHINE_WORKSPACES" :key="workspace.name"
            class="feedmachine-workspace">
            <div class="feedmachine-workspace__copy">
              <strong>{{ workspace.name }}</strong>
              <span>{{ workspace.note }}</span>
            </div>
            <span class="feedmachine-workspace__mode">{{ workspace.mode }}</span>
          </article>
        </div>
        <SocialConnectPanel />
      </section>

      <section v-else-if="section === 'social'" class="feedmachine-section"
        aria-labelledby="feedmachine-social-heading">
        <div class="feedmachine-carousel" aria-label="Carousel rule">
          <div class="feedmachine-section__intro">
            <h3 id="feedmachine-social-heading">Social carousel</h3>
            <p>
              Feed item media is an ordered carousel: slide order is preserved
              as authored, up to {{ CAROUSEL_MAX_SLIDES }} slides per post.
              Pick and order media in the publication feed below.
            </p>
          </div>
          <ol class="feedmachine-carousel__slides">
            <li v-for="slide in CAROUSEL_MAX_SLIDES" :key="slide">{{ slide }}</li>
          </ol>
        </div>
        <SocialDashboardPanel />
      </section>

      <DispatchPanel v-else :view-mode="viewMode" />
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * Feedmachine surface: the canonical home for feeds, interests,
 * workspaces, social and dispatch. Existing panels are reused as-is —
 * FeedsPanel (workflow), InterestsSettingsPanel and SocialConnectPanel
 * (system), SocialDashboardPanel (dashboard) — so no logic is duplicated
 * and their APIs stay Feedmachine-owned.
 */
import { computed, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useShellStore } from "../../stores/shell";
import SurfaceTabNav from "../../skills/molecules/SurfaceTabNav.vue";
import UsxTopRow from "../../skills/molecules/UsxTopRow.vue";
import FeedsPanel from "../workflow/panels/FeedsPanel.vue";
import InterestsSettingsPanel from "../system/InterestsSettingsPanel.vue";
import SocialConnectPanel from "../system/SocialConnectPanel.vue";
import SocialDashboardPanel from "../dashboard/SocialDashboardPanel.vue";
import DispatchPanel from "./panels/DispatchPanel.vue";
import {
  CAROUSEL_MAX_SLIDES,
  FEEDMACHINE_TABS,
  FEEDMACHINE_WORKSPACES,
  resolveFeedmachineSection,
  type FeedmachineSection,
} from "./sections";

const route = useRoute();
const router = useRouter();
const shell = useShellStore();
const viewMode = ref<"list" | "cards">("list");

const section = computed<FeedmachineSection>(() =>
  resolveFeedmachineSection(route.query.section, route.query.tab),
);

/** Feeds and Social panels carry their own view toggles; do not double up. */
const showViewToggle = computed(
  () => section.value === "workspaces" || section.value === "dispatch",
);

const descriptions: Record<FeedmachineSection, string> = {
  feeds: "Incoming and outgoing feeds, normalised by Feedmachine.",
  interests: "Your interest digest, sources and budgets.",
  workspaces: "Feedmachine-owned workspaces and their settings.",
  social: "Publish from one workspace; carousels keep their order.",
  dispatch: "Ephemeral interactive stories and their responses.",
};

function selectSection(next: FeedmachineSection) {
  if (next === section.value && route.query.section === next) return;
  void router.replace({
    path: "/feeds",
    query: { ...route.query, section: next, tab: undefined },
    hash: route.hash,
  });
}
</script>

<style scoped>
.feedmachine-content {
  display: grid;
  gap: var(--usx-spacing-md);
  align-content: start;
  min-width: 0;
  padding: var(--usx-spacing-md);
}
.feedmachine-section {
  display: grid;
  gap: var(--usx-spacing-md);
  min-width: 0;
}
.feedmachine-section__intro {
  display: grid;
  gap: var(--usx-spacing-xs);
  min-width: 0;
}
.feedmachine-section__intro h3,
.feedmachine-section__intro p {
  margin: 0;
}
.feedmachine-section__intro p {
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
}
.feedmachine-workspaces {
  display: grid;
  gap: var(--usx-spacing-sm);
  min-width: 0;
}
.feedmachine-workspaces--cards {
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 16rem), 1fr));
}
.feedmachine-workspace {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--usx-spacing-sm);
  min-width: 0;
  padding: var(--usx-card-padding);
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  background: var(--usx-color-surface-variant);
}
.feedmachine-workspace__copy {
  display: grid;
  gap: var(--usx-spacing-xs);
  flex: 1 1 12rem;
  min-width: 0;
}
.feedmachine-workspace__copy strong,
.feedmachine-workspace__copy span {
  overflow-wrap: anywhere;
}
.feedmachine-workspace__copy span,
.feedmachine-workspace__mode {
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
}
.feedmachine-carousel {
  display: grid;
  gap: var(--usx-spacing-sm);
  min-width: 0;
  padding: var(--usx-card-padding);
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  background: var(--usx-color-surface-variant);
}
.feedmachine-carousel__slides {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 3rem), 1fr));
  gap: var(--usx-spacing-xs);
  margin: 0;
  padding: 0;
  list-style: none;
}
.feedmachine-carousel__slides li {
  display: grid;
  place-items: center;
  min-width: 0;
  min-height: var(--usx-touch-min);
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-sm);
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
}
</style>
