// Read-only published editions: markdown files with simple frontmatter.
// Source of truth stays the Vault/Published markdown; this companion
// only reads. Point EDITIONS_DIR at the published folder in production.

import { readdir, readFile } from "node:fs/promises";
import path from "node:path";

export const SLUG_RE = /^[a-z0-9][a-z0-9-]*$/;

export function parseEdition(slug, text) {
  let meta = {};
  let body = text;
  const match = text.match(/^---\n([\s\S]*?)\n---\n?/);
  if (match) {
    body = text.slice(match[0].length);
    for (const line of match[1].split("\n")) {
      const kv = line.match(/^([A-Za-z][\w-]*):\s*(.*)$/);
      if (kv) meta[kv[1].toLowerCase()] = kv[2].trim().replace(/^["']|["']$/g, "");
    }
  }
  const heading = body.match(/^#\s+(.+)$/m);
  return {
    slug,
    title: meta.title || (heading ? heading[1].trim() : slug),
    summary: meta.summary || meta.description || "",
    date: meta.date || "",
    body: body.trim(),
  };
}

export async function listEditions(dir) {
  let names;
  try {
    names = await readdir(dir);
  } catch {
    return [];
  }
  const editions = [];
  for (const name of names.sort()) {
    if (!name.endsWith(".md")) continue;
    const slug = name.slice(0, -3);
    if (!SLUG_RE.test(slug)) continue;
    const text = await readFile(path.join(dir, name), "utf8");
    editions.push(parseEdition(slug, text));
  }
  // Newest first when dates exist, slug order otherwise.
  return editions.sort((a, b) => (b.date || "").localeCompare(a.date || "") || a.slug.localeCompare(b.slug));
}

export async function readEdition(dir, slug) {
  if (!SLUG_RE.test(slug)) return null;
  try {
    const text = await readFile(path.join(dir, `${slug}.md`), "utf8");
    return parseEdition(slug, text);
  } catch {
    return null;
  }
}
