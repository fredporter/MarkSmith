// ovr pilot companion — PublishSmith edition server (Ross order #5).
// Each route is written once and described once; ovr serves it as an
// HTML page+form for people, Markdown for agents
// (Accept: text/markdown), and an MCP tool at /mcp. No client runtime,
// no hydration, no database: editions are read-only published markdown,
// enquiries land as one markdown file each in a local inbox folder.

import "./shim.mjs";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { App, Field, Mcp, Render, Route } from "ovr";
import { listEditions, readEdition } from "./editions.mjs";
import {
  editionMain,
  indexMain,
  notFoundMain,
  page,
  rateLimitedMain,
  thanksMain,
} from "./render.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));
export const companionRoot = path.join(here, "..");

export function defaultConfig(env = process.env) {
  return {
    editionsDir: env.EDITIONS_DIR || path.join(companionRoot, "editions"),
    inboxDir:
      env.ENQUIRY_INBOX_DIR || path.join(companionRoot, "data", "inbox"),
    // Canonical USX stylesheet, same bytes as Documentation/editions.
    usxCssPath:
      env.USX_CSS_PATH ||
      path.join(companionRoot, "..", "..", "packages", "usx-tokens", "usx.css"),
    companionCssPath: path.join(companionRoot, "public", "companion.css"),
    rateLimit: { max: 10, windowMs: 60_000 },
  };
}

function yamlValue(value) {
  return JSON.stringify(String(value ?? ""));
}

export function enquiryMarkdown({ name, email, edition, message, source, received }) {
  return `---
kind: enquiry
name: ${yamlValue(name)}
email: ${yamlValue(email)}
edition: ${yamlValue(edition || "")}
received: ${yamlValue(received)}
source: ${yamlValue(source)}
---

# Enquiry from ${name}

${message.trim()}
`;
}

export function createApp(config = defaultConfig()) {
  const hits = new Map(); // ip -> timestamps, pilot-scale rate limit
  const rateLimited = (ip) => {
    const now = Date.now();
    const recent = (hits.get(ip) || []).filter(
      (t) => now - t < config.rateLimit.windowMs,
    );
    recent.push(now);
    hits.set(ip, recent);
    return recent.length > config.rateLimit.max;
  };

  const enquiry = Route.post("/enquiry")
    .describe(
      "Send an enquiry about a published edition. Writes one markdown file to the enquiry inbox; nothing is published.",
      { destructive: false },
    )
    .fields({
      name: Field.text()
        .min(1)
        .max(120)
        .label("Name")
        .describe("Your name"),
      email: Field.email().label("Email").describe("Where to reply"),
      edition: Field.text()
        .max(120)
        .optional()
        .label("Edition")
        .describe("Edition slug this enquiry is about, if any"),
      message: Field.textarea()
        .min(1)
        .max(4000)
        .label("Message")
        .describe("Your enquiry"),
      // Honeypot: hidden in the form, filled only by bots.
      website: Field.hidden().optional(),
    })
    .use(async (c) => {
      const result = await c.data();
      if (result.issues) return c.reject();
      const { name, email, edition, message, website } = result.data;
      const source = c.mcp ? "mcp" : "form";
      // Honeypot filled on the form: answer like success, write
      // nothing. MCP calls are exempt — the hidden field is visible
      // in the tool schema, so an agent filling it is not a bot tell.
      if (!website || c.mcp) {
        if (rateLimited(c.ip || "unknown")) {
          if (c.markdown("# Too many enquiries\n\nPlease wait a minute and try again.\n", 429)) return;
          c.html(page({ title: "Too many enquiries", main: rateLimitedMain() }), 429);
          return;
        }
        const received = new Date().toISOString();
        const stamp = received.replace(/[:.]/g, "-");
        const file = path.join(
          config.inboxDir,
          `${stamp}-enquiry-${Math.random().toString(36).slice(2, 8)}.md`,
        );
        await mkdir(config.inboxDir, { recursive: true });
        await writeFile(
          file,
          enquiryMarkdown({ name, email, edition, message, source, received }),
          { flag: "wx" },
        );
      }
      if (
        c.markdown(
          `# Thanks, ${name}\n\nYour enquiry landed in the inbox as a markdown file.\n`,
        )
      )
        return;
      c.html(page({ title: "Thanks", main: thanksMain(name) }));
    });

  const formFor = async (c, editionSlug) =>
    new Render({
      markup: enquiry.Form(
        {
          submit: "Send enquiry",
          class: "enquiry-form",
          ...(editionSlug ? { values: { edition: editionSlug } } : {}),
        },
        c,
      ),
    }).string();

  const index = Route.get("/")
    .describe(
      "List the published editions. Returns the edition index with titles, summaries and links; send an enquiry with the post_enquiry tool.",
    )
    .use(async (c) => {
      const editions = await listEditions(config.editionsDir);
      const md = [
        "# Editions",
        "",
        "Published editions, readable by people and agents alike.",
        "",
        ...editions.map(
          (e) =>
            `- [${e.title}](/editions/${e.slug})${e.date ? ` (${e.date})` : ""}${e.summary ? ` — ${e.summary}` : ""}`,
        ),
        "",
      ].join("\n");
      if (c.markdown(md)) return;
      c.html(
        page({ title: "Editions", main: indexMain(editions, await formFor(c)) }),
      );
    });

  const edition = Route.get("/editions/:slug")
    .describe(
      "Read one published edition by its slug, as listed by the get_index tool. Returns the edition's full markdown.",
    )
    .use(async (c) => {
      const found = await readEdition(config.editionsDir, c.params.slug);
      if (!found) {
        if (c.markdown(`# Not found\n\nNo published edition called \`${c.params.slug}\`.\n`, 404))
          return;
        c.html(
          page({ title: "Not found", main: notFoundMain(c.params.slug) }),
          404,
        );
        return;
      }
      if (c.markdown(`${found.body}\n`)) return;
      c.html(
        page({
          title: found.title,
          main: editionMain(found, await formFor(c, found.slug)),
        }),
      );
    });

  const css = (routePath, filePath) =>
    Route.get(routePath).use(async (c) => {
      try {
        const text = await readFile(filePath, "utf8");
        c.text(text);
        // After c.text(), which sets its own content-type.
        c.res.headers.set("content-type", "text/css; charset=utf-8");
        c.res.headers.set("cache-control", "public, max-age=300");
      } catch {
        c.text("stylesheet not found\n", 404);
      }
    });

  const health = Route.get("/healthz").use(async (c) => {
    c.text("ok\n");
  });

  const app = new App();
  app.use(
    index,
    edition,
    enquiry,
    css("/usx.css", config.usxCssPath),
    css("/companion.css", config.companionCssPath),
    health,
    new Mcp({
      name: "ovr-editions",
      title: "Published Editions",
      version: "0.1.0",
      description:
        "PublishSmith edition server pilot: published editions and an enquiry form, as pages, Markdown and MCP tools.",
      instructions:
        "List editions with get_index, read one with get_editions_slug, enquire with post_enquiry.",
    }),
  );
  return app;
}
