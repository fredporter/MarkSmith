/**
 * @module utils/frontmatterParser
 * @description Extract, parse, serialize YAML frontmatter from markdown strings.
 */

export interface Frontmatter {
  [key: string]: unknown;
}

export interface ParsedDocument {
  frontmatter: Frontmatter;
  body: string;
  hasFrontmatter: boolean;
}

export interface YamlValidationResult {
  value: Frontmatter;
  errors: string[];
}

const FRONTMATTER_REGEX = /^\uFEFF?---\r?\n([\s\S]*?)\r?\n---\r?\n?/;

/** Split markdown into frontmatter object + body content */
export function parseDocument(markdown: string): ParsedDocument {
  const match = FRONTMATTER_REGEX.exec(markdown);
  if (!match) {
    return { frontmatter: {}, body: markdown, hasFrontmatter: false };
  }
  return {
    frontmatter: parseYaml(match[1]),
    body: markdown.slice(match[0].length),
    hasFrontmatter: true,
  };
}

/** Reconstruct markdown with updated frontmatter */
export function serializeDocument(
  body: string,
  frontmatter: Frontmatter,
): string {
  if (Object.keys(frontmatter).length === 0) return body;
  const normalizedBody = body.replace(/^(?:\r?\n)+/, "");
  return `---\n${stringifyYaml(frontmatter)}---\n\n${normalizedBody}`;
}

/** Parse a minimal YAML string into a plain object (no external deps) */
export function parseYaml(yaml: string): Frontmatter {
  const result: Frontmatter = {};
  for (const line of yaml.split("\n")) {
    const colonIdx = line.indexOf(":");
    if (colonIdx === -1) continue;
    const key = line.slice(0, colonIdx).trim();
    if (!key || key.startsWith("#")) continue;
    const rawValue = line.slice(colonIdx + 1).trim();
    result[key] = parseYamlValue(rawValue);
  }
  return result;
}

/** Validate the supported frontmatter subset and return actionable line errors. */
export function validateYaml(yaml: string): YamlValidationResult {
  const value: Frontmatter = {};
  const errors: string[] = [];
  const seen = new Set<string>();
  yaml.split("\n").forEach((line, index) => {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith("#")) return;
    const colonIdx = line.indexOf(":");
    if (colonIdx < 1) {
      errors.push(`Line ${index + 1}: expected "key: value".`);
      return;
    }
    const key = line.slice(0, colonIdx).trim();
    const rawValue = line.slice(colonIdx + 1).trim();
    if (!/^[A-Za-z][A-Za-z0-9_-]*$/.test(key)) {
      errors.push(`Line ${index + 1}: invalid field name "${key}".`);
      return;
    }
    if (seen.has(key)) {
      errors.push(`Line ${index + 1}: duplicate field "${key}".`);
      return;
    }
    if (
      (rawValue.startsWith("[") && !rawValue.endsWith("]")) ||
      (rawValue.startsWith('"') && !rawValue.endsWith('"')) ||
      (rawValue.startsWith("'") && !rawValue.endsWith("'"))
    ) {
      errors.push(`Line ${index + 1}: incomplete value for "${key}".`);
      return;
    }
    seen.add(key);
    value[key] = parseYamlValue(rawValue);
  });
  return { value, errors };
}

/** Serialize a plain object to YAML lines */
export function stringifyYaml(obj: Frontmatter): string {
  return (
    Object.entries(obj)
      .map(([k, v]) => `${k}: ${formatYamlValue(v)}`)
      .join("\n") + "\n"
  );
}

function parseYamlValue(raw: string): unknown {
  if (!raw) return "";
  // Array: [item1, item2]
  if (raw.startsWith("[") && raw.endsWith("]")) {
    return raw
      .slice(1, -1)
      .split(",")
      .map((s) => s.trim().replace(/^["']|["']$/g, ""))
      .filter(Boolean);
  }
  // Quoted string
  if (raw.startsWith('"') && raw.endsWith('"') && raw.length >= 2) {
    return unescapeYamlDoubleQuoted(raw.slice(1, -1));
  }
  if (raw.startsWith("'") && raw.endsWith("'") && raw.length >= 2) {
    return raw.slice(1, -1).replace(/''/g, "'");
  }
  // Boolean
  if (raw === "true") return true;
  if (raw === "false") return false;
  // Number
  if (!isNaN(Number(raw)) && raw !== "") return Number(raw);
  return raw;
}

/** Unescape a YAML double-quoted scalar body (\" \\ \n \uXXXX …). */
function unescapeYamlDoubleQuoted(inner: string): string {
  const escapes: Record<string, string> = {
    n: "\n", r: "\r", t: "\t", b: "\b", f: "\f", "0": "\0",
    '"': '"', "\\": "\\", "/": "/",
  };
  return inner.replace(/\\(u[0-9a-fA-F]{4}|.)/g, (_, code: string) => {
    if (code.startsWith("u")) {
      return String.fromCharCode(Number.parseInt(code.slice(1), 16));
    }
    return escapes[code] ?? code;
  });
}

function formatYamlValue(value: unknown): string {
  if (Array.isArray(value)) {
    return `[${value.map((v) => String(v)).join(", ")}]`;
  }
  if (typeof value === "string") {
    // Quote (fully escaping newlines/quotes/backslashes, YAML-compatible
    // with JSON string syntax) when the plain form would break the subset.
    if (/[:#\[\]{},|>\n\r\t\\"]/.test(value)) return JSON.stringify(value);
    return value;
  }
  return String(value);
}
