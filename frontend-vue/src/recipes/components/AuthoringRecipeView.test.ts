// @vitest-environment jsdom

import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import AuthoringRecipeView from "./AuthoringRecipeView.vue";
import type { AuthoringWorkbenchRecipe } from "../recipes";

const TEST_AUTHORING_WORKBENCH: AuthoringWorkbenchRecipe = {
  id: 'test-authoring-workbench',
  recipe: 'authoring-workbench',
  paradigm: 'usx',
  version: 1,
  title: 'Local AI',
  description: 'Authoring workbench combining Bangle formatting, YAML frontmatter, and uKnowledge citation provenance',
  document: {
    id: 'doc-sovereign-ai',
    title: 'Local AI',
    frontmatter: {
      type: 'whitepaper',
      status: 'review',
      author: 'uCore Systems Team',
      license: 'Apache-2.0',
      budget_tier: 'free_local',
      version: '1.4.0',
    },
    content: `# Local AI

Modern autonomous agent runtimes require deterministic execution boundaries.
`,
  },
  citations: [
    {
      id: 'cit-1',
      title: 'Local-First Software: You own your data, in spite of the cloud',
      author: 'Martin Kleppmann, Adam Wiggins, Peter van Hardenberg, Mark McGranaghan',
      url: 'https://www.inkandswitch.com/local-first/',
      siteName: 'Ink & Switch',
      accessDate: '2026-09-09',
      publicationDate: '2019-04-01',
      note: 'Foundational principles for offline-first, user-owned distributed state architectures.',
      provenanceType: 'paper',
    },
  ],
  activeCitationFormat: 'uKnowledge',
  toolbarFeatures: ['bold', 'italic', 'headings', 'code', 'quote', 'citation', 'combine', 'export'],
};

describe("AuthoringRecipeView", () => {
  it("renders frontmatter metadata and document title", () => {
    const wrapper = mount(AuthoringRecipeView, {
      props: {
        recipe: TEST_AUTHORING_WORKBENCH,
      },
    });

    expect(wrapper.text()).toContain(TEST_AUTHORING_WORKBENCH.document.title);
    expect(wrapper.text()).toContain("whitepaper");
    expect(wrapper.text()).toContain("uCore Systems Team");
  });

  it("renders toolbar with Bangle formatting and research buttons", () => {
    const wrapper = mount(AuthoringRecipeView, {
      props: {
        recipe: TEST_AUTHORING_WORKBENCH,
      },
    });

    const buttons = wrapper.findAll(".tb-btn");
    expect(buttons.length).toBeGreaterThanOrEqual(9);
    expect(wrapper.text()).toContain("Cite");
    expect(wrapper.text()).toContain("Combine Research");
  });

  it("renders uKnowledge citation cards and handles format switching", async () => {
    const wrapper = mount(AuthoringRecipeView, {
      props: {
        recipe: TEST_AUTHORING_WORKBENCH,
      },
    });

    expect(wrapper.text()).toContain("uKnowledge Provenance");
    expect(wrapper.text()).toContain("Local-First Software: You own your data, in spite of the cloud");

    // Initially in uKnowledge callout format
    expect(wrapper.text()).toContain("> [!NOTE] Citation:");

    // Switch format to Markdown footnote
    const markdownBtn = wrapper.findAll(".format-pill-btn").find((btn) => btn.text() === "Markdown");
    expect(markdownBtn).toBeDefined();
    await markdownBtn!.trigger("click");

    expect(wrapper.text()).toContain("[^1]: [Local-First Software: You own your data, in spite of the cloud]");
  });

  it("renders the live draft through the shared reader, never sample prose", () => {
    const wrapper = mount(AuthoringRecipeView, {
      props: {
        recipe: TEST_AUTHORING_WORKBENCH,
      },
    });

    // The shared DocumentArticle renders `recipe.document.content`.
    expect(wrapper.findComponent({ name: "DocumentArticle" }).props("content")).toContain(
      "Modern autonomous agent runtimes require deterministic execution boundaries.",
    );
    // The citation card renders the caller's own source metadata, which is
    // legitimate input — but the hardcoded sample prose/callout is gone.
    expect(wrapper.find(".prose-content").text()).not.toContain("Ink & Switch");
    expect(wrapper.find(".prose-content").text()).not.toContain("You own your data");
    expect(wrapper.find(".prose-content").text()).not.toContain("document-footnotes");
  });

  it("applies toolbar formatting to the draft instead of announcing it", async () => {
    const wrapper = mount(AuthoringRecipeView, {
      props: {
        recipe: TEST_AUTHORING_WORKBENCH,
      },
    });

    await wrapper.find('[title="Bold"]').trigger("click");
    await wrapper.vm.$nextTick();

    const textarea = wrapper.get(".markdown-textarea");
    expect(textarea).toBeTruthy();
    expect((textarea.element as HTMLTextAreaElement).value).toContain("**bold text**");
  });

  it("allows switching between rendered prose and markdown source mode", async () => {
    const wrapper = mount(AuthoringRecipeView, {
      props: {
        recipe: TEST_AUTHORING_WORKBENCH,
      },
    });

    // Initially in Rendered mode
    expect(wrapper.find(".prose-content").exists()).toBe(true);
    expect(wrapper.findAll(".prose-content .usx-prose-frame > .usx-prose")).toHaveLength(1);
    expect(wrapper.find(".prose-content.usx-prose").exists()).toBe(false);
    expect(wrapper.find(".markdown-textarea").exists()).toBe(false);

    // Switch to Markdown source mode
    // The mode buttons carry their label in aria-label (icon-only markup).
    const sourceBtn = wrapper.find('[aria-label="Markdown Source"]');
    expect(sourceBtn.exists()).toBe(true);
    await sourceBtn.trigger("click");

    expect(wrapper.find(".prose-content").exists()).toBe(false);
    expect(wrapper.find(".markdown-textarea").exists()).toBe(true);
  });
});
