import { describe, expect, it } from "vitest";
import {
  presentationOptions,
  presentationProgress,
  splitPresentationPanels,
} from "./presentationView";

const story = `---
uCore:
  view: presentation
  input: story-form
---
# Title

Lead paragraph.

## First panel

Body one.

### Stays inside

Still first.

## Second panel

Body two.
`;

describe("presentationView", () => {
  it("stays in document view without presentation front matter", () => {
    expect(presentationOptions("# Hello\n\n## Section\n")).toBeNull();
  });

  it("detects nested uCore.view presentation even with the flat YAML parser", () => {
    expect(presentationOptions(story)?.splitOn).toBe(2);
  });

  it("splits Story Form panels on H2 and keeps H3 inside the panel", () => {
    const panels = splitPresentationPanels(story, 2);
    expect(panels).toHaveLength(3);
    expect(panels[0]).toContain("Lead paragraph");
    expect(panels[1]).toContain("## First panel");
    expect(panels[1]).toContain("### Stays inside");
    expect(panels[2]).toContain("## Second panel");
    expect(presentationProgress(0, panels.length)).toBe("1 / 3");
  });
});
