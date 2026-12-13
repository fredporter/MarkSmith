// @vitest-environment jsdom

import { describe, expect, it, vi } from "vitest";
import {
  openResearchCardInBangle,
  RESEARCH_FOLDER,
  type ResearchToBangleDeps,
} from "./researchToBangle";
import type { FileNode } from "../stores/workspace";
import type { ScrapedContent } from "./webScraper";

const card = {
  title: "Card Title",
  description: "Card description.",
  url: "https://example.com/story",
  tags: ["research"],
};

const scraped: ScrapedContent = {
  title: "Scraped Title",
  description: "Scraped description.",
  url: card.url,
  text: "plain extracted text",
  html: "<article><h2>Key point</h2><p>Body.</p></article>",
};

function nodeFor(name: string): FileNode {
  return {
    id: `/research/${name}`,
    name,
    type: "file",
    path: `/research/${name}`,
    extension: "md",
  };
}

function makeDeps(overrides: Partial<ResearchToBangleDeps> = {}): ResearchToBangleDeps {
  return {
    fetchScrape: vi.fn(async () => scraped),
    createFile: vi.fn(async (_parent: string, name: string) => nodeFor(name)),
    updateFileContent: vi.fn(),
    saveFile: vi.fn(async () => true),
    selectInWorkflow: vi.fn(),
    pushEditorRoute: vi.fn(async () => undefined),
    existingPaths: () => [],
    ...overrides,
  };
}

describe("openResearchCardInBangle", () => {
  it("scrapes, saves with frontmatter under /research, selects and routes to the editor", async () => {
    const deps = makeDeps();
    const result = await openResearchCardInBangle(card, deps);

    expect(deps.fetchScrape).toHaveBeenCalledWith(card.url);
    expect(deps.createFile).toHaveBeenCalledWith(RESEARCH_FOLDER, "scraped-title.md");
    expect(result.filename).toBe("scraped-title.md");
    expect(result.scrapeFailed).toBe(false);
    expect(result.content).toContain('title: "Scraped Title"');
    expect(result.content).toContain('source: "https://example.com/story"');
    expect(result.content).toContain("type: research");
    expect(result.content).toContain("## Key point");
    expect(deps.updateFileContent).toHaveBeenCalledWith("/research/scraped-title.md", result.content);
    expect(deps.saveFile).toHaveBeenCalledWith("/research/scraped-title.md", result.content);
    expect(deps.selectInWorkflow).toHaveBeenCalledWith(
      expect.objectContaining({ path: "/research/scraped-title.md", filename: "scraped-title.md" }),
    );
    expect(deps.pushEditorRoute).toHaveBeenCalledWith("/research/scraped-title.md");
  });

  it("falls back to the plain-link document when the scrape fails", async () => {
    const deps = makeDeps({ fetchScrape: vi.fn(async () => null) });
    const result = await openResearchCardInBangle(card, deps);

    expect(result.scrapeFailed).toBe(true);
    expect(result.filename).toBe("card-title.md");
    expect(result.content).toContain("[example.com](https://example.com/story)");
    expect(result.content).toContain("Card description.");
    expect(deps.saveFile).toHaveBeenCalledWith("/research/card-title.md", result.content);
    expect(deps.pushEditorRoute).toHaveBeenCalledWith("/research/card-title.md");
  });

  it("skips filenames that already exist in the workspace tree", async () => {
    const deps = makeDeps({
      existingPaths: () => ["/notes/other.md", "/research/scraped-title.md"],
    });
    const result = await openResearchCardInBangle(card, deps);

    expect(deps.createFile).toHaveBeenCalledWith(RESEARCH_FOLDER, "scraped-title-2.md");
    expect(result.filename).toBe("scraped-title-2.md");
  });

  it("retries with the next suffix when the backend reports a name collision", async () => {
    const createFile = vi
      .fn()
      .mockRejectedValueOnce(new Error("an entry with that name already exists"))
      .mockImplementation(async (_parent: string, name: string) => nodeFor(name));
    const deps = makeDeps({ createFile });
    const result = await openResearchCardInBangle(card, deps);

    expect(createFile).toHaveBeenCalledTimes(2);
    expect(result.filename).toBe("scraped-title-2.md");
    expect(deps.saveFile).toHaveBeenCalledWith("/research/scraped-title-2.md", result.content);
  });

  it("propagates a create error that is not a name collision, without saving", async () => {
    const deps = makeDeps({
      createFile: vi.fn(async () => {
        throw new Error("parent must be a folder");
      }),
    });
    await expect(openResearchCardInBangle(card, deps)).rejects.toThrow("parent must be a folder");
    expect(deps.saveFile).not.toHaveBeenCalled();
    expect(deps.pushEditorRoute).not.toHaveBeenCalled();
  });
});
