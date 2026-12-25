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
        view-label="Dispatch list or card view"
        @update:view="viewMode = $event"
      />

      <FeedsPanel v-if="section === 'feeds'" />

      <section v-else-if="section === 'interests'" class="feedmachine-section">
        <InterestsSettingsPanel />
      </section>

      <section v-else-if="section === 'social'" class="feedmachine-section"
        aria-labelledby="feedmachine-social-heading">
        <div class="feedmachine-section__intro">
          <h3 id="feedmachine-social-heading">Social</h3>
          <p>
            CogSend workspaces, channels, drafts and scheduling, owned by
            Feedmachine. Carousels keep authored order, up to
            {{ CAROUSEL_MAX_SLIDES }} slides per post.
          </p>
        </div>
        <CogSendPanel />
        <SocialDashboardPanel />
      </section>

      <DispatchPanel v-else :view-mode="viewMode" />
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * Feedmachine surface: the canonical home for feeds, interests, social
 * and dispatch. Existing panels are reused as-is — FeedsPanel
 * (workflow), InterestsSettingsPanel (system), SocialDashboardPanel
 * (dashboard) — so no logic is duplicated and their APIs stay
 * Feedmachine-owned. Workspace settings moved to System > Workspace
 * (entry 55); the router redirects the old links there.
 */
import { computed, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useShellStore } from "../../stores/shell";
import SurfaceTabNav from "../../skills/molecules/SurfaceTabNav.vue";
import UsxTopRow from "../../skills/molecules/UsxTopRow.vue";
import FeedsPanel from "../workflow/panels/FeedsPanel.vue";
import InterestsSettingsPanel from "../system/InterestsSettingsPanel.vue";
import SocialDashboardPanel from "../dashboard/SocialDashboardPanel.vue";
import CogSendPanel from "./panels/CogSendPanel.vue";
import DispatchPanel from "./panels/DispatchPanel.vue";
import {
  CAROUSEL_MAX_SLIDES,
  FEEDMACHINE_TABS,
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
const showViewToggle = computed(() => section.value === "dispatch");

const descriptions: Record<FeedmachineSection, string> = {
  feeds: "Incoming and outgoing feeds, normalised by Feedmachine.",
  interests: "Your interest digest, sources and budgets.",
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
</style>
