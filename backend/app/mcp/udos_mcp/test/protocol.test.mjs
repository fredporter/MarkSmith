import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import http from "node:http";
import { Client } from "@modelcontextprotocol/client";
import { StdioClientTransport } from "@modelcontextprotocol/client/stdio";

const requests = [];
const fixtures = {
  "/api/health/full": { status: "ok" },
  "/api/home-ssh/identity": { device: "wonderland", user: "fredbook", sshd: true },
  "/api/home-ssh/status": { coordinator: "everland", peers: [] },
  "/api/developer/repos": { repos: ["uCore"], count: 1 },
  "/api/developer/repos/uCore/status": { repo: "uCore", clean: true },
  "/api/developer/repos/uCore/search?q=literal&limit=5": { matches: [], count: 0 },
  "/api/developer/operations/capabilities": { engine: "nanocoder-acp", actions: [] },
  "/api/developer/operations?repository=uCore": { operations: [], count: 0 },
  "/api/developer/repos/uCore/actions": { actions: [{ id: "test" }] },
  "/api/developer/command-runs?repository=uCore": { runs: [], count: 0 },
  "/api/workflow/tasks?scope=all": { tasks: [], count: 0, scope: "all" },
  "/api/workflow/tasks/task-1/context": { task: { id: "task-1" }, context: [] },
  "/api/binder/list": { binders: [], count: 0 },
  "/api/binder/demo": { binder: { id: "demo", entries: [] } },
  "/api/agent-shells/instructions": { files: { "AGENTS.md": "# Agent instructions" } },
  "/api/knowledge/search?q=mcp&limit=5": { results: [], count: 0 },
  "/api/gridsmith/tools": { tools: ["grid.create"] },
  "/api/snackbar/sync": { counts: { conflicts: 0, pending_exports: 0 } },
  "/api/system/social/workspaces": { workspaces: [{ name: "fred-porter" }] },
  "/api/system/social/workspaces/fred-porter/media": { items: [], warning: "" },
  "/api/system/social/workspaces/fred-porter/queue?limit=25": { deliveries: [] },
  "/api/system/social/workspaces/fred-porter/connections": { connections: [] },
  "/api/system/social/workspaces/fred-porter/feed": { items: [] },
};

let api;
let client;

before(async () => {
  api = http.createServer((request, response) => {
    requests.push(request.url);
    const body = fixtures[request.url];
    response.writeHead(body ? 200 : 404, { "content-type": "application/json" });
    response.end(JSON.stringify(body ?? { error: "not found" }));
  });
  await new Promise((resolve) => api.listen(0, "127.0.0.1", resolve));
  const address = api.address();
  client = new Client({ name: "udos-mcp-test", version: "1.0.0" });
  await client.connect(new StdioClientTransport({
    command: process.execPath,
    args: ["build/index.js"],
    env: { ...process.env, UCORE_URL: `http://127.0.0.1:${address.port}` },
    stderr: "inherit",
  }));
});

after(async () => {
  await client?.close();
  await new Promise((resolve) => api?.close(resolve));
});

test("advertises only the approved read-only surface", async () => {
  const { tools } = await client.listTools();
  assert.deepEqual(tools.map(({ name }) => name).sort(), [
    "agent.instructions.get",
    "code.grid.tools.list",
    "developer.actions.list",
    "developer.command-runs.list",
    "developer.commands.list",
    "developer.operations.list",
    "developer.repositories.list",
    "developer.repository.search",
    "developer.repository.status",
    "flow.binder.get",
    "flow.binders.list",
    "flow.task.context.get",
    "flow.tasks.list",
    "home.ssh.identity",
    "home.ssh.status",
    "knowledge.search",
    "snackbar.sync.get",
    "social.connections.list",
    "social.feed.get",
    "social.media.list",
    "social.queue.list",
    "social.workspaces.list",
    "system.health.get",
  ]);
});

test("calls each backing API with bounded encoded arguments", async () => {
  const calls = [
    ["system.health.get", {}],
    ["home.ssh.identity", {}],
    ["home.ssh.status", {}],
    ["developer.repositories.list", {}],
    ["developer.repository.status", { repository: "uCore" }],
    ["developer.repository.search", { repository: "uCore", query: "literal", limit: 5 }],
    ["developer.actions.list", {}],
    ["developer.operations.list", { repository: "uCore" }],
    ["developer.commands.list", { repository: "uCore" }],
    ["developer.command-runs.list", { repository: "uCore" }],
    ["flow.tasks.list", { scope: "all" }],
    ["flow.task.context.get", { task_id: "task-1" }],
    ["flow.binders.list", {}],
    ["flow.binder.get", { binder_id: "demo" }],
    ["agent.instructions.get", {}],
    ["knowledge.search", { query: "mcp", limit: 5 }],
    ["code.grid.tools.list", {}],
    ["snackbar.sync.get", {}],
    ["social.workspaces.list", {}],
    ["social.media.list", { workspace: "fred-porter" }],
    ["social.queue.list", { workspace: "fred-porter", limit: 25 }],
    ["social.connections.list", { workspace: "fred-porter" }],
    ["social.feed.get", { workspace: "fred-porter" }],
  ];
  for (const [name, args] of calls) {
    const response = await client.callTool({ name, arguments: args });
    assert.notEqual(response.isError, true, name);
  }
  assert.deepEqual(requests, Object.keys(fixtures));
});

test("schema validation rejects unsafe repository names", async () => {
  const response = await client.callTool({
    name: "developer.repository.status",
    arguments: { repository: "" },
  });
  assert.equal(response.isError, true);
});
