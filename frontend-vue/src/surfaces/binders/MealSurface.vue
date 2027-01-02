<template>
  <div class="binder-surface">
    <header class="binder-head">
      <h1>Meals</h1>
      <span class="binder-sub">Weeknight dinners from the markdown recipe binder — any order, no day slots. User Workflow only.</span>
    </header>
    <p v-if="settings.advancedView" class="binder-note">Developer Mode is on — Meals is a User Workflow surface and stays hidden here. Turn Developer Mode off to use it.</p>
    <template v-else>
      <p v-if="error" class="binder-error" role="alert">{{ error }}</p>
      <section class="usx-card binder-card">
        <h2>Dinners this week <span class="binder-muted">({{ week.status }})</span></h2>
        <ol class="binder-list">
          <li v-for="r in weekRecipes" :key="r.slug">{{ r.title }} <span class="binder-muted">{{ r.time_min }} min · serves {{ r.serves }}</span></li>
        </ol>
        <p v-if="!weekRecipes.length" class="binder-muted">No dinners picked yet — add from the recipe cards below.</p>
        <div class="binder-row">
          <button class="usx-btn usx-btn--primary" @click="saveWeek">Save week + grocery list</button>
          <span class="binder-muted">Writes week.md in the meal binder; grocery list aggregates below.</span>
        </div>
      </section>

      <div class="binder-grid">
        <article v-for="r in recipes" :key="r.slug" class="usx-card binder-card">
          <h3>{{ r.title }}</h3>
          <p class="binder-muted">{{ r.section }} · {{ r.time_min }} min · serves {{ r.serves }}<span v-if="r.last_cooked"> · last cooked {{ r.last_cooked }}</span></p>
          <p v-if="r.rating" class="binder-stars" :aria-label="`rated ${r.rating} of 5`">{{ stars(r.rating) }}</p>
          <ul class="binder-list">
            <li v-for="i in r.ingredients" :key="i.item + i.unit">{{ i.qty }} {{ i.unit }} {{ i.item }} <span class="binder-muted">[{{ i.department }}]</span></li>
          </ul>
          <div class="binder-row">
            <button class="usx-btn usx-btn--sm usx-btn--secondary" @click="toggleWeek(r.slug)">{{ weekSlugs.includes(r.slug) ? "Remove from week" : "Add to week" }}</button>
          </div>
          <div class="binder-row">
            <label class="binder-field">Cook rating
              <select v-model.number="cookRating[r.slug]"><option v-for="n in 5" :key="n" :value="n">{{ n }} star{{ n > 1 ? "s" : "" }}</option></select>
            </label>
            <label class="binder-field">Verdict <input v-model="cookVerdict[r.slug]" type="text" placeholder="one line" /></label>
            <button class="usx-btn usx-btn--sm usx-btn--primary" @click="logCook(r.slug)">Log cook</button>
          </div>
          <p v-if="r.cook_log.length" class="binder-muted">Latest: {{ r.cook_log[r.cook_log.length - 1] }}</p>
        </article>
      </div>

      <section class="usx-card binder-card">
        <h2>Grocery list</h2>
        <div class="binder-grid">
          <div v-for="d in grocery" :key="d.department">
            <h3>{{ d.department }}</h3>
            <ul class="binder-list"><li v-for="i in d.items" :key="i.item + i.unit">{{ i.qty }} {{ i.unit }} {{ i.item }}</li></ul>
          </div>
        </div>
        <p class="binder-muted">Pantry check before shopping; ordering stays with the groceries skill.</p>
      </section>
      <p v-if="notice" class="binder-note" role="status">{{ notice }}</p>
    </template>
  </div>
</template>

<script setup lang="ts">
/** Meal binder surface (weeknights-meal-binder skill). User-mode only. */
import { computed, onMounted, reactive, ref } from "vue";
import { UCORE_BASE } from "../../api/base";
import { useSettingsStore } from "../../stores/settings";

interface Ingredient { qty: number; unit: string; item: string; department: string }
interface Recipe { slug: string; title: string; section: string; serves?: number; time_min?: number; rating?: number; last_cooked?: string; ingredients: Ingredient[]; cook_log: string[] }
interface Dept { department: string; items: { item: string; unit: string; qty: number }[] }

const settings = useSettingsStore();
const recipes = ref<Recipe[]>([]);
const weekSlugs = ref<string[]>([]);
const week = ref({ status: "draft" });
const grocery = ref<Dept[]>([]);
const cookRating = reactive<Record<string, number>>({});
const cookVerdict = reactive<Record<string, string>>({});
const error = ref(""); const notice = ref("");
const weekRecipes = computed(() => weekSlugs.value.map(s => recipes.value.find(r => r.slug === s)).filter((r): r is Recipe => Boolean(r)));

function stars(rating: number) { return "★".repeat(Math.round(rating)) + "☆".repeat(5 - Math.round(rating)); }
async function api(path: string, init?: RequestInit) {
  const res = await fetch(`${UCORE_BASE}${path}`, { headers: { "Content-Type": "application/json" }, ...init });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `${path} failed (${res.status})`);
  return data;
}
async function load() {
  error.value = "";
  try {
    recipes.value = (await api("/api/meals/recipes")).recipes;
    for (const r of recipes.value) cookRating[r.slug] = r.rating || 4;
    const w = (await api("/api/meals/week")).week;
    week.value = w; weekSlugs.value = w.slugs;
    grocery.value = (await api("/api/meals/grocery")).departments;
  } catch (e) { error.value = e instanceof Error ? e.message : String(e); }
}
function toggleWeek(slug: string) {
  weekSlugs.value = weekSlugs.value.includes(slug) ? weekSlugs.value.filter(s => s !== slug) : [...weekSlugs.value, slug];
}
async function saveWeek() {
  error.value = "";
  try {
    const w = (await api("/api/meals/week", { method: "PUT", body: JSON.stringify({ slugs: weekSlugs.value, status: "approved" }) })).week;
    week.value = w;
    grocery.value = (await api("/api/meals/grocery")).departments;
    notice.value = "Week saved to week.md; grocery list refreshed.";
  } catch (e) { error.value = e instanceof Error ? e.message : String(e); }
}
async function logCook(slug: string) {
  error.value = "";
  try {
    await api(`/api/meals/recipes/${slug}/cook`, { method: "POST",
      body: JSON.stringify({ rating: cookRating[slug] || 4, verdict: cookVerdict[slug] || "" }) });
    notice.value = "Cook logged in the recipe file; rating remembered.";
    await load();
  } catch (e) { error.value = e instanceof Error ? e.message : String(e); }
}
onMounted(load);
</script>

<style scoped src="./binders.css"></style>
