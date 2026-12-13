// @vitest-environment jsdom

import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import FrontmatterPills from "./FrontmatterPills.vue";
import { parseDocument, serializeDocument } from "../../../utils/frontmatterParser";

describe("FrontmatterPills", () => {
  it("renders metadata cells and emits typed updates on inline edit", async () => {
    const wrapper = mount(FrontmatterPills, {
      props: { modelValue: { title: "Draft", tags: ["alpha", "beta"], rank: 3 } },
    });
    expect(wrapper.text()).toContain("title");
    expect(wrapper.text()).toContain("Draft");
    expect(wrapper.text()).toContain("alpha");

    const editButtons = wrapper.findAll('button[title="Edit field"]');
    await editButtons[1].trigger("click"); // tags cell
    const input = wrapper.get(".frontmatter-pills__input");
    await input.setValue("alpha, gamma");
    await input.trigger("keydown.enter");

    expect(wrapper.emitted("update:modelValue")?.at(-1)).toEqual([
      { title: "Draft", tags: ["alpha", "gamma"], rank: 3 },
    ]);
  });

  it("round-trips an edit through serializeDocument without body loss", async () => {
    const wrapper = mount(FrontmatterPills, {
      props: { modelValue: { title: "Before", status: "draft" } },
    });
    await wrapper.findAll('button[title="Edit field"]')[0].trigger("click");
    const input = wrapper.get(".frontmatter-pills__input");
    await input.setValue("After");
    await input.trigger("keydown.enter");

    const updated = wrapper.emitted("update:modelValue")?.at(-1)?.[0] as Record<string, unknown>;
    const serialized = serializeDocument("# Body\n\nKeep me.", updated);
    const reparsed = parseDocument(serialized);
    expect(reparsed.frontmatter).toEqual({ title: "After", status: "draft" });
    expect(reparsed.body).toBe("\n# Body\n\nKeep me.");
  });

  it("removes a field and hides actions when read-only", async () => {
    const wrapper = mount(FrontmatterPills, {
      props: { modelValue: { title: "Keep", status: "draft" } },
    });
    const removeButtons = wrapper.findAll('button[title="Remove field"]');
    await removeButtons[1].trigger("click");
    expect(wrapper.emitted("update:modelValue")?.at(-1)).toEqual([{ title: "Keep" }]);

    const readOnly = mount(FrontmatterPills, {
      props: { modelValue: { title: "Keep" }, canEdit: false },
    });
    expect(readOnly.findAll('button[title="Edit field"]')).toHaveLength(0);
    expect(readOnly.findAll('button[title="Remove field"]')).toHaveLength(0);
  });

  it("reorders via move buttons, preserving values and key order through serialization", async () => {
    const wrapper = mount(FrontmatterPills, {
      props: { modelValue: { title: "T", status: "draft", author: "User" } },
    });

    // Move the last field (author) up twice: author, title, status.
    await wrapper.findAll('button[title="Move field up"]')[2].trigger("click");
    await wrapper.setProps({ modelValue: { title: "T", author: "User", status: "draft" } });
    await wrapper.findAll('button[title="Move field up"]')[1].trigger("click");

    const updated = wrapper.emitted("update:modelValue")?.at(-1)?.[0] as Record<string, unknown>;
    expect(Object.keys(updated)).toEqual(["author", "title", "status"]);
    expect(updated).toEqual({ author: "User", title: "T", status: "draft" });

    // The new key order survives serialize → parse.
    const serialized = serializeDocument("# Body\n", updated);
    expect(serialized.indexOf("author:")).toBeLessThan(serialized.indexOf("title:"));
    const reparsed = parseDocument(serialized);
    expect(Object.keys(reparsed.frontmatter)).toEqual(["author", "title", "status"]);
    expect(reparsed.frontmatter).toEqual({ author: "User", title: "T", status: "draft" });
  });

  it("reorders via native drag-and-drop", async () => {
    const wrapper = mount(FrontmatterPills, {
      props: { modelValue: { title: "T", status: "draft", author: "User" } },
    });
    const cells = wrapper.findAll(".frontmatter-pills__cell");
    expect(cells[0].attributes("draggable")).toBe("true");

    const dataTransfer = { setData: vi.fn(), getData: vi.fn(() => "author"), effectAllowed: "" };
    await cells[2].trigger("dragstart", { dataTransfer });
    await cells[0].trigger("dragover");
    await cells[0].trigger("drop", { dataTransfer });

    const updated = wrapper.emitted("update:modelValue")?.at(-1)?.[0] as Record<string, unknown>;
    expect(Object.keys(updated)).toEqual(["author", "title", "status"]);
    expect(updated).toEqual({ author: "User", title: "T", status: "draft" });
  });

  it("disables edge move buttons and hides reorder controls when read-only", () => {
    const wrapper = mount(FrontmatterPills, {
      props: { modelValue: { title: "T", status: "draft" } },
    });
    const up = wrapper.findAll('button[title="Move field up"]');
    const down = wrapper.findAll('button[title="Move field down"]');
    expect(up[0].attributes("disabled")).toBeDefined();
    expect(down[1].attributes("disabled")).toBeDefined();
    expect(up[1].attributes("disabled")).toBeUndefined();
    expect(down[0].attributes("disabled")).toBeUndefined();

    const readOnly = mount(FrontmatterPills, {
      props: { modelValue: { title: "T", status: "draft" }, canEdit: false },
    });
    expect(readOnly.findAll('button[title="Move field up"]')).toHaveLength(0);
    expect(readOnly.findAll('button[title="Move field down"]')).toHaveLength(0);
    expect(readOnly.findAll(".frontmatter-pills__cell")[0].attributes("draggable")).toBe("false");
  });
});
