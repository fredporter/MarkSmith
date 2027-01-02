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
        class="global-toolbar__tab global-toolbar__tab--nav global-toolbar__collapse"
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
      <button class="global-toolbar__tab global-toolbar__tab--nav global-toolbar__collapse"
        :class="{ 'global-toolbar__tab--active': route.path.includes('/documentation') }"
        @click="navigate('/documentation?tab=wiki')" title="Knowledge">
        <UIcon name="auto_stories" class="global-toolbar__icon" />
      </button>
      <button
        class="global-toolbar__tab global-toolbar__tab--nav global-toolbar__collapse"
        :class="{
          'global-toolbar__tab--active': route.path.includes('/workflow'),
        }"
        @click="navigate('/workflow?tab=mission-control')"
        title="Workflow"
      >
        <UIcon name="schedule" class="global-toolbar__icon" />
      </button>
      <button v-if="!settings.advancedView" class="global-toolbar__tab global-toolbar__tab--nav global-toolbar__collapse"
        :class="{ 'global-toolbar__tab--active': route.path.includes('/decisions') }"
        @click="navigate('/decisions')" title="Decisions">
        <UIcon name="balance" class="global-toolbar__icon" />
      </button>
      <button v-if="!settings.advancedView" class="global-toolbar__tab global-toolbar__tab--nav global-toolbar__collapse"
        :class="{ 'global-toolbar__tab--active': route.path.includes('/meals') }"
        @click="navigate('/meals')" title="Meals">
        <UIcon name="restaurant" class="global-toolbar__icon" />
      </button>
      <button
        class="global-toolbar__tab global-toolbar__tab--nav global-toolbar__collapse"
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
      <UsxToggle
        v-if="settings.advancedView"
        class="global-toolbar__collapse"
        :model-value="true"
        on-label="DEV"
        aria-label="Developer Mode ON, turn off"
        title="Developer Mode ON — turn off (re-enable in User Settings)"
        @update:model-value="settings.setAdvancedView(false)"
      />
      <button
        class="global-toolbar__icon-only global-toolbar__sync-btn global-toolbar__collapse"
        title="Sync active (Dashboard)"
        @click="navigate('/')"
      >
        <span class="global-toolbar__sync-dot" />
        <UIcon name="sync" />
      </button>
      <button
        class="global-toolbar__icon-only global-toolbar__theme-toggle global-toolbar__collapse"
        :title="isDark ? 'Switch to light mode' : 'Switch to dark mode'"
        @click="toggleTheme"
      >
        <UIcon :name="isDark ? 'light_mode' : 'dark_mode'" />
      </button>
      <div class="global-toolbar__overflow-anchor">
        <button
          type="button"
          class="global-toolbar__icon-only global-toolbar__more-btn"
          title="More navigation"
          aria-label="More navigation"
          aria-haspopup="menu"
          :aria-expanded="overflowOpen"
          @click="overflowOpen = !overflowOpen"
          @keydown.escape="overflowOpen = false"
        >
          <UIcon name="more_horiz" />
        </button>
        <div v-if="overflowOpen" class="global-toolbar__overflow-dropdown" role="menu">
          <button type="button" class="global-toolbar__overflow-item" role="menuitem" @click="overflowAction(() => shell.toggleTabOrientation())">
            <UIcon :name="shell.tabOrientation === 'horizontal' ? 'swap_vert' : 'swap_horiz'" /> Layout
          </button>
          <button type="button" class="global-toolbar__overflow-item" :class="{ 'global-toolbar__overflow-item--active': route.path.includes('/documentation') }" role="menuitem" @click="overflowAction(() => navigate('/documentation?tab=wiki'))">
            <UIcon name="auto_stories" /> Knowledge
          </button>
          <button type="button" class="global-toolbar__overflow-item" :class="{ 'global-toolbar__overflow-item--active': route.path.includes('/workflow') }" role="menuitem" @click="overflowAction(() => navigate('/workflow?tab=mission-control'))">
            <UIcon name="schedule" /> Workflow
          </button>
          <button v-if="!settings.advancedView" type="button" class="global-toolbar__overflow-item" role="menuitem" @click="overflowAction(() => navigate('/decisions'))">
            <UIcon name="balance" /> Decisions
          </button>
          <button v-if="!settings.advancedView" type="button" class="global-toolbar__overflow-item" role="menuitem" @click="overflowAction(() => navigate('/meals'))">
            <UIcon name="restaurant" /> Meals
          </button>
          <button type="button" class="global-toolbar__overflow-item" :class="{ 'global-toolbar__overflow-item--active': route.path.includes('/ucode') }" role="menuitem" @click="overflowAction(() => navigate('/ucode'))">
            <UIcon name="grid_on" /> uCode
          </button>
          <button type="button" class="global-toolbar__overflow-item" role="menuitem" @click="overflowAction(() => navigate('/'))">
            <UIcon name="sync" /> Sync
          </button>
          <button type="button" class="global-toolbar__overflow-item" role="menuitem" @click="overflowAction(toggleTheme)">
            <UIcon :name="isDark ? 'light_mode' : 'dark_mode'" /> {{ isDark ? 'Light mode' : 'Dark mode' }}
          </button>
          <button v-if="settings.advancedView" type="button" class="global-toolbar__overflow-item" role="menuitem" @click="overflowAction(() => settings.setAdvancedView(false))">
            <UIcon name="developer_mode" /> Developer OFF
          </button>
        </div>
      </div>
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
import { computed, onMounted, ref, watch } from "vue";
import { useRouter, useRoute } from "vue-router";
import { useShellStore } from "../../stores/shell";
import { useSettingsStore } from "../../stores/settings";
import UIcon from "../atoms/UIcon.vue";
import UBadge from "../atoms/UBadge.vue";
import UsxToggle from "../molecules/UsxToggle.vue";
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

const overflowOpen = ref(false);
function overflowAction(action: () => void) {
  overflowOpen.value = false;
  action();
}
const isDark = computed(() => {
  if (settings.themeMode === "dark") return true;
  if (settings.themeMode === "light") return false;
  return globalThis.matchMedia?.("(prefers-color-scheme: dark)").matches ?? false;
});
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
