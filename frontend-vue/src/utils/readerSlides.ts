/**
 * Reader Slides mode pagination (docs/USX-READER-MODES.md).
 * One slide per H2 section; content before the first H2 (title/intro)
 * is slide 1. A document with no H2 is exactly one slide, so the page
 * count is always accounted: slides.length >= 1 for non-empty input.
 * Fenced code blocks never split. The sidebar index lists these
 * titles and nothing else in Slides mode.
 */
export interface ReaderSlide {
  title: string;
  markdown: string;
}

export type ReaderMode = "document" | "slides";

export function splitReaderSlides(markdown: string, fallbackTitle = "Document", options: SplitOptions = {}): ReaderSlide[] {
  const body = (markdown || "").trim();
  if (!body) return [{ title: fallbackTitle, markdown: "" }];
  const slides: ReaderSlide[] = [];
  let title = fallbackTitle;
  let lines: string[] = [];
  let inFence = false;
  const flush = () => {
    const text = lines.join("\n").trim();
    if (text || slides.length === 0) slides.push({ title, markdown: text });
    lines = [];
  };
  for (const line of body.split("\n")) {
    if (/^\s*(```|~~~)/.test(line)) inFence = !inFence;
    const level = options.splitOn ?? 2;
    const heading = !inFence && line.match(new RegExp(`^#{${level}}\\s+(.+?)\\s*#*\\s*$`));
    // Explicit page/slide break: a thematic break on its own line.
    const rule = !inFence && (options.honorRules ?? true) && /^\s*(---+|\*\*\*+|___+)\s*$/.test(line);
    if (heading) {
      flush();
      title = heading[1].replace(/[#*_`]/g, "").trim() || fallbackTitle;
      lines.push(line);
    } else if (rule) {
      flush();
      title = fallbackTitle;
    } else {
      lines.push(line);
    }
  }
  flush();
  return slides.filter((slide, index) => slide.markdown || index === 0);
}

export function clampSlideIndex(index: number, count: number): number {
  if (!Number.isFinite(index) || count <= 0) return 0;
  return Math.min(Math.max(0, Math.trunc(index)), count - 1);
}

/** Frontmatter reader controls (docs/USX-PAGINATION.md). Top-level or
 * nested under uCore:/panel: — parsed from source, never rewritten. */
export interface ReaderControls {
  mode: ReaderMode | "presentation" | null;
  splitOn: number;
  honorRules: boolean;
  columns: 1 | 2 | 3;
  spread: "single" | "book";
}

export function parseReaderControls(markdown: string): ReaderControls {
  const block = (markdown || "").match(/^\uFEFF?---\r?\n([\s\S]*?)\r?\n---/)?.[1] ?? "";
  const field = (name: string) =>
    block.match(new RegExp(`^\\s*${name}:\\s*(\\S+)\\s*$`, "mi"))?.[1]?.toLowerCase();
  const view = field("view") || field("mode");
  const split = Number(String(field("spliton") || "h2").replace(/^h/i, "")) || 2;
  const columns = Number(field("columns")) || 1;
  return {
    mode: view === "slides" || view === "document" || view === "presentation" ? view : null,
    splitOn: Math.min(6, Math.max(1, split)),
    honorRules: field("ignorerules") !== "always" && field("pagebreaks") !== "ignore",
    columns: (columns >= 3 ? 3 : columns === 2 ? 2 : 1) as 1 | 2 | 3,
    spread: field("spread") === "book" ? "book" : "single",
  };
}

export interface SplitOptions {
  splitOn?: number;
  honorRules?: boolean;
}

/** Book spread pairing: slides (1|2)(3|4)…, odd last slide blank right. */
export function bookSpread<T>(slides: readonly T[], index: number) {
  const spreadCount = Math.ceil(slides.length / 2);
  const spreadIndex = spreadCount === 0 ? 0 : Math.min(spreadCount - 1, Math.max(0, Math.floor(index / 2)));
  return {
    spreadIndex,
    spreadCount,
    left: slides[spreadIndex * 2] ?? null,
    right: slides[spreadIndex * 2 + 1] ?? null,
  };
}
