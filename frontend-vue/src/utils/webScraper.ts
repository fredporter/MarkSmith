/**
 * @module utils/webScraper
 * @description Create research documents from web URLs with auto-populated frontmatter.
 */
import { SNACKBAR_BASE } from "../api/base";
import { htmlToMarkdown } from "./htmlToMarkdown";

export interface ScrapedContent {
  title: string;
  description: string;
  url: string;
  html?: string;
  text?: string;
  /** Canonical URL declared by the page (`<link rel="canonical">`), if any. */
  canonical?: string | null;
  /** Favicon URL extracted by the backend, if any. */
  favicon?: string | null;
  /** Site label (hostname without `www.`) reported by the backend. */
  site?: string | null;
}

export interface ResearchDocument {
  filename: string;
  content: string; // full markdown with frontmatter
}

/** Convert a URL hostname into a readable source name */
function sourceLabel(url: string): string {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return url;
  }
}

/** Slugify a title into a safe filename */
function toFilename(title: string): string {
  return (
    title
      .toLowerCase()
      .replace(/[^a-z0-9\s-]/g, "")
      .trim()
      .replace(/\s+/g, "-")
      .slice(0, 60) + ".md"
  );
}

/** Attempt to fetch and extract article content via backend scraper */
export async function fetchScrape(url: string): Promise<ScrapedContent | null> {
  try {
    const res = await fetch(`${SNACKBAR_BASE}/api/editor/scrape-web`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url }),
      signal: AbortSignal.timeout(8000),
    });
    if (res.ok) return await res.json();
  } catch {
    // Backend scraper unavailable — fall back to card metadata
  }
  return null;
}

/**
 * Formatted markdown for inserted/captured content: convert the scraped
 * HTML when available (resolving relative URLs against the canonical URL,
 * else the requested URL), else keep the backend's plain-text extraction.
 */
export function scrapedMarkdown(scraped?: ScrapedContent | null): string {
  const baseUrl = scraped?.canonical || scraped?.url;
  const converted = scraped?.html ? htmlToMarkdown(scraped.html, baseUrl) : "";
  return converted || scraped?.text || "";
}

/** Upper bound for the raw HTML retained in frontmatter, in characters. */
export const HTML_SOURCE_LIMIT = 100_000;

/**
 * Encode raw HTML as a single-line frontmatter value so it survives the
 * subset YAML parser (one `key: value` per line; multiline values would
 * break it). JSON string encoding escapes every newline/quote, so the
 * stored value is one physical line that `parseDocument` reads back as a
 * string; `decodeHtmlSource` reverses it. Oversized payloads are truncated
 * to {@link HTML_SOURCE_LIMIT} so a research document stays editable.
 */
export function encodeHtmlSource(html: string): string {
  const bounded = html.length > HTML_SOURCE_LIMIT ? html.slice(0, HTML_SOURCE_LIMIT) : html;
  return JSON.stringify(bounded);
}

/** Reverse {@link encodeHtmlSource}; returns the raw value when not JSON. */
export function decodeHtmlSource(value: unknown): string {
  if (typeof value !== "string" || !value) return "";
  try {
    const parsed: unknown = JSON.parse(value);
    if (typeof parsed === "string") return parsed;
  } catch {
    // Value came back through the YAML subset parser (outer quotes already
    // stripped, escapes kept): try the wrapped form before giving up.
    try {
      const parsed: unknown = JSON.parse(`"${value}"`);
      if (typeof parsed === "string") return parsed;
    } catch {
      /* not an encoded value — return as-is */
    }
  }
  return value;
}

/** Build a research document markdown string from card metadata (no scrape needed) */
export function buildResearchDocument(
  card: { title: string; description: string; url: string; tags?: string[] },
  scraped?: ScrapedContent | null,
): ResearchDocument {
  const title = scraped?.title || card.title;
  const description = scraped?.description || card.description;
  const tags = card.tags ?? [];
  const today = new Date().toISOString().slice(0, 10);
  const source = scraped?.site || sourceLabel(card.url);
  const canonical = scraped?.canonical || card.url;
  const favicon = scraped?.favicon || null;

  const frontmatter = [
    `---`,
    `title: "${title.replace(/"/g, '\\"')}"`,
    `source: "${card.url}"`,
    `site: "${source}"`,
    favicon ? `favicon: "${favicon.replace(/"/g, '\\"')}"` : null,
    `canonical: "${canonical.replace(/"/g, '\\"')}"`,
    `date: "${today}"`,
    `type: research`,
    `status: draft`,
    tags.length ? `tags: [${tags.join(", ")}]` : null,
    // Raw scraped HTML kept for reference on a single physical line (see
    // encodeHtmlSource); omitted when the scrape returned no HTML.
    scraped?.html ? `_html_source: ${encodeHtmlSource(scraped.html)}` : null,
    `---`,
  ]
    .filter(Boolean)
    .join("\n");

  const content = scrapedMarkdown(scraped);
  const body = content
    ? `# ${title}\n\n> Source: [${source}](${card.url})\n\n${content}`
    : `# ${title}\n\n> Source: [${source}](${card.url})\n\n${description}\n\n---\n\n_Open original for full content._`;

  return {
    filename: toFilename(title),
    content: `${frontmatter}\n\n${body}`,
  };
}
