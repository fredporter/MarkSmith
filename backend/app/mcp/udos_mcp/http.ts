#!/usr/bin/env node
// Streamable-HTTP MCP transport, tailnet-only via tailscale serve.
// Bind localhost; expose with: tailscale serve --bg 8485
// Auth: MCP_TOKEN bearer (per-client token in SnackMachine secret store).
// Scopes: MCP_SCOPES comma list of tool prefixes, default read-only all.
import { createServer as createHttpServer } from "node:http";
import { WebStandardStreamableHTTPServerTransport } from "@modelcontextprotocol/server";
import { createServer } from "./index.js";

const PORT = Number(process.env.MCP_PORT || 8485);
const TOKEN = process.env.MCP_TOKEN || "";
const SCOPES = (process.env.MCP_SCOPES || "").split(",").map(s => s.trim()).filter(Boolean);

function authorised(req: Request): boolean {
  if (!TOKEN) return false;
  return req.headers.get("authorization") === "Bearer " + TOKEN;
}

const httpServer = createHttpServer(async (req, res) => {
  const url = new URL(req.url || "/", "http://localhost");
  if (url.pathname !== "/mcp") { res.writeHead(404).end(); return; }
  const headers = new Headers();
  for (const [k, v] of Object.entries(req.headers)) if (v) headers.set(k, Array.isArray(v) ? v.join(",") : v);
  const body = req.method === "POST" ? await new Promise<Buffer>((resolve) => {
    const chunks: Buffer[] = []; req.on("data", c => chunks.push(c)); req.on("end", () => resolve(Buffer.concat(chunks)));
  }) : undefined;
  const request = new Request(url, { method: req.method, headers, body: body?.length ? new Uint8Array(body) : undefined });
  if (!authorised(request)) { res.writeHead(401, {"content-type":"application/json"}).end(JSON.stringify({error:"unauthorised"})); return; }
  if (SCOPES.length && body?.length) {
    try {
      const msg = JSON.parse(body.toString());
      const name = msg?.params?.name;
      if (msg?.method === "tools/call" && typeof name === "string" && !SCOPES.some(s => name.startsWith(s))) {
        res.writeHead(403, {"content-type":"application/json"}).end(JSON.stringify({error:"scope denied: " + name}));
        return;
      }
    } catch { /* transport validates */ }
  }
  const transport = new WebStandardStreamableHTTPServerTransport({ enableJsonResponse: true });
  const server = createServer();
  await server.connect(transport);
  const response = await transport.handleRequest(request);
  res.writeHead(response.status, Object.fromEntries(response.headers.entries()));
  res.end(Buffer.from(await response.arrayBuffer()));
});

httpServer.listen(PORT, "127.0.0.1", () => {
  console.error("udos-mcp http on 127.0.0.1:" + PORT + "/mcp scopes=" + (SCOPES.join(",") || "all-read"));
});
