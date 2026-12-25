<template>
  <section class="workspace-settings" aria-labelledby="workspace-settings-heading">
    <div class="workspace-settings__intro">
      <h3 id="workspace-settings-heading">Workspaces</h3>
      <p>
        Workspaces are owned by Feedmachine. Settings below write to the
        selected workspace; user and workspace secrets stay in separate lists.
      </p>
    </div>
    <div class="workspace-settings__roster">
      <article
        v-for="workspace in visibleWorkspaces"
        :key="workspace.name"
        class="workspace-settings__card"
      >
        <div class="workspace-settings__copy">
          <strong>{{ workspace.name }}</strong>
          <span>{{ workspace.note }}</span>
        </div>
        <span class="workspace-settings__mode">{{ workspace.mode }}</span>
      </article>
    </div>
    <SocialConnectPanel :developer-mode="developerMode" />
  </section>
</template>

<script setup lang="ts">
/**
 * Feedmachine workspace settings, rendered in place under
 * System > Workspace (Fred, 2026-12-25, entry 55). This is the one
 * settings surface: Feedmachine's old Workspaces section is gone and
 * its links redirect here. The roster and the SocialConnectPanel
 * controls are the existing Feedmachine-owned pieces, reused as-is.
 *
 * Three workspaces only: fredporter and fitzroysttheatre (User);
 * wizard appears only in Developer Mode, so user and developer
 * workspace settings stay mutually hidden.
 */
import { computed } from "vue";
import { useSettingsStore } from "../../../stores/settings";
import SocialConnectPanel from "../../system/SocialConnectPanel.vue";
import { FEEDMACHINE_WORKSPACES } from "../sections";

const preferences = useSettingsStore();
const developerMode = computed(() => preferences.advancedView);
const visibleWorkspaces = computed(() =>
  FEEDMACHINE_WORKSPACES.filter(
    (workspace) => workspace.mode !== "Developer Mode" || developerMode.value,
  ),
);
</script>

<style scoped>
.workspace-settings {
  display: grid;
  gap: var(--usx-spacing-md);
  min-width: 0;
}
.workspace-settings__intro {
  display: grid;
  gap: var(--usx-spacing-xs);
  min-width: 0;
}
.workspace-settings__intro h3,
.workspace-settings__intro p {
  margin: 0;
}
.workspace-settings__intro p {
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
}
.workspace-settings__roster {
  display: grid;
  gap: var(--usx-spacing-sm);
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 16rem), 1fr));
  min-width: 0;
}
.workspace-settings__card {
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
.workspace-settings__copy {
  display: grid;
  gap: var(--usx-spacing-xs);
  flex: 1 1 12rem;
  min-width: 0;
}
.workspace-settings__copy strong,
.workspace-settings__copy span {
  overflow-wrap: anywhere;
}
.workspace-settings__copy span,
.workspace-settings__mode {
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
}
</style>
