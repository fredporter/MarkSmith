// ovr snack-config pilot (Fred 2026-12-28: "are we using ovr?").
//
// Answer in code: yes, as the settings surface. One route written
// once serves Fred an HTML form (no JS), agents Markdown
// (Accept: text/markdown), and MCP tools at /mcp — all calling the
// FeedMachine REST API on everland. MarkSmith/FeedMachine Python
// remains the backend (registry, Snackbar secrets, drafts-only gate,
// Binder writes); ovr never duplicates that stack or holds secrets.
import "./shim.mjs";
import { App, Field, Mcp, Render, Route } from "ovr";

export function defaultConfig(env = process.env) {
  return {
    // FeedMachine routes are hosted by MarkSmith on everland.
    feedmachineUrl: env.FEEDMACHINE_URL || "http://127.0.0.1:8484",
    fetchImpl: fetch,
  };
}

async function api(config, path, options = {}) {
  const response = await config.fetchImpl(
    `${config.feedmachineUrl}/api/feedmachine/data${path}`,
    { headers: { "Content-Type": "application/json" }, ...options });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(payload.error || `FeedMachine ${response.status}`);
  }
  return payload;
}

export function createApp(config = defaultConfig()) {
  const list = Route.get("/spaces/:slug/snacks")
    .describe(
      "List snack attachments for a Space (CogSend, Meta Ads, " +
      "Flicket, Gmail, WordPress, feed publisher): enabled, schedule, " +
      "health, secret presence. Configure with post_configure.")
    .use(async (c) => {
      const { attachments } = await api(
        config, `/spaces/${c.params.slug}/snacks`);
      const md = [`# Snacks — ${c.params.slug}`, "",
        ...attachments.map((a) =>
          `- ${a.title} (${a.snack}): ${a.enabled ? "enabled" : "disabled"}` +
          `, health ${a.health || "unknown"}` +
          (a.schedule ? `, daily ${a.schedule.time || ""}` : "")),
        ""].join("\n");
      if (c.markdown(md)) return;
      const forms = [];
      for (const a of attachments) {
        forms.push(await new Render({ markup: configure.Form({
          submit: `Save ${a.title}`,
          values: { snack: a.snack, enabled: String(a.enabled),
                    time: a.schedule?.time || "07:00" },
        }, c) }).string());
      }
      c.html(`<!doctype html><meta charset=utf-8>` +
        `<title>Snacks — ${c.params.slug}</title>` +
        `<h1>Snacks — ${c.params.slug}</h1><pre>${md}</pre>` +
        forms.join("\n"));
    });

  const configure = Route.post("/spaces/:slug/snacks/configure")
    .describe(
      "Configure one snack attachment for a Space: enable/disable " +
      "and daily schedule time. Secrets stay in Snackbar; this " +
      "never accepts secret values.",
      { destructive: false })
    .fields({
      snack: Field.text().min(1).max(60).label("Snack")
        .describe("Snack id, e.g. meta-ads-spend"),
      enabled: Field.text().label("Enabled (true/false)")
        .describe("true to enable the attachment"),
      time: Field.text().max(5).optional().label("Daily time (HH:MM)")
        .describe("Cronova daily run time"),
    })
    .use(async (c) => {
      const result = await c.data();
      if (result.issues) return c.reject();
      const { snack, enabled, time } = result.data;
      const saved = await api(
        config, `/spaces/${c.params.slug}/snacks/${snack}`,
        { method: "POST", body: JSON.stringify({
            enabled: enabled === "true",
            schedule: time ? { kind: "daily", time } : null }) });
      const md = `# Saved\n\n${saved.title} for ${c.params.slug}: ` +
        `${saved.enabled ? "enabled" : "disabled"}.\n`;
      if (c.markdown(md)) return;
      c.html(`<!doctype html><meta charset=utf-8><title>Saved</title>` +
        `<h1>Saved</h1><p>${saved.title}: ` +
        `${saved.enabled ? "enabled" : "disabled"}.</p>`);
    });

  const app = new App();
  app.use(list, configure, new Mcp({
    name: "ovr-snacks", title: "Space Snacks", version: "0.1.0",
    description: "Snack attachment config per Space, via FeedMachine REST.",
    instructions: "List with get_spaces_slug_snacks, configure with " +
      "post_spaces_slug_snacks_configure.",
  }));
  return app;
}
