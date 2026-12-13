// @vitest-environment jsdom

import { mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";
import EditorPanel from "./EditorPanel.vue";
import FrontmatterPills from "../molecules/editor/FrontmatterPills.vue";
import ResearchPanel from "../molecules/editor/ResearchPanel.vue";
import { parseDocument } from "../../utils/frontmatterParser";
import { useToast } from "../../composables/useToast";
import { useWorkspaceStore } from "../../stores/workspace";

vi.stubGlobal("requestAnimationFrame", (callback: FrameRequestCallback) => {
  callback(0);
  return 1;
});

vi.stubGlobal("RouterLink", { template: "<a><slot /></a>" });

const content = "---\ntitle: Test Doc\ntags: [alpha]\nstatus: draft\n---\n\n# Heading\n\nBody text.";

function mountPanel(props: Record<string, unknown> = {}) {
  const pinia = createPinia();
  setActivePinia(pinia);
  return mount(EditorPanel, {
    props: { content, title: "test.md", editMode: "code", ...props },
    global: {
      plugins: [pinia],
      stubs: { RouterLink: { template: "<a><slot /></a>" } },
    },
  });
}

describe("EditorPanel Bangle wiring", () => {
  beforeEach(() => {
    useToast().dismissAll();
  });

  it("keeps the task Editor and Reader open together", async () => {
    const wrapper = mountPanel({ paired: true });
    expect(wrapper.findAll('[role="region"][aria-label="Editor"]')).toHaveLength(1);
    expect(wrapper.findAll('[role="region"][aria-label="Reader"]')).toHaveLength(1);
    expect(wrapper.get('[aria-label="Reader"]').text()).toContain("Body text.");
    expect(wrapper.find('button[aria-label="Read document"]').exists()).toBe(false);
    expect(wrapper.find('button[aria-label="Collapse prose"]').exists()).toBe(false);

    await wrapper.get('[aria-label="Editor"] textarea').setValue("Updated task body.");
    expect(wrapper.get('[aria-label="Reader"]').text()).toContain("Updated task body.");

    await wrapper.setProps({ paired: false });
    expect(wrapper.find('button[aria-label="Show code"]').exists()).toBe(true);
  });

  it("shows editable frontmatter pills in the header", () => {
    const wrapper = mountPanel();
    const pills = wrapper.findComponent(FrontmatterPills);
    expect(pills.exists()).toBe(true);
    expect(pills.props("modelValue")).toMatchObject({ title: "Test Doc", status: "draft" });
    expect(pills.props("canEdit")).toBe(true);
    expect(wrapper.findAll('button[title="Edit field"]').length).toBeGreaterThan(0);
  });

  it("round-trips a pill edit into the serialized update:content", async () => {
    const wrapper = mountPanel();
    await wrapper.findAll('button[title="Edit field"]')[0].trigger("click");
    const input = wrapper.get(".frontmatter-pills__input");
    await input.setValue("Renamed Doc");
    await input.trigger("keydown.enter");

    const updates = wrapper.emitted("update:content") ?? [];
    const last = String(updates.at(-1)?.[0] ?? "");
    expect(last).toContain("title: Renamed Doc");
    expect(last).toContain("Body text.");
  });

  it("round-trips a pill reorder into update:content with the body unchanged", async () => {
    const wrapper = mountPanel();
    // Fields are title, tags, status — move status (index 2) up once.
    await wrapper.findAll('button[title="Move field up"]')[2].trigger("click");

    const updates = wrapper.emitted("update:content") ?? [];
    const last = String(updates.at(-1)?.[0] ?? "");
    const parsed = parseDocument(last);
    expect(Object.keys(parsed.frontmatter)).toEqual(["title", "status", "tags"]);
    expect(parsed.frontmatter).toMatchObject({ title: "Test Doc", status: "draft" });
    // Body is untouched by the reorder.
    expect(parsed.body).toContain("# Heading");
    expect(parsed.body).toContain("Body text.");
    expect(wrapper.findComponent(FrontmatterPills).props("modelValue")).toMatchObject({
      status: "draft",
    });
  });

  it("re-renders pills from external content changes", async () => {
    const wrapper = mountPanel();
    expect(wrapper.findComponent(FrontmatterPills).props("modelValue")).toMatchObject({
      title: "Test Doc",
    });

    await wrapper.setProps({
      content: "---\ntitle: External Doc\nauthor: Someone\n---\n\n# Heading\n\nExternal body.",
    });
    const pills = wrapper.findComponent(FrontmatterPills);
    expect(pills.props("modelValue")).toEqual({ title: "External Doc", author: "Someone" });
    expect(wrapper.text()).toContain("External Doc");
    expect(wrapper.text()).toContain("External body.");
  });

  it("posts the serialized document for copy-binder instead of a generic toast", async () => {
    const fetchFn = vi.fn(async () => ({ ok: true }) as Response);
    vi.stubGlobal("fetch", fetchFn);
    const wrapper = mountPanel();
    await wrapper.findComponent(FrontmatterPills).trigger("click"); // settle mounts

    const vm = wrapper.vm as unknown as { handleToolbarAction: (a: string) => void };
    vm.handleToolbarAction("copy-binder");
    await vi.waitFor(() => expect(fetchFn).toHaveBeenCalled());
    await vi.waitFor(() =>
      expect(useToast().toasts.value.at(-1)?.message).toContain("saved to Binder"),
    );
    const [, init] = (fetchFn.mock.calls as unknown as Array<[string, RequestInit]>)[0];
    const body = JSON.parse(String(init.body));
    expect(body.title).toBe("test.md");
    expect(body.content).toContain("title: Test Doc");
    expect(body.content).toContain("Body text.");
    expect(useToast().toasts.value.at(-1)?.message).toContain("saved to Binder");
    vi.unstubAllGlobals();
  });

  it("archives the selected workspace file into /Archive", async () => {
    const wrapper = mountPanel();
    const workspace = useWorkspaceStore();
    workspace.tree = [
      {
        id: "/Notes", name: "Notes", type: "folder", path: "/Notes",
        children: [
          { id: "n1", name: "today.md", type: "file", path: "/Notes/today.md", content },
        ],
      },
    ];
    workspace.selectedId = "n1";
    const createFolder = vi.spyOn(workspace, "createFolder").mockResolvedValue(
      { id: "/Archive", name: "Archive", type: "folder", path: "/Archive" } as never,
    );
    const moveNode = vi.spyOn(workspace, "moveNode").mockResolvedValue(undefined as never);

    const vm = wrapper.vm as unknown as { handleToolbarAction: (a: string) => void };
    vm.handleToolbarAction("archive");
    await vi.waitFor(() => expect(moveNode).toHaveBeenCalledWith("n1", "/Archive"));
    expect(createFolder).toHaveBeenCalledWith("/", "Archive");
    expect(useToast().toasts.value.at(-1)?.message).toContain("archived");
  });

  it("explains archive when no workspace file is selected", async () => {
    const wrapper = mountPanel();
    const vm = wrapper.vm as unknown as { handleToolbarAction: (a: string) => void };
    vm.handleToolbarAction("archive");
    await vi.waitFor(() =>
      expect(useToast().toasts.value.at(-1)?.message).toContain("Archive needs"),
    );
  });

  it("opens the frontmatter (document properties) editor for the settings action", async () => {
    // viewMode defaults to preview (singlePane/startInEdit unset), so the
    // MarkdownEditor toolbar is mounted but the first click the plan's
    // toolbarButton debounce would drop — invoke the same handler the
    // toolbarAction event calls, and assert via the mounted component props.
    const wrapper = mountPanel({ startInEdit: true });
    expect(wrapper.findComponent({ name: "FrontmatterEditor" }).props("open")).toBe(false);
    const vm = wrapper.vm as unknown as { handleToolbarAction: (a: string) => void };
    vm.handleToolbarAction("settings");
    await wrapper.vm.$nextTick();
    expect(wrapper.findComponent({ name: "FrontmatterEditor" }).props("open")).toBe(true);
    expect(wrapper.find(".fm-editor__backdrop").exists()).toBe(true);
  });

  it("toggles the research panel for the outline action (Q2a)", async () => {
    const wrapper = mountPanel({ startInEdit: true });
    expect(wrapper.findComponent(ResearchPanel).exists()).toBe(false);
    const vm = wrapper.vm as unknown as { handleToolbarAction: (a: string) => void };
    vm.handleToolbarAction("outline");
    await wrapper.vm.$nextTick();
    expect(wrapper.findComponent(ResearchPanel).exists()).toBe(true);
    vm.handleToolbarAction("outline");
    await wrapper.vm.$nextTick();
    expect(wrapper.findComponent(ResearchPanel).exists()).toBe(false);
  });
});
