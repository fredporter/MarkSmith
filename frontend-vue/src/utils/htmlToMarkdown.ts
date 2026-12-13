/**
 * @module utils/htmlToMarkdown
 * @description Converts HTML strings to Markdown preserving structure.
 * No external dependencies — stdlib DOM parsing only.
 */

/** Placeholder used when a scraped image has no usable src. */
const MISSING_IMAGE = "![image]()";

/**
 * Tags that never carry article content: page chrome and non-content
 * embeds. Their subtrees are always dropped.
 */
const SKIP_TAGS = new Set([
  "nav", "header", "footer", "aside", "script", "style", "noscript",
  "svg", "iframe", "form", "button", "input", "select", "textarea", "object", "embed",
]);

/**
 * Class/id tokens that mark chrome or advertising even when the element tag
 * itself (div/section) looks content-like. Matched on whole tokens so e.g.
 * `sidebar-article` (article prose) is not stripped while `sidebar` is.
 */
const CHROME_TOKENS = [
  "nav", "navigation", "header", "footer", "sidebar", "menu", "breadcrumb",
  "cookie", "consent", "popup", "modal", "newsletter", "signup", "subscribe",
  "advert", "ad-", "-ad", "ads", "promo", "promo-", "social", "share", "related",
  "recommended", "comment", "comments", "disqus", "toolbar", "pagination",
  "widget", "banner", "masthead",
];

function hasChromeToken(el: Element): boolean {
  const tokens = `${el.getAttribute("class") ?? ""} ${el.getAttribute("id") ?? ""}`
    .toLowerCase();
  return CHROME_TOKENS.some((t) =>
    t.endsWith("-")
      ? tokens.includes(t)
      : tokens.split(/[^a-z0-9]+/).some((part) => part === t || part.startsWith(`${t}-`) || part.endsWith(`-${t}`)),
  );
}

/**
 * Resolve a possibly-relative href/src against the page base URL.
 * Protocol-relative URLs inherit the base scheme; fragment-only links stay
 * fragments; javascript:/data:/mailto: are left untouched by callers that
 * filter before calling. Returns the raw value when no base is available.
 */
function resolveUrl(raw: string, baseUrl?: string): string {
  const value = (raw ?? "").trim();
  if (!value) return value;
  if (!baseUrl) return value;
  try {
    return new URL(value, baseUrl).toString();
  } catch {
    return value;
  }
}

/**
 * Convert an HTML string to Markdown text.
 * Full documents are reduced to their article/main/body before conversion so
 * page chrome (head metadata, nav) never leaks into the inserted markdown.
 * When the document has no usable article/main, the longest text-bearing
 * candidate (article/main/section/div/body) wins so blog/docs pages whose
 * prose lives in a plain div still convert.
 *
 * `baseUrl` (the scraped page URL or its canonical) resolves relative
 * link/image URLs to absolute ones; a `<base href>` in the page wins.
 * Returns "" for empty or non-string input; callers fall back to plain text.
 */
export function htmlToMarkdown(html: string, baseUrl?: string): string {
  if (!html || typeof html !== "string" || typeof window === "undefined") return "";
  const doc = new DOMParser().parseFromString(html, "text/html");
  const baseHref = doc.querySelector("base[href]")?.getAttribute("href") ?? undefined;
  const effectiveBase = baseUrl ? resolveUrl(baseHref ?? "", baseUrl) || baseUrl : baseHref;
  const root = pickContentRoot(doc);
  if (!root) return "";
  return cleanup(nodeToMarkdown(root, 0, effectiveBase)).trim();
}

/** Longest text-bearing content candidate; prefers article/main semantics. */
function pickContentRoot(doc: Document): Element | null {
  const semantic = doc.querySelector("article") ?? doc.querySelector("main");
  if (semantic && (semantic.textContent ?? "").trim().length >= 40) return semantic;
  const candidates = Array.from(
    doc.querySelectorAll("article, main, section, div, body"),
  ).filter((el) => !hasChromeToken(el));
  let best: Element | null = semantic;
  let bestLen = semantic ? (semantic.textContent ?? "").trim().length : 0;
  for (const el of candidates) {
    const len = (el.textContent ?? "").trim().length;
    if (len > bestLen) {
      best = el;
      bestLen = len;
    }
  }
  return best ?? doc.body;
}

function cleanup(markdown: string): string {
  return markdown
    .replace(/[ \t]+\n/g, "\n")
    .replace(/\n{3,}/g, "\n\n");
}

