import { describe, expect, it } from "vitest";
import { clampSlideIndex, splitReaderSlides } from "./readerSlides";

describe("splitReaderSlides", () => {
  it("counts intro plus one slide per H2", () => {
    const slides = splitReaderSlides("Intro\n\n## One\nA\n\n## Two\nB", "Guide");
    expect(slides.map((s) => s.title)).toEqual(["Guide", "One", "Two"]);
    expect(slides[1].markdown).toContain("## One");
  });
  it("a document with no H2 is exactly one slide", () => {
    expect(splitReaderSlides("Only prose", "Doc")).toHaveLength(1);
    expect(splitReaderSlides("", "Doc")).toEqual([{ title: "Doc", markdown: "" }]);
  });
  it("never splits inside a fenced code block", () => {
    const slides = splitReaderSlides("Intro\n\n```\n## not a heading\n```\n\n## Real\nB");
    expect(slides.map((s) => s.title)).toEqual(["Document", "Real"]);
  });
  it("clamps the slide index into range", () => {
    expect(clampSlideIndex(9, 3)).toBe(2);
    expect(clampSlideIndex(-1, 3)).toBe(0);
    expect(clampSlideIndex(1, 0)).toBe(0);
  });
});

import { bookSpread, parseReaderControls } from "./readerSlides";
describe("pagination standards", () => {
  it("--- is an explicit slide break, *** and ___ too", () => {
    const slides = splitReaderSlides("Intro\n\n---\n\nSecond\n\n***\n\nThird", "Doc");
    expect(slides).toHaveLength(3);
    expect(slides[1].markdown).toBe("Second");
  });
  it("ignoreRules frontmatter keeps --- inside the slide", () => {
    const md = "---\nuCore:\n  panel:\n    ignoreRules: always\n---\nIntro\n\n---\n\nStill one";
    const controls = parseReaderControls(md);
    expect(controls.honorRules).toBe(false);
    expect(splitReaderSlides("Intro\n\n---\n\nStill one", "Doc", controls)).toHaveLength(1);
  });
  it("parses frontmatter mode, splitOn, columns and spread", () => {
    const controls = parseReaderControls("---\nview: slides\nsplitOn: h3\ncolumns: 2\nspread: book\n---\nBody");
    expect(controls).toEqual({ mode: "slides", splitOn: 3, honorRules: true, columns: 2, spread: "book" });
    expect(splitReaderSlides("Intro\n\n### Deep\nA", "Doc", controls)).toHaveLength(2);
  });
  it("book spread pairs slides and blanks the odd right page", () => {
    expect(bookSpread(["a", "b", "c"], 2)).toEqual({ spreadIndex: 1, spreadCount: 2, left: "c", right: null });
    expect(bookSpread(["a", "b", "c"], 0).right).toBe("b");
  });
});
