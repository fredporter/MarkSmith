// HTML rendering for people. Agents get the markdown source via
// c.markdown() in app.mjs; both faces are built from the same edition
// records, so they cannot drift. Styling: canonical usx.css (USX 3.6.0,
// uico 0.12.0 under USX tokens) + public/companion.css, token-only,
// no inline styling.

export function escapeHtml(text) {
  return String(text)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function inline(text) {
  return escapeHtml(text)
    .replace(/\[([^\]]+)\]\((https?:[^)\s]+|\/[^)\s]*)\)/g, '<a href="$2">$1</a>')
    .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
    .replace(/(^|[^*])\*([^*\n]+)\*/g, "$1<em>$2</em>")
    .replace(/`([^`]+)`/g, "<code>$1</code>");
}

// Deliberately small markdown subset for published editions:
// headings, paragraphs, lists, blockquotes, rules, inline marks.
// Raw HTML in the source is escaped, never passed through.
export function markdownToHtml(markdown) {
  const out = [];
  const lines = markdown.split("\n");
  let list = null;
  const closeList = () => {
    if (list) out.push(`</${list}>`);
    list = null;
  };
  for (const line of lines) {
    const heading = line.match(/^(#{1,4})\s+(.*)$/);
    const bullet = line.match(/^[-*]\s+(.*)$/);
    const numbered = line.match(/^\d+[.)]\s+(.*)$/);
    if (heading) {
      closeList();
      const level = heading[1].length;
      out.push(`<h${level}>${inline(heading[2])}</h${level}>`);
    } else if (bullet || numbered) {
      const kind = bullet ? "ul" : "ol";
      if (list !== kind) {
        closeList();
        out.push(`<${kind}>`);
        list = kind;
      }
      out.push(`<li>${inline((bullet || numbered)[1])}</li>`);
    } else if (/^---+$/.test(line.trim())) {
      closeList();
      out.push("<hr>");
    } else if (line.startsWith("> ")) {
      closeList();
      out.push(`<blockquote><p>${inline(line.slice(2))}</p></blockquote>`);
    } else if (line.trim() === "") {
      closeList();
    } else {
      closeList();
      out.push(`<p>${inline(line.trim())}</p>`);
    }
  }
  closeList();
  return out.join("\n");
}

export function page({ title, main }) {
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${escapeHtml(title)} · Editions</title>
<link rel="stylesheet" href="/usx.css">
<link rel="stylesheet" href="/companion.css">
</head>
<body class="usx-reader">
<header class="topbar"><a class="usx-nav-home" href="/">Editions</a></header>
<main class="site-main">
${main}
</main>
<footer class="site-footer">Published editions · ovr pilot companion · agents: ask for <code>Accept: text/markdown</code> or use the MCP tools at <code>/mcp</code></footer>
</body>
</html>
`;
}

export function indexMain(editions, formHtml) {
  const cards = editions
    .map(
      (e) => `<li><a class="usx-catalogue-card" href="/editions/${e.slug}">
<span class="usx-catalogue-card__body">
<span class="usx-catalogue-card__title">${escapeHtml(e.title)}</span>
${e.date ? `<span class="usx-catalogue-card__meta">${escapeHtml(e.date)}</span>` : ""}
${e.summary ? `<span class="usx-catalogue-card__hint">${escapeHtml(e.summary)}</span>` : ""}
</span></a></li>`,
    )
    .join("\n");
  return `<article class="usx-article usx-prose">
<h1>Editions</h1>
<p class="lede">Published editions, readable by people and agents alike. Every page here also answers as Markdown and as an MCP tool — same route, three faces.</p>
<ul class="usx-catalogue">
${cards}
</ul>
<h2>Enquire</h2>
${formHtml}
</article>`;
}

export function editionMain(edition, formHtml) {
  return `<article class="usx-article usx-prose">
<p><a href="/">← All editions</a></p>
${markdownToHtml(edition.body)}
<h2>Enquire about this edition</h2>
${formHtml}
</article>`;
}

export function thanksMain(name) {
  return `<article class="usx-article usx-prose">
<h1>Thanks${name ? `, ${escapeHtml(name)}` : ""}</h1>
<p>Your enquiry landed in the inbox as a markdown file. We will be in touch.</p>
<p><a href="/">← All editions</a></p>
</article>`;
}

export function rateLimitedMain() {
  return `<article class="usx-article usx-prose">
<h1>Too many enquiries</h1>
<p>Please wait a minute and try again.</p>
<p><a href="/">← All editions</a></p>
</article>`;
}

export function notFoundMain(slug) {
  return `<article class="usx-article usx-prose">
<h1>Not found</h1>
<p>No published edition called <code>${escapeHtml(slug)}</code>.</p>
<p><a href="/">← All editions</a></p>
</article>`;
}
