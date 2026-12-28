import assert from "node:assert/strict";
import test from "node:test";
import { createApp } from "../src/app.mjs";

function fixture() {
  const calls = [];
  const fetchImpl = async (url, options = {}) => {
    calls.push({ url, options });
    const payload = options.method === "POST"
      ? { title: "Meta Ads spend", enabled: true }
      : { attachments: [{ snack: "meta-ads-spend", title: "Meta Ads spend",
          enabled: false, health: "unknown",
          schedule: { kind: "daily", time: "07:00" } }] };
    return { ok: true, status: 200, json: async () => payload };
  };
  return { app: createApp({ feedmachineUrl: "http://fm", fetchImpl }), calls };
}

test("snacks list: HTML form + Markdown faces, one route", async () => {
  const { app } = fixture();
  const html = await (await app.fetch(
    "http://localhost/spaces/baby-shark/snacks")).text();
  assert.match(html, /Meta Ads spend/);
  assert.match(html, /<form/);
  const md = await (await app.fetch(
    "http://localhost/spaces/baby-shark/snacks",
    { headers: { accept: "text/markdown" } })).text();
  assert.match(md, /# Snacks — baby-shark/);
});

test("configure posts to Feedmachine REST, no secrets", async () => {
  const { app, calls } = fixture();
  const form = new FormData();
  form.set("snack", "meta-ads-spend");
  form.set("enabled", "true");
  form.set("time", "07:00");
  const res = await app.fetch(
    "http://localhost/spaces/baby-shark/snacks/configure",
    { method: "POST", body: form });
  assert.equal(res.status, 200);
  assert.match(calls[0].url, /\/spaces\/baby-shark\/snacks\/meta-ads-spend$/);
  assert.deepEqual(JSON.parse(calls[0].options.body),
    { enabled: true, schedule: { kind: "daily", time: "07:00" } });
});

test("MCP tools list includes snack routes", async () => {
  const { app } = fixture();
  const res = await app.fetch("http://localhost/mcp", {
    method: "POST",
    headers: { "content-type": "application/json",
               accept: "application/json, text/event-stream",
               "mcp-protocol-version": "2025-06-18" },
    body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/list",
                           params: {} }),
  });
  assert.equal(res.status, 200);
  assert.match(await res.text(), /snacks/);
});
