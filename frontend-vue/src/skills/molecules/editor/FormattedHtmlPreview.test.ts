// @vitest-environment jsdom

import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import FormattedHtmlPreview from "./FormattedHtmlPreview.vue";

describe("FormattedHtmlPreview", () => {
  it("renders formatting from scraped HTML", () => {
    const wrapper = mount(FormattedHtmlPreview, {
      props: {
        html: "<article><h2>Heading</h2><p>Some <strong>bold</strong> text.</p><img src=\"https://cdn.example.com/a.png\" alt=\"Chart\"></article>",
      },
    });
    expect(wrapper.find("h2").text()).toBe("Heading");
    expect(wrapper.find("strong").text()).toBe("bold");
    expect(wrapper.find("img").attributes("src")).toBe("https://cdn.example.com/a.png");
  });

  it("strips scripts, event handlers and javascript: URLs", () => {
    const wrapper = mount(FormattedHtmlPreview, {
      props: {
        html: "<p onclick=\"alert(1)\">Hi</p><script>alert(2)</script><a href=\"javascript:alert(3)\">bad</a><img src=\"x\" onerror=\"alert(4)\">",
      },
    });
    const rendered = wrapper.html();
    expect(rendered).not.toContain("<script");
    expect(rendered).not.toContain("onclick");
    expect(rendered).not.toContain("alert(3)");
    expect(rendered).not.toContain("onerror");
    expect(wrapper.text()).toContain("Hi");
  });

  it("renders nothing for empty input", () => {
    const wrapper = mount(FormattedHtmlPreview, { props: { html: "" } });
    expect(wrapper.find('[data-testid="formatted-html-preview"]').html()).toContain("formatted-html-preview");
    expect(wrapper.text()).toBe("");
  });
});
