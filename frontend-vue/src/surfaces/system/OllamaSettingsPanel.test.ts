// @vitest-environment jsdom
import { flushPromises, mount } from "@vue/test-utils";
import { expect, it, vi } from "vitest";
import OllamaSettingsPanel from "./OllamaSettingsPanel.vue";
vi.mock("../../api/ollama", () => ({ fetchOllamaStatus: vi.fn() }));
import { fetchOllamaStatus } from "../../api/ollama";
const base = { requirement: "M4+ Mac", platform: "Darwin", chip: "Apple M4", online: true, installed: true, default_model: "llama3.2:3b", reason: null, bridge: { route: "Snackbar/MCP bridge (tailnet-only)", host: "this Mac", endpoint: "127.0.0.1:11434 (loopback only)" } };
it("shows models and bridge on M4+", async () => {
  vi.mocked(fetchOllamaStatus).mockResolvedValue({ ...base, eligible: true, models: [{ name: "llama3.2:3b", size_gb: 2.02, running: false }] });
  const w = mount(OllamaSettingsPanel, { global: { stubs: { RouterLink: true } } });
  await flushPromises();
  expect(w.text()).toContain("llama3.2:3b"); expect(w.text()).toContain("Snackbar/MCP");
});
it("names the gate when ineligible", async () => {
  vi.mocked(fetchOllamaStatus).mockResolvedValue({ ...base, eligible: false, platform: "Linux", chip: null, online: false, models: [], reason: "Ollama settings are available on M4+ Macs only." });
  const w = mount(OllamaSettingsPanel, { global: { stubs: { RouterLink: true } } });
  await flushPromises();
  expect(w.text()).toContain("M4+ Macs only");
});