function nodeToMarkdown(node: Node, depth: number, baseUrl?: string): string {
  if (node.nodeType === Node.TEXT_NODE) {
    return (node.textContent ?? "").replace(/\s+/g, " ");
  }

  if (node.nodeType !== Node.ELEMENT_NODE) return "";

  const el = node as Element;
  const tag = el.tagName.toLowerCase();
  if (SKIP_TAGS.has(tag)) return "";
  // Strip chrome/ad subtrees (except the root itself, handled by
  // pickContentRoot so a classless article root still converts).
  if (depth > 0 && (tag === "div" || tag === "section") && hasChromeToken(el)) return "";

  const children = () =>
    Array.from(el.childNodes)
      .map((c) => nodeToMarkdown(c, depth + 1, baseUrl))
      .join("");

  switch (tag) {
    case "h1":
      return `\n\n# ${children().trim()}\n\n`;
    case "h2":
      return `\n\n## ${children().trim()}\n\n`;
    case "h3":
      return `\n\n### ${children().trim()}\n\n`;
    case "h4":
      return `\n\n#### ${children().trim()}\n\n`;
    case "h5":
      return `\n\n##### ${children().trim()}\n\n`;
    case "h6":
      return `\n\n###### ${children().trim()}\n\n`;
    case "p":
      return `\n\n${children().trim()}\n\n`;
    case "br":
      return "\n";
    case "hr":
      return "\n\n---\n\n";
    case "strong":
    case "b":
      return `**${children()}**`;
    case "em":
    case "i":
      return `_${children()}_`;
    case "s":
    case "del":
      return `~~${children()}~~`;
    case "code": {
      const text = el.textContent ?? "";
      if (el.parentElement?.tagName.toLowerCase() === "pre") return text;
      return `\`${text}\``;
    }
    case "pre": {
      const codeEl = el.querySelector("code");
      const lang = codeEl?.className.replace(/^language-/, "") ?? "";
      const content = codeEl?.textContent ?? el.textContent ?? "";
      return `\n\n\`\`\`${lang}\n${content.trim()}\n\`\`\`\n\n`;
    }
    case "blockquote":
      return `\n\n${children()
        .trim()
        .split("\n")
        .map((l) => `> ${l}`)
        .join("\n")}\n\n`;
    case "a": {
      const href = el.getAttribute("href") ?? "";
      const text = children().trim();
      if (!href || /^(javascript|data|vbscript):/i.test(href.trim())) return text;
      return `[${text}](${resolveUrl(href, baseUrl)})`;
    }
    case "img": {
      // Prefer a real src; fall back to lazy-load data-src / srcset.
      const srcset = el.getAttribute("srcset") ?? el.getAttribute("data-srcset") ?? "";
      const srcsetUrl = srcset.trim().split(/\s+/)[0]?.split(",")[0] ?? "";
      const rawSrc =
        el.getAttribute("src") || el.getAttribute("data-src") || srcsetUrl;
      const alt = el.getAttribute("alt") ?? "";
      const src = rawSrc && !rawSrc.startsWith("data:") ? resolveUrl(rawSrc, baseUrl) : "";
      return src ? `![${alt}](${src})` : MISSING_IMAGE;
    }
    case "ul":
      return `\n\n${listItems(el, "- ", baseUrl)}\n\n`;
    case "ol":
      return `\n\n${listItems(el, "1. ", baseUrl)}\n\n`;
    case "li":
      return children().trim();
    case "figure": {
      const inner = children().trim();
      return inner ? `\n\n${inner}\n\n` : "";
    }
    case "figcaption":
      return `\n\n*${children().trim()}*\n\n`;
    case "table":
      return tableToMarkdown(el);
    case "thead":
    case "tbody":
    case "tr":
    case "td":
    case "th":
      return children(); // handled by tableToMarkdown
    default:
      return children();
  }
}

function listItems(el: Element, prefix: string, baseUrl?: string): string {
  return Array.from(el.querySelectorAll(":scope > li"))
    .map((li) => `${prefix}${nodeToMarkdown(li, 0, baseUrl).trim()}`)
    .join("\n");
}

function tableToMarkdown(table: Element): string {
  const rows = Array.from(table.querySelectorAll("tr"));
  if (!rows.length) return "";

  const toRow = (tr: Element) =>
    Array.from(tr.querySelectorAll("th, td"))
      .map((cell) => cell.textContent?.trim().replace(/\|/g, "\\|") ?? "")
      .join(" | ");

  const header = toRow(rows[0]);
  const sep = rows[0].querySelectorAll("th, td").length;
  const divider = Array(sep).fill("---").join(" | ");
  const body = rows.slice(1).map(toRow).join("\n");

  return `\n\n| ${header} |\n| ${divider} |\n${body ? `| ${body.split("\n").join(" |\n| ")} |` : ""}\n\n`;
}
