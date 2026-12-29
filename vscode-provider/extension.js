const vscode = require("vscode");
const { execFile } = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");

const vendors = [
  "ucoreopenrouter",
  "ucoreai",
  "ucoregemini",
  "ucoreopenai",
  "ucoreanthropic",
  "ucorexai",
];
const missingCredentialWarnings = new Set();

function paths() {
  const codeRoot = process.env.UDOS_ROOT || path.join(os.homedir(), "Code");
  const marksmithRoot = path.join(codeRoot, "MarkSmith");
  const backendRoot = path.join(marksmithRoot, "backend");
  const python = process.platform === "win32"
    ? path.join(backendRoot, ".venv", "Scripts", "python.exe")
    : path.join(backendRoot, ".venv", "bin", "python");
  return {
    codeRoot,
    backendRoot,
    python,
    snackbarRoot: path.join(codeRoot, "SnackMachine"),
    bridge: path.join(__dirname, "bridge.py"),
    udosHome: process.env.UDOS_HOME || path.join(codeRoot, ".udos"),
  };
}

function runBridge(request, token) {
  if (token?.isCancellationRequested) {
    return Promise.reject(new vscode.CancellationError());
  }
  const locations = paths();
  for (const [label, file] of [
    ["MarkSmith Python runtime", locations.python],
    ["SnackMachine Secret Store source", locations.snackbarRoot],
  ]) {
    if (!fs.existsSync(file)) {
      return Promise.reject(new Error(`${label} not found: ${file}`));
    }
  }
  const pythonCode = "import runpy,sys;sys.path[:0]=sys.argv[1:3];runpy.run_path(sys.argv[3],run_name='__main__')";
  const env = {
    HOME: os.homedir(),
    PATH: process.env.PATH || "/usr/bin:/bin",
    UDOS_ROOT: locations.codeRoot,
    UDOS_HOME: locations.udosHome,
  };
  return new Promise((resolve, reject) => {
    let cancellation;
    const child = execFile(
      locations.python,
      ["-c", pythonCode, locations.backendRoot, locations.snackbarRoot, locations.bridge],
      { cwd: locations.backendRoot, env, timeout: 150_000, maxBuffer: 8 * 1024 * 1024 },
      (error, stdout, stderr) => {
        cancellation?.dispose();
        if (token?.isCancellationRequested) {
          reject(new vscode.CancellationError());
          return;
        }
        if (error) {
          const detail = stderr.trim().split("\n").at(-1);
          reject(new Error(detail || `Provider bridge failed (${error.code || error.signal || "unknown"}).`));
          return;
        }
        let response;
        try {
          response = JSON.parse(stdout);
        } catch {
          reject(new Error("Provider bridge returned invalid JSON."));
          return;
        }
        if (response.error) {
          reject(new Error(response.error));
          return;
        }
        if (response.warning && !missingCredentialWarnings.has(request.group)) {
          missingCredentialWarnings.add(request.group);
          void vscode.window.showWarningMessage(response.warning);
        }
        resolve(response);
      },
    );
    cancellation = token?.onCancellationRequested(() => child.kill());
    child.stdin.on("error", (error) => {
      cancellation?.dispose();
      if (!token?.isCancellationRequested) {
        reject(new Error(`Could not send request to provider bridge: ${error.message}`));
      }
    });
    child.stdin.end(JSON.stringify(request));
  });
}

function messagesForApi(messages) {
  const result = [];
  for (const message of messages) {
    const calls = [];
    let content = "";
    for (const part of message.content) {
      if (part instanceof vscode.LanguageModelToolResultPart) {
        result.push({
          role: "tool",
          tool_call_id: part.callId,
          content: part.content.map((item) => item.value ?? "[unsupported data]").join("\n"),
        });
      } else if (part instanceof vscode.LanguageModelToolCallPart) {
        calls.push({
          id: part.callId,
          type: "function",
          function: { name: part.name, arguments: JSON.stringify(part.input) },
        });
      } else if (part instanceof vscode.LanguageModelTextPart) {
        content += part.value;
      } else {
        throw new Error(`Unsupported chat content part: ${part?.constructor?.name || "unknown"}.`);
      }
    }
    if (content || calls.length) {
      result.push({
        role: message.role === vscode.LanguageModelChatMessageRole.Assistant ? "assistant" : "user",
        content,
        ...(calls.length ? { tool_calls: calls } : {}),
      });
    }
  }
  return result;
}

function extensionContext(vendor) {
  let availableModelIds = new Set();
  return {
    provideLanguageModelChatInformation: async (_options, token) => {
      const response = await runBridge({ list: true, group: vendor }, token);
      const models = response.models.map((model) => ({
        id: model.id,
        name: model.name,
        family: model.family || vendor,
        version: model.version || "1",
        maxInputTokens: model.maxInputTokens || 128_000,
        maxOutputTokens: model.maxOutputTokens || 8_192,
        capabilities: {
          toolCalling: true,
          imageInput: false,
        },
      }));
      availableModelIds = new Set(models.map((model) => model.id));
      return models;
    },
    provideTokenCount: async (_model, input) => {
      const text = typeof input === "string" ? input : JSON.stringify(input);
      return Math.ceil(Buffer.byteLength(text) / 3);
    },
    provideLanguageModelChatResponse: async (model, messages, options, progress, token) => {
      if (!availableModelIds.has(model.id)) {
        throw new Error("Selected model is not in the current provider catalog; reopen the model picker.");
      }
      const response = await runBridge({
        group: vendor,
        model: model.id,
        availableModels: [...availableModelIds],
        messages: messagesForApi(messages),
        tools: options.tools?.map((tool) => ({
          name: tool.name,
          description: tool.description,
          inputSchema: tool.inputSchema,
        })) || [],
        toolChoice: options.toolMode === vscode.LanguageModelChatToolMode.Required
          ? "required"
          : undefined,
      }, token);
      if (!response.content && !response.tool_calls?.length) {
        throw new Error("Provider returned an empty response.");
      }
      if (response.content) {
        progress.report(new vscode.LanguageModelTextPart(response.content));
      }
      for (const call of response.tool_calls || []) {
        let input = {};
        try {
          input = typeof call.function.arguments === "string"
            ? JSON.parse(call.function.arguments)
            : call.function.arguments || {};
        } catch {
          throw new Error(`Provider returned invalid arguments for tool ${call.function.name}.`);
        }
        progress.report(new vscode.LanguageModelToolCallPart(
          call.id,
          call.function.name,
          input,
        ));
      }
    },
  };
}

function activate(context) {
  for (const vendor of vendors) {
    context.subscriptions.push(
      vscode.lm.registerLanguageModelChatProvider(vendor, extensionContext(vendor)),
    );
  }
}

function deactivate() {}

module.exports = { activate, deactivate };
