// @vitest-environment jsdom
import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import UsxTopRow from "./UsxTopRow.vue";

describe("UsxTopRow", () => {
  it("puts the List/Card icon toggle in the top row and emits view changes", async () => {
    const wrapper = mount(UsxTopRow, { props: { title: "Tasks", view: "list" } });
    expect(wrapper.find("header.usx-top-row h2").text()).toBe("Tasks");
    const buttons = wrapper.findAll(".list-card-toggle__btn");
    expect(buttons).toHaveLength(2);
    expect(buttons[0].text()).toBe("");
    await buttons[1].trigger("click");
    expect(wrapper.emitted("update:view")).toEqual([["cards"]]);
  });
  it("keeps header actions on one line with the toggle last, far right", () => {
    const wrapper = mount(UsxTopRow, {
      props: { title: "Binders", view: "list" },
      slots: { actions: '<button class="usx-btn">New Binder</button>' },
    });
    const header = wrapper.find("header.usx-top-row");
    const children = Array.from(header.element.children);
    expect(children[children.length - 1].classList.contains("list-card-toggle")).toBe(true);
    expect(wrapper.find(".usx-top-row__actions .list-card-toggle").exists()).toBe(false);
    expect(wrapper.find(".usx-top-row__actions").text()).toContain("New Binder");
  });
  it("omits the toggle when no view is bound", () => {
    const wrapper = mount(UsxTopRow, { props: { title: "Editor" } });
    expect(wrapper.find(".list-card-toggle").exists()).toBe(false);
  });
});
