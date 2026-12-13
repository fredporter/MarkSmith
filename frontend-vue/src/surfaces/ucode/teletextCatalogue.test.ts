import { describe, expect, it } from "vitest";
import {
  buildTeletextLibraries,
  isSonicCataloguePage,
  normalizeLibrarySearchPayload,
  readLibrarySearchResponse,
  sonicTeletextFallbackLines,
} from "./teletextCatalogue";

describe("Teletext catalogue adapter", () => {
  it("groups valid Markdown results into the configured page ranges", () => {
    const publicDocuments = normalizeLibrarySearchPayload({
      results: [
        { path: "docs/a.md", filename: "a.md", tags: ["doc-sites"], preview: "Docs", extension: "md" },
        { path: "learn/b.md", filename: "b.md", tags: ["learning"], preview: "Learn", extension: "markdown" },
        { path: "docs/c.txt", filename: "c.txt", tags: ["doc-sites"], preview: "Text", extension: "txt" },
        { path: "global-knowledge/d.md", filename: "d.md", tags: ["global-knowledge"], preview: "Know", extension: "md" },
      ],
    });
    const libraries = buildTeletextLibraries(new Map([
      ["public", publicDocuments],
    ]));

    expect(libraries.map(library => [library.id, library.page, library.docs.map(doc => doc.path)])).toEqual([
      ["documentation", 200, ["docs/a.md"]],
      ["knowledge", 300, ["global-knowledge/d.md"]],
      ["learning", 400, ["learn/b.md"]],
    ]);
  });

  it("names only P600-P609 as Sonic catalogue pages", () => {
    expect(isSonicCataloguePage(600)).toBe(true);
    expect(isSonicCataloguePage(609)).toBe(true);
    expect(isSonicCataloguePage(599)).toBe(false);
    expect(isSonicCataloguePage(610)).toBe(false);
    expect(isSonicCataloguePage(100)).toBe(false);
  });

  it.each([600, 601, 605, 609])(
    "renders a ready catalogue's missing page %s as unverified, never loading",
    (page) => {
      const lines = sonicTeletextFallbackLines(page, "ready", false);

      expect(lines?.[0]).toBe("  UNVERIFIED");
      expect(lines?.join("\n")).toContain(`Page ${page} is not verified`);
      expect(lines?.join("\n")).not.toContain("Loading");
      expect(lines?.join("\n")).toContain("Main index");
    },
  );

  it("keeps loading/unavailable fallbacks while the catalogue is not ready", () => {
    expect(sonicTeletextFallbackLines(603, "loading", false)?.[0]).toBe("  Loading Sonic catalogue");
    expect(sonicTeletextFallbackLines(603, "idle", false)?.[0]).toBe("  Loading Sonic catalogue");
    expect(sonicTeletextFallbackLines(603, "unavailable", false)?.[0]).toBe("  Sonic catalogue unavailable");
  });

  it("defers to the provider's own page when one resolves, and ignores other pages", () => {
    expect(sonicTeletextFallbackLines(600, "ready", true)).toBeNull();
    expect(sonicTeletextFallbackLines(600, "loading", true)).toBeNull();
    expect(sonicTeletextFallbackLines(100, "ready", false)).toBeNull();
    expect(sonicTeletextFallbackLines(700, "unavailable", false)).toBeNull();
  });

  it("rejects malformed successful and unavailable search responses", async () => {
    expect(() => normalizeLibrarySearchPayload({ results: "not-an-array" }))
      .toThrow("invalid results payload");
    await expect(readLibrarySearchResponse({ ok: false, status: 503, json: async () => ({}) }, "public"))
      .rejects.toThrow("HTTP 503 (public)");
  });
});