/**
 * Presentation View helpers. Default readers stay in document view.
 * A document enters Presentation View only when front matter asks for it.
 */
import { parseDocument } from "./frontmatterParser";

export interface PresentationOptions {
  splitOn: number;
  allowBack: boolean;
  showProgress: boolean;
}

const HEADING = /^(#{1,6})\s+/;

export function presentationOptions(markdown: string): PresentationOptions | null {
  const { frontmatter, body } = parseDocument(markdown);
  const nested = frontmatter.uCore;
  const view =
    (typeof nested === "object" && nested && "view" in nested
      ? String((nested as { view?: unknown }).view)
      : "") ||
    String(frontmatter.view || "") ||
    nestedViewFromSource(markdown);
  if (view !== "presentation") return null;
  const split = String(
    (typeof nested === "object" && nested && "splitOn" in nested
      ? (nested as { splitOn?: unknown }).splitOn
      : "") ||
      frontmatter.splitOn ||
      "h2",
  );
  const level = Number(String(split).replace(/^h/i, "")) || 2;
  return {
    splitOn: Math.min(6, Math.max(1, level)),
    allowBack: frontmatter.allowBack !== false,
    showProgress: frontmatter.showProgress !== false,
  };
  void body;
}

function nestedViewFromSource(markdown: string): string {
  const match = markdown.match(/^\uFEFF?---\r?\n([\s\S]*?)\r?\n---/);
  if (!match) return "";
  const block = match[1];
  if (!/^uCore:\s*$/m.test(block) && !/^uCore:\s*\S/m.test(block)) {
    const inline = block.match(/^\s*view:\s*presentation\s*$/m);
    return inline ? "presentation" : "";
  }
  const view = block.match(/^\s*view:\s*presentation\s*$/m);
  return view ? "presentation" : "";
}

export function splitPresentationPanels(markdown: string, splitOn = 2): string[] {
  const { body } = parseDocument(markdown);
  const lines = body.split(/\r?\n/);
  const panels: string[][] = [[]];
  for (const line of lines) {
    const heading = line.match(HEADING);
    if (heading && heading[1].length === splitOn && panels[panels.length - 1].some((row) => row.trim())) {
      panels.push([line]);
      continue;
    }
    panels[panels.length - 1].push(line);
  }
  return panels
    .map((panel) => panel.join("\n").trim())
    .filter((panel, index) => panel || index === 0);
}

export function presentationProgress(index: number, total: number): string {
  return `${index + 1} / ${total}`;
}
