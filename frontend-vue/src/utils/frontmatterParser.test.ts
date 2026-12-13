import { describe, expect, it } from "vitest";
import {
  parseDocument,
  parseYaml,
  serializeDocument,
  validateYaml,
} from "./frontmatterParser";

describe("frontmatter parser", () => {
  it("round-trips supported typed frontmatter without changing the body", () => {
    const markdown = "---\ntitle: Test\ntags: [alpha, beta]\ndraft: false\nrank: 3\n---\n\n# Body\n";
    const parsed = parseDocument(markdown);

    expect(parsed.frontmatter).toEqual({
      title: "Test",
      tags: ["alpha", "beta"],
      draft: false,
      rank: 3,
    });
    expect(parseDocument(serializeDocument(parsed.body, parsed.frontmatter))).toEqual(parsed);
  });

  it("parses CRLF frontmatter", () => {
    const markdown = "---\r\ntitle: CRLF Doc\r\nstatus: draft\r\n---\r\n\r\n# Body\r\n";
    const parsed = parseDocument(markdown);
    expect(parsed.hasFrontmatter).toBe(true);
    expect(parsed.frontmatter).toEqual({ title: "CRLF Doc", status: "draft" });
    expect(parsed.body).toBe("\r\n# Body\r\n");
  });

  it("parses frontmatter preceded by a BOM", () => {
    const markdown = "\uFEFF---\ntitle: BOM Doc\n---\n\n# Body\n";
    const parsed = parseDocument(markdown);
    expect(parsed.hasFrontmatter).toBe(true);
    expect(parsed.frontmatter).toEqual({ title: "BOM Doc" });
    expect(parsed.body).toBe("\n# Body\n");
  });

  it("returns no frontmatter for documents without a block", () => {
    const parsed = parseDocument("# Just a heading\n\nBody.\n");
    expect(parsed.hasFrontmatter).toBe(false);
    expect(parsed.frontmatter).toEqual({});
    expect(parsed.body).toBe("# Just a heading\n\nBody.\n");
  });

  it("treats unterminated frontmatter as body content", () => {
    const markdown = "---\ntitle: Never closed\n\n# Body\n";
    const parsed = parseDocument(markdown);
    expect(parsed.hasFrontmatter).toBe(false);
    expect(parsed.frontmatter).toEqual({});
    expect(parsed.body).toBe(markdown);
  });

  it("parses an empty frontmatter block as an empty object", () => {
    const parsed = parseDocument("---\n\n---\n\n# Body\n");
    expect(parsed.hasFrontmatter).toBe(true);
    expect(parsed.frontmatter).toEqual({});
    expect(parsed.body).toBe("\n# Body\n");
  });

  it("keeps #-prefixed tags and skips #-comment lines", () => {
    const parsed = parseDocument(
      '---\n# a comment line\ntitle: Tagged\ntags: ["#research", "#vue", "#web-scraping"]\n---\n\n# Body\n',
    );
    expect(parsed.frontmatter).toEqual({
      title: "Tagged",
      tags: ["#research", "#vue", "#web-scraping"],
    });
    expect(parseYaml("#comment-key: nope\ntitle: Kept\n")).toEqual({ title: "Kept" });
  });

  it("round-trips repeatedly without drifting", () => {
    const markdown =
      '---\ntitle: "Document Title"\ntags: ["#research", "#vue", "#web-scraping"]\nauthor: "User Name"\ndate: "2026-08-08"\nsource: "https://example.com"\nstatus: "draft"\n---\n\n# Body\n\nText.\n';
    const first = parseDocument(markdown);
    const second = parseDocument(serializeDocument(first.body, first.frontmatter));
    const third = parseDocument(serializeDocument(second.body, second.frontmatter));
    expect(second.frontmatter).toEqual(first.frontmatter);
    expect(third.frontmatter).toEqual(first.frontmatter);
    expect(third.body).toBe(first.body);
  });

  it("unescapes double-quoted scalars and re-escapes multiline values on serialize", () => {
    const markdown =
      '---\ntitle: "He said \\"hi\\""\n_html_source: "<article>\\n<p>x</p>\\n</article>"\n---\n\n# Body\n';
    const parsed = parseDocument(markdown);
    expect(parsed.frontmatter.title).toBe('He said "hi"');
    expect(parsed.frontmatter._html_source).toBe("<article>\n<p>x</p>\n</article>");
    // Serializing must keep the value on one physical line and round-trip.
    const serialized = serializeDocument(parsed.body, parsed.frontmatter);
    const again = parseDocument(serialized);
    expect(again.frontmatter).toEqual(parsed.frontmatter);
    expect(serialized.split("\n").filter((l) => l.startsWith("_html_source:"))).toHaveLength(1);
  });

  it("reports malformed, duplicate, and incomplete fields with line numbers", () => {
    const result = validateYaml("title: One\ninvalid line\ntitle: Two\ntags: [open");

    expect(result.errors).toEqual([
      'Line 2: expected "key: value".',
      'Line 3: duplicate field "title".',
      'Line 4: incomplete value for "tags".',
    ]);
  });
});
