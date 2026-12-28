<template>
  <section class="space-settings" aria-labelledby="space-settings-heading">
    <div class="space-settings__intro">
      <h3 id="space-settings-heading">Spaces</h3>
      <p>
        Spaces are owned by FeedMachine. Settings below write to the
        selected Space; user and Space secrets stay in separate lists.
      </p>
    </div>

    <SurfaceTabNav v-model="configTab" :tabs="SPACE_CONFIG_TABS" />

    <template v-if="configTab === 'spaces'">
      <div class="space-settings__roster">
        <article
          v-for="space in visibleSpaces"
          :key="space.id"
          class="space-settings__card"
        >
          <div class="space-settings__copy">
            <strong>{{ space.name }}</strong>
            <span>{{ space.note }}</span>
          </div>
          <span class="space-settings__mode">{{ space.mode }}</span>
        </article>
      </div>
      <SocialConnectPanel :developer-mode="developerMode" />
    </template>

    <SpaceTailscalePanel v-else-if="configTab === 'tailscale'" />
    <SpaceCogSocialPanel v-else-if="configTab === 'cogsocial'" :developer-mode="developerMode" />
  </section>
</template>

<script setup lang="ts">
/**
 * Space settings, rendered in place under System > Space (Fred,
 * 2026-12-25, entry 55; Workspace became Space the same day). Spaces:
 * wonderland (fredporter) and agentdigital (fitzroysttheatre) are
 * User; everland (wizard) appears only in Developer Mode, so user
 * and developer Space settings stay mutually hidden. Config tabs:
 * Spaces, Tailscale, CogSocial.
 */
import { computed, ref } from "vue";
import { useSettingsStore } from "../../../stores/settings";
import SocialConnectPanel from "../../system/SocialConnectPanel.vue";
import SpaceCogSocialPanel from "../../system/SpaceCogSocialPanel.vue";
import SpaceTailscalePanel from "../../system/SpaceTailscalePanel.vue";
import SurfaceTabNav, { type TabDef } from "../../../skills/molecules/SurfaceTabNav.vue";
import { SPACES } from "../sections";

const SPACE_CONFIG_TABS: TabDef[] = [
  { id: "spaces", label: "Spaces", icon: "workspaces" },
  { id: "tailscale", label: "Tailscale", icon: "hub" },
  { id: "cogsocial", label: "CogSocial", icon: "share" },
];

const preferences = useSettingsStore();
const developerMode = computed(() => preferences.advancedView);
const visibleSpaces = computed(() =>
  SPACES.filter(
    (space) => space.mode !== "Developer Mode" || developerMode.value,
  ),
);
const configTab = ref("spaces");
</script>

<style scoped>
.space-settings {
  display: grid;
  gap: var(--usx-spacing-md);
  min-width: 0;
}
.space-settings__intro {
  display: grid;
  gap: var(--usx-spacing-xs);
  min-width: 0;
}
.space-settings__intro h3,
.space-settings__intro p {
  margin: 0;
}
.space-settings__intro p {
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
}
.space-settings__roster {
  display: grid;
  gap: var(--usx-spacing-sm);
  /* Two columns (Fred, 2026-12-28), one when narrow. */
  grid-template-columns: repeat(2, minmax(0, 1fr));
  min-width: 0;
}
@media (max-width: 48rem) {
  .space-settings__roster {
    grid-template-columns: minmax(0, 1fr);
  }
}
.space-settings__card {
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
.space-settings__copy {
  display: grid;
  gap: var(--usx-spacing-xs);
  flex: 1 1 12rem;
  min-width: 0;
}
.space-settings__copy strong,
.space-settings__copy span {
  overflow-wrap: break-word;
}
.space-settings__copy span,
.space-settings__mode {
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
}
</style>
