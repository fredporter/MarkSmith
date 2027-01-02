// @vitest-environment jsdom
import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, expect, it, vi } from "vitest";
import { createMemoryHistory, createRouter } from "vue-router";
import AgentShellsPanel from "./AgentShellsPanel.vue";

const shell = {
  id: "codex", name: "Codex CLI", role: "batch", licence: "Apache-2.0",
  install: "npm install codex", instructions: "AGENTS.md", skills_dir: ".agents/skills/", skills_discovery: [".agents/skills"], skills_state: { discovery: [".agents/skills"], state: "installed" },
  mcp_config: "~/.codex/config.toml", providers: ["openrouter"], secret_refs: ["snackbar://marksmith/env/openrouter-api-key"],
  verdict: "Best BYOK shell.", installed: true, path: "/home/wizard/.local/bin/codex", version: "codex-cli 0.180.0",
};

async function mountPanel() {
  const fetchMock = vi.fn(async (url: string) => String(url).endsWith("/mcp-config")
    ? new Response("[mcp_servers.marksmith]", { status: 200 })
    : new Response(JSON.stringify({
        universal: { instructions_source: "docs/agent-shells/UNIVERSAL.md", generated: ["AGENTS.md"], skills_canonical: "skills/", mcp_server_id: "marksmith", mcp_http_url: "http://127.0.0.1:8485/mcp", mcp_token_ref: "snackbar://marksmith/mcp/token" },
        skills: { count: 25, invalid: [], mirrors: {} },
        ecosystem: { lanes: [{ id: "engineering", name: "Engineering Dev Flow" }], hosts: [{ id: "everland", space: "wizard" }], repos: [{ id: "MarkSmith" }], products: [{ id: "marksmith" }] },
        shells: [shell],
      }), { status: 200, headers: { "Content-Type": "application/json" } }));
  vi.stubGlobal("fetch", fetchMock);
  const router = createRouter({ history: createMemoryHistory(), routes: [{ path: "/", component: { template: "<div/>" } }, { path: "/system", component: { template: "<div/>" } }] });
  await router.push("/"); await router.isReady();
  return mount(AgentShellsPanel, { global: { plugins: [router] } });
}
afterEach(() => vi.unstubAllGlobals());

it("shows live status, secret refs only, and generated MCP config", async () => {
  const wrapper = await mountPanel();
  await flushPromises();
  const text = wrapper.text();
  expect(text).toContain("1 / 1 installed");
  expect(text).toContain("codex-cli 0.180.0");
  expect(text).toContain("snackbar://marksmith/env/openrouter-api-key");
  expect(text).toContain("[mcp_servers.marksmith]");
  expect(text).toContain("25 canonical skills");
  expect(text).toContain("everland (wizard)");
  expect(text).toContain("Regenerate + install skills");
  expect(wrapper.get('a[href="/system?tab=setup"]').text()).toContain("Setup story");
});
