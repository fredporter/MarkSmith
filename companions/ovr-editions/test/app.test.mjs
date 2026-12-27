import assert from "node:assert/strict";
import { mkdtemp, readdir, readFile, writeFile, mkdir } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";
import test from "node:test";
import { createApp } from "../src/app.mjs";
import { parseEdition } from "../src/editions.mjs";
import { markdownToHtml } from "../src/render.mjs";

async function fixture(t) {
  const root = await mkdtemp(path.join(tmpdir(), "ovr-editions-"));
  const editionsDir = path.join(root, "editions");
  const inboxDir = path.join(root, "inbox");
  await mkdir(editionsDir, { recursive: true });
  await writeFile(
    path.join(editionsDir, "hello-edition.md"),
    "---\ntitle: Hello Edition\nsummary: A test edition.\ndate: 2026-12-27\n---\n\n# Hello Edition\n\nBody **bold** text.\n",
  );
  const app = createApp({
    editionsDir,
    inboxDir,
    usxCssPath: path.join(root, "missing-usx.css"),
    companionCssPath: path.join(root, "missing-companion.css"),
    rateLimit: { max: 10, windowMs: 60_000 },
  });
  return { app, inboxDir };
}

async function rpc(app, id, method, params) {
  const res = await app.fetch("http://localhost/mcp", {
    method: "POST",
    headers: {
      "content-type": "application/json",
      accept: "application/json, text/event-stream",
      "mcp-protocol-version": "2025-06-18",
    },
    body: JSON.stringify({ jsonrpc: "2.0", id, method, params }),
  });
  return { status: res.status, body: JSON.parse(await res.text()) };
}

test("index answers HTML with catalogue + no-JS form", async () => {
  const { app } = await fixture();
  const res = await app.fetch("http://localhost/");
  assert.equal(res.status, 200);
  assert.match(res.headers.get("content-type"), /text\/html/);
  const html = await res.text();
  assert.match(html, /Hello Edition/);
  assert.match(html, /href="\/editions\/hello-edition"/);
  assert.match(html, /<form action="\/enquiry/);
  assert.match(html, /enctype="multipart\/form-data"/);
  assert.doesNotMatch(html, / style=/);
});

test("index answers Markdown on Accept: text/markdown", async () => {
  const { app } = await fixture();
  const res = await app.fetch("http://localhost/", {
    headers: { accept: "text/markdown" },
  });
  assert.equal(res.status, 200);
  assert.match(res.headers.get("content-type"), /text\/markdown/);
  const md = await res.text();
  assert.match(md, /^# Editions/m);
  assert.match(md, /\[Hello Edition\]\(\/editions\/hello-edition\)/);
});

test("edition page: HTML renders body, Markdown returns source", async () => {
  const { app } = await fixture();
  const html = await (await app.fetch("http://localhost/editions/hello-edition")).text();
  assert.match(html, /<strong>bold<\/strong>/);
  const mdRes = await app.fetch("http://localhost/editions/hello-edition", {
    headers: { accept: "text/markdown" },
  });
  assert.match(await mdRes.text(), /Body \*\*bold\*\* text\./);
});

test("unknown edition is 404 in both faces, slug traversal refused", async () => {
  const { app } = await fixture();
  assert.equal((await app.fetch("http://localhost/editions/nope")).status, 404);
  const md = await app.fetch("http://localhost/editions/nope", {
    headers: { accept: "text/markdown" },
  });
  assert.equal(md.status, 404);
  assert.match(await md.text(), /# Not found/);
  assert.equal(
    (await app.fetch("http://localhost/editions/..%2fsecret")).status,
    404,
  );
});

test("enquiry form writes one markdown file to the inbox", async () => {
  const { app, inboxDir } = await fixture();
  const fd = new FormData();
  fd.set("name", "Fred Test");
  fd.set("email", "fred@example.com");
  fd.set("edition", "hello-edition");
  fd.set("message", "Lovely edition.");
  const res = await app.fetch("http://localhost/enquiry", {
    method: "POST",
    body: fd,
  });
  assert.equal(res.status, 200);
  assert.match(await res.text(), /Thanks, Fred Test/);
  const files = await readdir(inboxDir);
  assert.equal(files.length, 1);
  const saved = await readFile(path.join(inboxDir, files[0]), "utf8");
  assert.match(saved, /kind: enquiry/);
  assert.match(saved, /email: "fred@example\.com"/);
  assert.match(saved, /source: "form"/);
  assert.match(saved, /Lovely edition\./);
});

test("honeypot enquiry writes nothing but answers success", async () => {
  const { app, inboxDir } = await fixture();
  const fd = new FormData();
  fd.set("name", "Bot");
  fd.set("email", "bot@example.com");
  fd.set("message", "spam");
  fd.set("website", "https://spam.example");
  const res = await app.fetch("http://localhost/enquiry", {
    method: "POST",
    body: fd,
  });
  assert.equal(res.status, 200);
  await assert.rejects(readdir(inboxDir));
});

test("invalid enquiry is rejected back to the form (303)", async () => {
  const { app, inboxDir } = await fixture();
  const fd = new FormData();
  fd.set("name", "");
  fd.set("email", "not-an-email");
  fd.set("message", "");
  const res = await app.fetch("http://localhost/enquiry?_return=%2F", {
    method: "POST",
    body: fd,
    headers: { referer: "http://localhost/" },
  });
  assert.equal(res.status, 303);
  await assert.rejects(readdir(inboxDir));
});

test("MCP: tools/list exposes the three routes, tools/call reads + enquiries", async () => {
  const { app, inboxDir } = await fixture();
  const list = await rpc(app, 1, "tools/list", {});
  assert.equal(list.status, 200);
  const names = list.body.result.tools.map((tool) => tool.name).sort();
  assert.deepEqual(names, ["get_editions_slug", "get_index", "post_enquiry"]);

  const read = await rpc(app, 2, "tools/call", {
    name: "get_editions_slug",
    arguments: { slug: "hello-edition" },
  });
  assert.equal(read.body.result.isError, false);
  assert.match(read.body.result.content[0].text, /# Hello Edition/);

  const send = await rpc(app, 3, "tools/call", {
    name: "post_enquiry",
    arguments: {
      name: "Agent",
      email: "agent@example.com",
      edition: "hello-edition",
      message: "Via MCP.",
    },
  });
  assert.equal(send.body.result.isError, false);
  const files = await readdir(inboxDir);
  assert.equal(files.length, 1);
  const saved = await readFile(path.join(inboxDir, files[0]), "utf8");
  assert.match(saved, /source: "mcp"/);
});

test("parseEdition + markdownToHtml basics, raw HTML escaped", () => {
  const edition = parseEdition("x", "# Title Only\n\n<script>alert(1)</script>\n");
  assert.equal(edition.title, "Title Only");
  const html = markdownToHtml(edition.body);
  assert.doesNotMatch(html, /<script>/);
  assert.match(html, /&lt;script&gt;/);
});
