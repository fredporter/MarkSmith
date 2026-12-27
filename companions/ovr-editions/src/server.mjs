// Node http adapter for the ovr Fetch app. Binds loopback by default:
// tailnet-only via Tailscale Serve in front, no custom domain, same
// rule as MarkSmith review surfaces. HOST/PORT override for Serve.

import { createServer } from "node:http";
import { createApp, defaultConfig } from "./app.mjs";

const config = defaultConfig();
const app = createApp(config);
const host = process.env.HOST || "127.0.0.1";
const port = Number(process.env.PORT || 8501);

const server = createServer(async (req, res) => {
  try {
    const url = `http://${req.headers.host || `${host}:${port}`}${req.url}`;
    const init = { method: req.method, headers: req.headers };
    if (req.method !== "GET" && req.method !== "HEAD") {
      const chunks = [];
      for await (const chunk of req) chunks.push(chunk);
      init.body = Buffer.concat(chunks);
    }
    const response = await app.fetch(url, {
      ...init,
      ip: req.socket.remoteAddress,
    });
    res.writeHead(response.status, Object.fromEntries(response.headers));
    res.end(Buffer.from(await response.arrayBuffer()));
  } catch (error) {
    console.error(error);
    res.writeHead(500, { "content-type": "text/plain; charset=utf-8" });
    res.end("internal error\n");
  }
});

server.listen(port, host, () => {
  console.log(`ovr-editions listening on http://${host}:${port}`);
  console.log(`editions: ${config.editionsDir}`);
  console.log(`enquiry inbox: ${config.inboxDir}`);
});
