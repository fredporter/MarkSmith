// @vitest-environment jsdom
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { useSettingsStore } from "./settings";

describe("settings sync", () => {
  beforeEach(() => {
    localStorage.clear();
    setActivePinia(createPinia());
  });

  it("merges edits during startup with untouched server preferences", async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => ({ preferences: { fontSize: 14, palette: "forest" } }) })
      .mockResolvedValueOnce({ ok: true });
    vi.stubGlobal("fetch", fetchMock);
    const store = useSettingsStore();
    const loading = store.initialize();
    store.setFontSize(20);
    await loading;
    expect(store.fontSize).toBe(20);
    expect(store.palette).toBe("forest");
    expect(store.pending).toEqual({});
    expect(JSON.parse(fetchMock.mock.calls[1][1].body).preferences).toMatchObject({ fontSize: 20, palette: "forest" });
  });

  it("replays a theme change after restart before applying stale server preferences", async () => {
    useSettingsStore().setThemeMode("light");
    setActivePinia(createPinia());
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => ({ preferences: { themeMode: "dark" } }) })
      .mockResolvedValueOnce({ ok: true });
    vi.stubGlobal("fetch", fetchMock);

    const reopened = useSettingsStore();
    await reopened.initialize();
    expect(reopened.themeMode).toBe("light");
    expect(JSON.parse(fetchMock.mock.calls[1][1].body).preferences.themeMode).toBe("light");
  });

  it("loads server preferences on initialization", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: true, json: async () => ({ preferences: { themeMode: "light", fontStyle: "jetbrains-mono", fontSize: 18, palette: "forest", defaultModel: "mistral" } }) }));
    const store = useSettingsStore();
    await store.initialize();
    expect(store.themeMode).toBe("light");
    expect(store.fontStyle).toBe("jetbrains-mono");
    expect(store.defaultModel).toBe("mistral");
  });

  it("migrates hydrated local preferences when the server is empty", async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => ({ preferences: {} }) })
      .mockResolvedValueOnce({ ok: true, json: async () => ({ status: "ok" }) });
    vi.stubGlobal("fetch", fetchMock);
    const store = useSettingsStore();
    store.setPalette("ocean");
    await store.initialize();
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(String(fetchMock.mock.calls[1][1]?.body)).toContain('"palette":"ocean"');
  });
  it("defaults Advanced off and persists explicit server preferences", async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => ({ preferences: { advancedView: true } }) });
    vi.stubGlobal("fetch", fetchMock);
    const store = useSettingsStore();
    expect(store.advancedView).toBe(false);
    await store.initialize();
    expect(store.advancedView).toBe(true);
    store.setAdvancedView(false);
    await store.save();
    expect(JSON.parse(fetchMock.mock.calls.at(-1)?.[1]?.body).preferences.advancedView).toBe(false);
  });

  it("shares and persists the reading font through profile preferences", async () => {
    const fetchMock = vi.fn().mockResolvedValue({ok:true,json:async()=>({preferences:{readingFont:'inter'}})});
    vi.stubGlobal('fetch',fetchMock);
    const store=useSettingsStore();
    await store.initialize();
    expect(store.readingFont).toBe('inter');
    store.setReadingFont('jetbrains-mono');
    store.verbiagePack = 'terminally-kingdom';
    await store.save();
    expect(JSON.parse(fetchMock.mock.calls.at(-1)?.[1]?.body).preferences).toMatchObject({
      readingFont: 'jetbrains-mono',
      verbiagePack: 'terminally-kingdom',
      themePack: 'usx',
    });
    expect(document.documentElement.style.getPropertyValue('--usx-font-family-reading')).toBe('var(--usx-font-family-mono)');
  });

  it("migrates a legacy Kingdom theme to Terminally verbiage, USX colours only", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: true, json: async () => ({ preferences: { themePack: "kingdom" } }) }));
    const store = useSettingsStore();
    expect(store.themePack).toBe("usx");
    await store.initialize();
    expect(store.themePack).toBe("usx");
    expect(store.verbiagePack).toBe("terminally-kingdom");
    expect(document.documentElement.getAttribute("data-theme-pack")).toBe("usx");
    expect(document.documentElement.getAttribute("data-verbiage-pack")).toBe("terminally-kingdom");
  });

  it("migrates legacy fonts and auto scheme to System", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: true, json: async () => ({ preferences: { themeMode: "auto", fontStyle: "system", readingFont: "serif" } }) }));
    const store = useSettingsStore();
    await store.initialize();
    expect(store.themeMode).toBe("system");
    expect(store.fontStyle).toBe("inter");
    expect(store.readingFont).toBe("merriweather");
    expect(document.documentElement.getAttribute("data-color-scheme")).toBe("system");
    expect(["light", "dark"]).toContain(document.documentElement.getAttribute("data-theme"));
  });

  it("steps icon size and Prose code face through the shared tokens", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: true, json: async () => ({ preferences: {} }) }));
    const store = useSettingsStore();
    expect(store.iconSize).toBe(20);
    store.stepIconSize(2);
    store.setCodeFace("bedstead");
    await Promise.resolve();
    expect(store.iconSize).toBe(22);
    expect(document.documentElement.style.getPropertyValue("--usx-icon-size")).toBe("22px");
    expect(document.documentElement.style.getPropertyValue("--usx-font-family-code")).toBe("var(--usx-font-family-bedstead)");
    store.setCodeFace("press-start-2p");
    await Promise.resolve();
    expect(document.documentElement.style.getPropertyValue("--usx-font-family-code")).toBe("var(--usx-font-family-press-start)");
  });

});
