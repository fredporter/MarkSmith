# ovr-editions proof receipts — 2026-12-27, everland

Pilot exit-criteria evidence for Ross order #5. Server:
`node src/server.mjs` on `127.0.0.1:8501` (loopback; tailnet Serve in
front when deployed, no custom domain). ovr 7.1.1 Depot-pinned
(`~/Code/Depot/ovr/PIN.md`). Tests: `npm test` — 9/9 pass
(HTML/markdown/MCP faces, form + honeypot + reject, inbox writes).
Screenshot: index page, headless Chrome 1280px, USX light theme
(captured with the pilot report; Fred markup pass still to come).

Captured live output (curl + MCP JSON-RPC):

```text
## 1. HTML index (curl http://127.0.0.1:8501/)
HTTP/1.1 200 OK
content-type: text/html; charset=utf-8
vary: Accept
Date: Sun, 27 Dec 2026 09:58:21 GMT
Connection: keep-alive
Keep-Alive: timeout=5
3234 /tmp/proof-index.html
<title>Editions · Editions</title>
usx-catalogue-card__title">Welcome to the Library
usx-catalogue-card__title">How Editions Work
<form action="/enquiry?_return=%2F" method="POST" enctype="multipart/form-data" toolname="post_enquiry"

## 2. Markdown index (Accept: text/markdown)
HTTP/1.1 200 OK
content-type: text/markdown; charset=utf-8
vary: Accept
Date: Sun, 27 Dec 2026 09:58:21 GMT
Connection: keep-alive
Keep-Alive: timeout=5
Transfer-Encoding: chunked

# Editions

Published editions, readable by people and agents alike.

- [Welcome to the Library](/editions/welcome-to-the-library) (2026-12-27) — What this edition server is, and why every page has three faces.
- [How Editions Work](/editions/how-editions-work) (2026-12-26) — Frontmatter, slugs, and where enquiries land.

## 3. Markdown edition
# Welcome to the Library

This is a published edition served by the **ovr pilot companion** — a
small standalone server beside MarkSmith, not a rewrite of it.

Every route here is written once and answered three ways:

- People get an HTML page and a no-JavaScript form.
- Agents asking for `Accept: text/markdown` get the markdown source.
- Agents connected over MCP get a tool per route at `/mcp`.

The edition you are reading is a plain markdown file. The server reads

## 4. HTML edition (title + form prefill)
<title>How Editions Work · Editions</title>
name="edition" value="how-editions-work"

## 5. MCP initialize + tools/list
{"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"2025-06-18","capabilities":{"tools":{}},"instructions":"List editions with get_index, read one with get_editions_slug, enquire with post_enquiry.","serverInfo":{"name":"ovr-editions","version":"0.1.0","title":"Published Editions","description":"PublishSmith edition server pilot: published editions and an enquiry form, as pages, Markdown and MCP tools."}}}
{"jsonrpc":"2.0","id":2,"result":{"tools":[{"name":"get_index","title":"List the published editions","description":"List the published editions. Returns the edition index with titles, summaries and links; send an enquiry with the post_enquiry tool.","inputSchema":{"type":"object","properties":{}},"annotations":{"title":"List the published editions","readOnlyHint":true,"destructiveHint":false,"idempotentHint":true,"openWorldHint":false}},{"name":"get_editions_slug","title":"Read one published edition by its slug, as listed by the get_index tool","description":"Read one published edition by its slug, as listed by the get_index tool. Returns the edition's full markdown.","inputSchema":{"type":"object","properties":{"slug":{"type":"string"}},"required":["slug"]},"annotations":{"title":"Read one published edition by its slug, as listed by the get_index tool","readOnlyHint":true,"destructiveHint":false,"idempotentHint":true,"openWorldHint":false}},{"name":"post_enquiry","title":"Send an enquiry about a published edition","description":"Send an enquiry about a published edition. Writes one markdown file to the enquiry inbox; nothing is published.","inputSchema":{"type":"object","properties":{"name":{"type":"string","minLength":1,"maxLength":120,"description":"Your name","title":"Name"},"email":{"type":"string","format":"email","description":"Where to reply","title":"Email"},"edition":{"type":"string","maxLength":120,"description":"Edition slug this enquiry is about, if any","title":"Edition"},"message":{"type":"string","minLength":1,"maxLength":4000,"description":"Your enquiry","t

## 6. MCP tools/call get_editions_slug
{"jsonrpc":"2.0","id":3,"result":{"content":[{"type":"text","text":"# Welcome to the Library\n\nThis is a published edition served by the **ovr pilot companion** — a\nsmall standalone server beside MarkSmith, not a rewrite of it.\n\nEvery route here is written once and answered three ways:\n\n- People get an HTML page and a no-JavaScript form.\n- Agents asking for `Accept: text/markdown` get the markdown source.\n- Agents connected over MCP get a tool per route at `/mcp`.\n\nThe edition you are reading is a plain markdown file. The server reads\npublished markdown read-only; the Vault stays the source of truth.\n\n> One route, three faces — and the faces cannot drift, because they\n> are

## 7. No-JS form enquiry (multipart POST, as browser sends)
HTTP/1.1 200 OK
content-type: text/html; charset=utf-8
vary: Accept
Date: Sun, 27 Dec 2026 09:58:21 GMT
Connection: keep-alive
Keep-Alive: timeout=5
Transfer-Encoding: chunked

<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Thanks · Editions</title>

## 8. MCP tools/call post_enquiry
{"jsonrpc":"2.0","id":4,"result":{"content":[{"type":"text","text":"# Thanks, Proof Agent\n\nYour enquiry landed in the inbox as a markdown file.\n"}],"isError":false}}

## 9. Inbox files written
2026-12-27T09-58-21-714Z-enquiry-tkn6s7.md
2026-12-27T09-58-21-728Z-enquiry-1dbnfl.md
--- form enquiry file ---
---
kind: enquiry
name: "Proof Reader"
email: "proof@example.com"
edition: "welcome-to-the-library"
received: "2026-12-27T09:58:21.714Z"
source: "form"
---

# Enquiry from Proof Reader

Three faces, one route.
--- mcp enquiry file ---
---
kind: enquiry
name: "Proof Agent"
email: "agent@example.com"
edition: "how-editions-work"
received: "2026-12-27T09:58:21.728Z"
source: "mcp"
---

# Enquiry from Proof Agent

Enquiry via MCP tool.

## 10. Stylesheets + page weight
GET / -> 200 3234 bytes
GET /usx.css -> 200 95722 bytes text/css; charset=utf-8
GET /companion.css -> 200 1536 bytes text/css; charset=utf-8
GET /editions/nope -> 404
```
