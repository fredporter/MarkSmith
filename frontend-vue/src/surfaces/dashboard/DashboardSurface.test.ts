// @vitest-environment jsdom
import { flushPromises, mount } from "@vue/test-utils";
import { createPinia } from "pinia";
import { createMemoryHistory, createRouter } from "vue-router";
import { afterEach, expect, it, vi } from "vitest";
import DashboardSurface from "./DashboardSurface.vue";

/**
 * Installed UI-hub card visibility (S4): an invalid or conflicting card is
 * shown with its named reason instead of silently absent — the exact fault
 * ("visual preview shows the dashboard, no Social card appears") this fixes.
 * Bare `/social` routing is unchanged by design: the local social-connect
 * picker keeps precedence (D4 recorded in the handover).
 */
vi.mock("../../api/uiHubCards", async () => {
  const actual = await vi.importActual<typeof import("../../api/uiHubCards")>(
    "../../api/uiHubCards",
  );
  return { ...actual, fetchUiHubCards: vi.fn() };
});

vi.mock("../../api/client", () => ({ ucoreApi: { get: vi.fn() } }));
vi.mock("../browserui/ApiBridge", () => ({
  listResearchGaps: vi.fn(async () => []),
  listResearchJobs: vi.fn(async () => []),
}));

import { fetchUiHubCards } from "../../api/uiHubCards";
import { useSettingsStore } from "../../stores/settings";

const socialCard = {
  schema: "udos.ui-hub-card/1",
  id: "udos-social",
  title: "Social",
  icon: "campaign",
  kind: "external" as const,
  route: "/social",
  target: "https://usocialfeed.example.workers.dev",
};

