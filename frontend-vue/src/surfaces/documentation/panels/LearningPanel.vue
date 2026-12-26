<template>
  <div class="wf-panel">
    <div class="learning-hero">
      <div class="learning-hero__icon">
        <UIcon name="terminal" />
      </div>
      <div class="learning-hero__content">
        <h3 class="learning-hero__title">uCode user guide</h3>
        <p class="learning-hero__desc">
          Start with simple BASIC commands, then explore graphics and physical computing.
        </p>
        <div class="learning-hero__actions">
          <button v-if="manualIntro" class="usx-btn usx-btn--primary" @click="emit('open', manualIntro)">
            User Guide Overview
          </button>
          <button v-if="firstChapter" class="usx-btn usx-btn--secondary" @click="emit('open', firstChapter)">
            Part 1: First Steps
          </button>
        </div>
      </div>
    </div>

    <div class="wf-toolbar">
      <span class="wf-toolbar__count">
        <UIcon name="school" />
        Chapters
      </span>
      <span class="wf-toolbar__count">{{ courses.length }} modules</span>
    </div>

    <div v-if="loading" class="wf-loading">
      <UIcon name="sync" /> Loading courses...
    </div>

    <div v-else-if="courses.length === 0" class="wf-empty">
      No guide chapters are available yet.
    </div>

    <SystemCatalogue
      v-else
      hide-view-toggle
      default-view="cards"
      v-model:query="query"
      :items="catalogueItems"
      :selected-id="activePath"
      view-label="Chapter display"
      filter-label="Filter chapters"
      empty-message="No guide chapters match your filter."
      @select="openChapter"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from "vue";
import UIcon from "../../../skills/atoms/UIcon.vue";
import SystemCatalogue from "../../system/SystemCatalogue.vue";

interface Course {
  title?: string;
  name: string;
  path: string;
  source?: string;
  level: string;
  relevance: number;
  category?: string;
}

const props = defineProps<{ activePath?: string }>();
const emit = defineEmits<{ (e: "open", course: Course): void; (e: "catalog", courses: Course[]): void }>();

const courses = ref<Course[]>([]);
const loading = ref(true);
const query = ref("");

const manualIntro = computed(() =>
  courses.value.find((c) => c.source === "manual" && c.path.includes("README")),
);

const firstChapter = computed(() =>
  courses.value.find(
    (c) => c.source === "manual" && c.path.includes("01-first-steps"),
  ),
);

const sortedCourses = computed(() => {
  return [...courses.value].sort((a, b) => {
    const aManual = a.source === "manual";
    const bManual = b.source === "manual";
    if (aManual && !bManual) return -1;
    if (!aManual && bManual) return 1;
    if (aManual && bManual) {
      if (a.path.includes("README")) return -1;
      if (b.path.includes("README")) return 1;
      return a.path.localeCompare(b.path);
    }
    return (b.relevance || 0) - (a.relevance || 0);
  });
});

function levelIcon(level: string): string {
  if (level === "advanced") return "stars";
  if (level === "average") return "trending_up";
  return "school";
}

const catalogueItems = computed(() =>
  sortedCourses.value.map((course) => ({
    id: course.path,
    title: course.title || course.name,
    description: [course.level || "all", course.category].filter(Boolean).join(" · "),
    icon: levelIcon(course.level),
  })),
);

function openChapter(id: string) {
  const course = sortedCourses.value.find((item) => item.path === id);
  if (course) emit("open", course);
}

async function loadCourses() {
  loading.value = true;
  try {
    const res = await fetch(`/api/docs/courses`);
    if (res.ok) {
      const data = await res.json();
      courses.value = (data.courses || data || []).filter((course: Course) => ["manual", "sonic", "learning"].includes(course.source || "learning"));
      emit("catalog", sortedCourses.value);
    }
  } catch {
    courses.value = [];
  } finally {
    loading.value = false;
  }
}

onMounted(loadCourses);
</script>

<style scoped>
.wf-panel {
  display: flex;
  flex-direction: column;
  gap: var(--usx-spacing-md);
}

.learning-hero {
  display: flex;
  gap: var(--usx-spacing-md);
  padding: var(--usx-spacing-md);
  background: var(--usx-color-surface-variant);
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  align-items: flex-start;
}

.learning-hero__icon {
  font-size: var(--usx-icon-size-xl);
  color: var(--usx-color-primary);
  flex-shrink: 0;
}

.learning-hero__content {
  display: flex;
  flex-direction: column;
  gap: var(--usx-spacing-xs);
}

.learning-hero__title {
  margin: 0;
  font-size: var(--usx-font-size-base);
  font-weight: var(--usx-font-weight-semibold);
}

.learning-hero__desc {
  margin: 0;
  font-family: var(--usx-font-family-reading, var(--usx-font-family-serif));
  font-size: var(--usx-font-size-sm);
  color: var(--usx-color-on-surface-muted);
  line-height: var(--usx-line-height-relaxed);
}

.learning-hero__actions {
  display: flex;
  gap: var(--usx-spacing-sm);
  margin-top: var(--usx-spacing-xs);
}

.wf-loading,
.wf-empty {
  padding: var(--usx-spacing-md);
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
  text-align: left;
}

.learning-hero { text-align: left; font-family: var(--usx-font-family-sans); }
</style>
