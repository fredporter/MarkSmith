<template>
  <div class="surface">
    <div class="surface__content">
      <section class="surface__panel workflow-layout" aria-label="GitHub Pages prose">
        <h1>Publish</h1>
        <p>Compile vault prose to a local GitHub Pages tree. Local-only stays local. Review the receipt hashes before any human publish tap.</p>
        <label class="wf-field">
          <span class="wf-field-label">Title</span>
          <input v-model="title" class="wf-input" type="text" />
        </label>
        <label class="wf-field">
          <span class="wf-field-label">Markdown</span>
          <textarea v-model="markdown" class="wf-input" rows="12"></textarea>
        </label>
        <div class="wf-workflow-footer">
          <button class="usx-btn usx-btn--primary" type="button" :disabled="busy" @click="compilePages">
            {{ busy ? "Compiling…" : "Prepare Pages edition" }}
          </button>
        </div>
        <p v-if="message" role="status">{{ message }}</p>
        <pre v-if="receiptText" class="wf-code-block">{{ receiptText }}</pre>
      </section>
      <PublishPanel />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from "vue";
import PublishPanel from "../workflow/panels/PublishPanel.vue";

const title = ref("Untitled");
const markdown = ref(`---
title: Untitled
tier: published-cloud+mirrored-locally
---

# Untitled

`);
const busy = ref(false);
const message = ref("");
const receiptText = ref("");

async function compilePages() {
  busy.value = true;
  message.value = "";
  receiptText.value = "";
  try {
    const response = await fetch("/api/publish/pages", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: title.value, markdown: markdown.value }),
    });
    const payload = await response.json();
    if (!response.ok) {
      message.value = payload.error || `Pages compile failed (HTTP ${response.status}).`;
      return;
    }
    receiptText.value = JSON.stringify(payload, null, 2);
    message.value = "Pages edition written. Review the receipt hashes. Nothing was auto-published.";
  } catch (error) {
    message.value = error instanceof Error ? error.message : "Pages compile failed.";
  } finally {
    busy.value = false;
  }
}
</script>