function mockFetch(raw: unknown) {
  vi.stubGlobal(
    "fetch",
    vi.fn(async (_url: string, _init?: unknown) =>
      new Response(JSON.stringify(raw), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    ),
  );
}

async function mountDashboard() {
  const pinia = createPinia();
  const router = createRouter({
    history: createMemoryHistory(),
    routes: ["/", "/assistant", "/recipes/assistant-ui"].map(path => ({ path, component: DashboardSurface })),
  });
  await router.push("/");
  await router.isReady();
  const wrapper = mount(DashboardSurface, {
    global: {
      plugins: [pinia, router],
      stubs: { RouterLink: true, SurfaceTabNav: true },
    },
  });
  await flushPromises();
  await flushPromises();
  return { wrapper, pinia, router };
}

afterEach(() => {
  vi.unstubAllGlobals();
  vi.mocked(fetchUiHubCards).mockReset();
});

it("names an invalid Social card instead of silently omitting it", async () => {
  vi.mocked(fetchUiHubCards).mockResolvedValue({
    cards: [],
    invalid: [
      {
        file: "udos-social.json",
        problems: ["target must be an https origin"],
      },
    ],
    conflicts: [],
  });
  mockFetch({ setup: { completed: true } });

  const { wrapper } = await mountDashboard();

  expect(wrapper.text()).toContain("Cards that need attention");
  expect(wrapper.text()).toContain("udos-social.json");
  expect(wrapper.text()).toContain("target must be an https origin");
});

it("names a conflicting card and its holder", async () => {
  vi.mocked(fetchUiHubCards).mockResolvedValue({
    cards: [],
    invalid: [],
    conflicts: [{ id: "udos-social", route: "/social", held_by: "other-social.json" }],
  });
  mockFetch({ setup: { completed: true } });

  const { wrapper } = await mountDashboard();

  expect(wrapper.text()).toContain("is held by other-social.json");
});

it("renders a valid card and shows no notice when the report is clean", async () => {
  vi.mocked(fetchUiHubCards).mockResolvedValue({
    cards: [socialCard],
    invalid: [],
    conflicts: [],
  });
  mockFetch({ setup: { completed: true } });

  const { wrapper } = await mountDashboard();

  expect(wrapper.text()).toContain("Social");
  expect(wrapper.text()).not.toContain("Cards that need attention");
});

it("names an unavailable card report instead of silently showing built-ins only", async () => {
  vi.mocked(fetchUiHubCards).mockResolvedValue({
    cards: [],
    invalid: [],
    conflicts: [],
    unavailable: true,
  });
  mockFetch({ setup: { completed: true } });

  const { wrapper } = await mountDashboard();

  expect(wrapper.text()).toContain("Cards that need attention");
  expect(wrapper.text()).toContain("Installed cards unavailable");
  expect(wrapper.text()).toContain("/api/ui-hub/cards");
});

it("shows no unavailable notice when the backend answered with an empty lane", async () => {
  vi.mocked(fetchUiHubCards).mockResolvedValue({
    cards: [],
    invalid: [],
    conflicts: [],
    unavailable: false,
  });
  mockFetch({ setup: { completed: true } });

  const { wrapper } = await mountDashboard();

  expect(wrapper.text()).not.toContain("Cards that need attention");
  expect(wrapper.text()).not.toContain("Installed cards unavailable");
});

it("keeps Sonic and BitChat visible in normal (non-advanced) mode", async () => {
  // K13: Sonic Screwdriver and BitChat are ordinary user surfaces. With
  // advancedView off (the settings default) their cards must still
  // appear; only snackbar/banana sit behind the display preference.
  vi.mocked(fetchUiHubCards).mockResolvedValue({
    cards: [],
    invalid: [],
    conflicts: [],
    unavailable: false,
  });
  mockFetch({ setup: { completed: true } });

  const { wrapper } = await mountDashboard();
  const text = wrapper.text();
  expect(text).toContain("Sonic");
  expect(text).toContain("BitChat");
  expect(text).toContain("Prepare bootable USB drives");
  expect(text).toContain("Nearby messaging");
});

it("never transmits anything when the advanced display mode toggles (K15 S3)", async () => {
  // Act 6 K15 S3 pin: changing display mode is display-only. It must
  // fire no beacon (/announce), no message (/bitchat/send), and no cloud
  // submission of any kind; the only network sentences a toggle may
  // cause are the settings-preference save itself.
  vi.mocked(fetchUiHubCards).mockResolvedValue({
    cards: [],
    invalid: [],
    conflicts: [],
    unavailable: false,
  });
  const fetchMock = vi.fn(
    async (_url: string, _init?: unknown) =>
      new Response(JSON.stringify({ setup: { completed: true } }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
  );
  vi.stubGlobal("fetch", fetchMock);

  const { wrapper, pinia } = await mountDashboard();
  expect(wrapper.text()).toContain("BitChat");
  const baseline = fetchMock.mock.calls.length;

  const settings = useSettingsStore(pinia);
  settings.setAdvancedView(true);
  await flushPromises();
  expect(wrapper.text()).toContain("BitChat");

  settings.setAdvancedView(false);
  await flushPromises();
  expect(wrapper.text()).toContain("BitChat");

  const transmitted = fetchMock.mock.calls
    .slice(baseline)
    .map(([url, init]) => {
      const method = (init as { method?: string } | undefined)?.method ?? "GET";
      return `${String(method)} ${String(url)}`;
    });
  expect(transmitted.some((s) => s.includes("/api/network/mesh/announce"))).toBe(false);
  expect(transmitted.some((s) => s.includes("/api/network/bitchat"))).toBe(false);
  // The only call a toggle may add is the debounced preference save.
  expect(transmitted.every((s) => s.includes("/api/user/preferences"))).toBe(true);
});

it("offers one built-in Assistant with separate chat and recipe destinations", async () => {
  vi.mocked(fetchUiHubCards).mockResolvedValue({
    cards: [{ ...socialCard, id: "duplicate", route: "/assistant", title: "Other assistant" }],
    invalid: [], conflicts: [],
  });
  mockFetch({ setup: { completed: true } });
  const { wrapper, router } = await mountDashboard();
  const cards = wrapper.findAll(".matrix-card").filter(card => card.get("h3").text() === "Assistant");
  expect(cards).toHaveLength(1);
  expect(wrapper.text()).not.toContain("Other assistant");
  const actions = cards[0]!.findAll(".card-actions button");
  for (const [label, destination] of [["Open", "/assistant"], ["Style recipe", "/recipes/assistant-ui"]] as const) {
    await actions.find(button => button.text() === label)!.trigger("click");
    await flushPromises();
    expect(router.currentRoute.value.path).toBe(destination);
  }
  wrapper.unmount();
});
