<template>
  <header class="global-toolbar">
    <!-- Left: Icon-only navigation -->
    <div class="global-toolbar__left">
      <button
        class="global-toolbar__tab global-toolbar__tab--nav"
        :disabled="sidebarDisabled"
        @click="handleSidebarToggle"
        :title="sidebarTitle"
      >
        <UIcon name="menu" class="global-toolbar__icon" />
      </button>
      <button
        class="global-toolbar__tab global-toolbar__tab--nav"
        @click="shell.toggleTabOrientation()"
        :title="
          shell.tabOrientation === 'horizontal'
            ? 'Switch to vertical tab layout'
            : 'Switch to horizontal tab layout'
        "
      >
        <UIcon
          :name="
            shell.tabOrientation === 'horizontal' ? 'swap_vert' : 'swap_horiz'
          "
          class="global-toolbar__icon"
        />
      </button>
      <button
        class="global-toolbar__tab global-toolbar__tab--nav"
        :class="{ 'global-toolbar__tab--active': route.path === '/' }"
        @click="navigate('/')"
        title="Dashboard"
      >
        <UIcon name="home" class="global-toolbar__icon" />
      </button>
      <button class="global-toolbar__tab global-toolbar__tab--nav"
        :class="{ 'global-toolbar__tab--active': route.path.includes('/documentation') }"
        @click="navigate('/documentation?tab=wiki')" title="Knowledge">
        <UIcon name="auto_stories" class="global-toolbar__icon" />
      </button>
      <button
        class="global-toolbar__tab global-toolbar__tab--nav"
        :class="{
          'global-toolbar__tab--active': route.path.includes('/workflow'),
        }"
        @click="navigate('/workflow?tab=mission-control')"
        title="Workflow"
      >
        <UIcon name="schedule" class="global-toolbar__icon" />
      </button>
      <button
        class="global-toolbar__tab global-toolbar__tab--nav"
        :class="{
          'global-toolbar__tab--active': route.path.includes('/ucode'),
        }"
        @click="navigate('/ucode')"
        title="uCode"
      >
        <UIcon name="grid_on" class="global-toolbar__icon" />
      </button>

    </div>

    <!-- Middle: always empty — surface tab navigation is now handled by SurfaceTabNav below -->
    <div class="global-toolbar__center"></div>

    <!-- Right: explicit global mode + display controls -->
    <div class="global-toolbar__right">
      <button v-if="settings.advancedView" type="button" class="usx-btn" aria-label="Developer Mode ON, turn off" title="Developer Mode ON — turn off (re-enable in User Settings)" @click="settings.setAdvancedView(false)"aria-pressed="true"><span>Developer</span><span aria-hidden="true">ON</span></button>
      <button
        class="global-toolbar__icon-only global-toolbar__sync-btn"
        title="Sync active (Dashboard)"
        @click="navigate('/')"
      >
        <span class="global-toolbar__sync-dot" />
        <UIcon name="sync" />
      </button>
      <button
        class="global-toolbar__icon-only global-toolbar__theme-toggle"
        :title="isDark ? 'Switch to light mode' : 'Switch to dark mode'"
        @click="toggleTheme"
      >
        <UIcon :name="isDark ? 'light_mode' : 'dark_mode'" />
      </button>
      <button
        class="global-toolbar__icon-only global-toolbar__settings-btn"
        :title="setupStories.hasOutstanding
          ? `Settings — ${setupStories.totalSteps} setup ${setupStories.totalSteps === 1 ? 'step' : 'steps'} to complete`
          : 'Settings'"
        :aria-label="setupStories.hasOutstanding
          ? `Settings, ${setupStories.totalSteps} setup ${setupStories.totalSteps === 1 ? 'step' : 'steps'} to complete`
          : 'Settings'"
        @click="navigate(setupStories.hasOutstanding
          ? '/system?tab=setup'
          : '/system?tab=preferences')"
      >
        <UIcon name="settings" />
        <UBadge
          v-if="setupStories.hasOutstanding"
          type="warning"
          size="xs"
          circle
          class="global-toolbar__setup-badge"
        >{{ setupStories.totalSteps }}</UBadge>
      </button>
    </div>
  </header>
</template>

<script setup lang="ts">
/**
 * @component GlobalToolbar
 * @description Consistent top toolbar across all surfaces.
 * Center is now always empty — surface tab navigation has been moved
 * to the SurfaceTabNav component rendered by each surface.
 * @category organisms
 */
import { lastSurfaceQuery, rememberSurface } from "../../stores/surfaceHistory";
import { computed, onMounted, watch } from "vue";
import { useRouter, useRoute } from "vue-router";
import { useShellStore } from "../../stores/shell";
import { useSettingsStore } from "../../stores/settings";
import UIcon from "../atoms/UIcon.vue";
import UBadge from "../atoms/UBadge.vue";
import { useSetupStoriesStore } from "../../stores/setupStories";

interface Props {
  chatMode?: string;
  sidebarOpen?: boolean;
}

const emit = defineEmits<{
  "toggle-chat": [];
  "toggle-sidebar": [];
}>();

const router = useRouter();
const route = useRoute();
const shell = useShellStore();
const settings = useSettingsStore();
const setupStories = useSetupStoriesStore();
onMounted(() => setupStories.refresh());

const isDark = computed(() => settings.themeMode === "dark");
const sidebarDisabled = computed(() => false);
const sidebarTitle = computed(() => "Finder");

function handleSidebarToggle() {
  emit("toggle-sidebar");
}

function toggleTheme() {
  settings.setThemeMode(isDark.value ? "light" : "dark");
}

watch(() => route.fullPath, () => rememberSurface(route.path, route.query), { immediate: true });

function navigate(path: string) {
  const target = router.resolve(path);
  const query = lastSurfaceQuery(target.path);
  // Reselecting the current surface goes home. Setup disappears once finished.
  if (target.path === route.path || !query.tab) return router.push(path);
  if (target.path === "/system" && query.tab === "setup" && !setupStories.hasOutstanding) {
    return router.push("/system?tab=identity");
  }
  return router.push({ path: target.path, query });
}
</script>

<style scoped>
.global-toolbar__sync-btn {
  position: relative;
}
.global-toolbar__settings-btn {
  position: relative;
}
.global-toolbar__setup-badge {
  position: absolute;
  inset-block-start: 0;
  inset-inline-end: 0;
  box-shadow: 0 0 0 var(--usx-border-width) var(--usx-color-surface);
  pointer-events: none;
}

.global-toolbar__sync-dot {
  position: absolute;
  top: 8px;
  right: 8px;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--usx-color-success);
  pointer-events: none;
}
</style>
