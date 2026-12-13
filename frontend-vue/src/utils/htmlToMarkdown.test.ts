// @vitest-environment jsdom

import { describe, expect, it } from "vitest";
import { htmlToMarkdown } from "./htmlToMarkdown";

describe("htmlToMarkdown", () => {
  it("preserves headings, emphasis, links and lists from a news article", () => {
    const html = `<!doctype html><html><head><title>Story · Site</title></head><body>
      <nav>Home | Ads</nav>
      <article>
        <h2>Main point</h2>
        <p>Some <strong>bold</strong> and <em>italic</em> text with a
        <a href="https://example.com/more">link</a>.</p>
        <ul><li>First</li><li>Second</li></ul>
      </article>
    </body></html>`;
    const md = htmlToMarkdown(html);
    expect(md).toContain("## Main point");
    expect(md).toContain("**bold**");
    expect(md).toContain("_italic_");
    expect(md).toContain("[link](https://example.com/more)");
    expect(md).toContain("- First");
    expect(md).not.toContain("Home | Ads");
    expect(md).not.toContain("Story · Site");
  });

  it("converts tables and code blocks on a docs page", () => {
    const html = `<main>
      <h3>Install</h3>
      <pre><code class="language-bash">npm install demo\n</code></pre>
      <table>
        <thead><tr><th>Option</th><th>Default</th></tr></thead>
        <tbody><tr><td>port</td><td>8080</td></tr></tbody>
      </table>
    </main>`;
    const md = htmlToMarkdown(html);
    expect(md).toContain("### Install");
    expect(md).toContain("```bash");
    expect(md).toContain("npm install demo");
    expect(md).toContain("| Option | Default |");
    expect(md).toContain("| --- | --- |");
    expect(md).toContain("| port | 8080 |");
  });

  it("keeps images with alt text and handles a missing src", () => {
    const md = htmlToMarkdown(
      `<article><p>Chart:</p><img src="https://cdn.example.com/c.png" alt="Growth chart"><img alt="no src"></article>`,
    );
    expect(md).toContain("![Growth chart](https://cdn.example.com/c.png)");
    expect(md).toContain("![image]()");
  });

  it("returns an empty string for empty input (callers fall back to text)", () => {
    expect(htmlToMarkdown("")).toBe("");
    expect(htmlToMarkdown("<script>only chrome</script>")).toBe("");
  });

  it("converts a blog page with nested lists, a table, code and images", () => {
    const html = `<!doctype html><html><head><title>Post · Blog</title></head><body>
      <header>Site chrome</header>
      <article>
        <h1>Shipping the widget</h1>
        <p>Today we <em>shipped</em> it. See the
        <a href="https://example.com/release-notes">release notes</a>.</p>
        <h2>What changed</h2>
        <ul>
          <li>Core
            <ul><li>Nested detail one</li><li>Nested detail two</li></ul>
          </li>
          <li>Docs</li>
        </ul>
        <ol><li>Install</li><li>Run</li><li>Verify</li></ol>
        <pre><code class="language-ts">const ready = true;\n</code></pre>
        <table>
          <thead><tr><th>Plan</th><th>Price</th></tr></thead>
          <tbody><tr><td>Free</td><td>0</td></tr><tr><td>Pro</td><td>10</td></tr></tbody>
        </table>
        <p><img src="https://cdn.example.com/shot.png" alt="Screenshot"></p>
        <blockquote><p>It just works.</p></blockquote>
      </article>
      <footer>Copyright</footer>
    </body></html>`;
    const md = htmlToMarkdown(html);
    expect(md).toContain("# Shipping the widget");
    expect(md).toContain("_shipped_");
    expect(md).toContain("[release notes](https://example.com/release-notes)");
    expect(md).toContain("## What changed");
    expect(md).toContain("- Core");
    expect(md).toContain("- Nested detail one");
    expect(md).toContain("- Nested detail two");
    expect(md).toContain("1. Install");
    expect(md).toContain("```ts");
    expect(md).toContain("const ready = true;");
    expect(md).toContain("| Plan | Price |");
    expect(md).toContain("| Free | 0 |");
    expect(md).toContain("| Pro | 10 |");
    expect(md).toContain("![Screenshot](https://cdn.example.com/shot.png)");
    expect(md).toContain("> It just works.");
    expect(md).not.toContain("Site chrome");
    expect(md).not.toContain("Copyright");
  });

  it("converts a docs page with inline code, a rule and strikethrough", () => {
    const html = `<main>
      <h2>Configuration</h2>
      <p>Set <code>port</code> in the config file. <s>Old flag</s> is removed.</p>
      <hr>
      <p>Next <strong>step</strong> below.</p>
    </main>`;
    const md = htmlToMarkdown(html);
    expect(md).toContain("## Configuration");
    expect(md).toContain("`port`");
    expect(md).toContain("~~Old flag~~");
    expect(md).toContain("---");
    expect(md).toContain("**step**");
  });

  it("falls back to the body when there is no article or main element", () => {
    const md = htmlToMarkdown(
      `<html><body><h2>Loose page</h2><p>Loose <b>body</b> text.</p></body></html>`,
    );
    expect(md).toContain("## Loose page");
    expect(md).toContain("**body**");
  });

  it("resolves relative links and images against the base URL", () => {
    const html = `<article><h2>Links</h2><p>See <a href="../guide/install">the guide</a> and <a href="//cdn.example.com/x">cdn</a>.</p><p><img src="/assets/chart.png" alt="Chart"></p></article>`;
    const md = htmlToMarkdown(html, "https://example.com/docs/widget/v2");
    expect(md).toContain("[the guide](https://example.com/docs/guide/install)");
    expect(md).toContain("[cdn](https://cdn.example.com/x)");
    expect(md).toContain("![Chart](https://example.com/assets/chart.png)");
  });

  it("honours a <base href> over the page URL", () => {
    const html = `<html><head><base href="https://docs.example.com/v2/"></head><body><article><p><a href="install">Install</a></p></article></body></html>`;
    const md = htmlToMarkdown(html, "https://example.com/story");
    expect(md).toContain("[Install](https://docs.example.com/v2/install)");
  });

  it("uses lazy-load image sources and captions figures", () => {
    const html = `<article><figure><img data-src="https://cdn.example.com/lazy.png" alt="Lazy"><figcaption>Figure 1: lazy load</figcaption></figure></article>`;
    const md = htmlToMarkdown(html);
    expect(md).toContain("![Lazy](https://cdn.example.com/lazy.png)");
    expect(md).toContain("*Figure 1: lazy load*");
  });

  it("strips ads, sidebars and share chrome inside the article", () => {
    const html = `<body><article>
      <h2>Real story</h2>
      <p>Article prose that should survive conversion intact here.</p>
      <div class="ad-banner">Buy our widget now</div>
      <div class="sidebar">Subscribe to the newsletter</div>
      <div class="social-share">Share on social media</div>
      <aside>Related stories you may like</aside>
      <p>Closing paragraph with the actual answer in it.</p>
    </article></body>`;
    const md = htmlToMarkdown(html);
    expect(md).toContain("## Real story");
    expect(md).toContain("Closing paragraph");
    expect(md).not.toContain("Buy our widget");
    expect(md).not.toContain("Subscribe to the newsletter");
    expect(md).not.toContain("Share on social");
    expect(md).not.toContain("Related stories");
  });

  it("extracts content living in a plain div when no article exists", () => {
    const html = `<html><body>
      <nav>Home | Docs | Blog</nav>
      <div class="post-content">
        <h2>Div story</h2>
        <p>Long enough body text in a plain div for the heuristic to pick it.</p>
      </div>
      <footer>Copyright 2026</footer>
    </body></html>`;
    const md = htmlToMarkdown(html);
    expect(md).toContain("## Div story");
    expect(md).not.toContain("Home | Docs");
    expect(md).not.toContain("Copyright 2026");
  });
});
