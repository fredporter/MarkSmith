import unittest
from unittest.mock import patch

import bridge


class FakeStore:
    def __init__(self, values):
        self.values = values

    def get(self, name):
        return self.values.get(name)


class ProviderBridgeTests(unittest.TestCase):
    def test_openrouter_catalog_contains_free_and_selected_gemini_models(self):
        store = FakeStore({"OPENROUTER_API_KEY": "test"})
        catalog = {
            "data": [
                {"id": "openrouter/free", "pricing": {"prompt": "0", "completion": "0"}},
                {"id": "meta/free-chat", "pricing": {"prompt": "0", "completion": "0"}},
                {
                    "id": "meta/free-embedding",
                    "pricing": {"prompt": "0", "completion": "0"},
                    "architecture": {"modality": "text->embedding"},
                },
                {"id": "google/gemini-3.8-flash", "pricing": {"prompt": "0.1", "completion": "0.2"}},
                {"id": "google/gemini-3.8-pro", "pricing": {"prompt": "0.1", "completion": "0.2"}},
                {"id": "vendor/paid-model", "pricing": {"prompt": "0.1", "completion": "0.2"}},
            ]
        }
        with patch.object(bridge, "_request_json", return_value=catalog):
            result = bridge.run({"list": True, "group": "ucoreopenrouter"}, store)
        ids = [model["id"] for model in result["models"]]
        self.assertEqual(ids, [
            "openrouter/free",
            "meta/free-chat",
            "google/gemini-3.8-flash",
            "google/gemini-3.8-pro",
        ])
        self.assertIn("OpenRouter · Paid", result["models"][-1]["name"])

    def test_direct_gemini_missing_key_has_actionable_warning(self):
        result = bridge.run({"list": True, "group": "ucoregemini"}, FakeStore({}))
        self.assertEqual(result["models"], [])
        self.assertIn("SnackMachine Secret Store", result["warning"])
        self.assertNotIn("test", result["warning"])

    def test_deepseek_catalog_uses_secret_store_key(self):
        store = FakeStore({"DEEPSEEK_API_KEY": "test"})
        with patch.object(bridge, "_request_json", return_value={
            "data": [{"id": "deepseek-flash"}, {"id": "deepseek-v4-pro"}],
        }) as request:
            result = bridge.run({"list": True, "group": "ucoreai"}, store)
        self.assertEqual([model["id"] for model in result["models"]], [
            "deepseek-flash",
            "deepseek-v4-pro",
        ])
        self.assertEqual(request.call_args.args[:3], (
            "GET",
            "https://api.deepseek.com/models",
            "test",
        ))

    def test_openai_and_grok_catalogs_only_include_chat_models(self):
        catalogs = {
            "ucoreopenai": {
                "data": [
                    {"id": "gpt-4.1"},
                    {"id": "o3-mini"},
                    {"id": "text-embedding-3-small"},
                    {"id": "gpt-4o-audio-preview"},
                ],
            },
            "ucorexai": {
                "data": [
                    {"id": "grok-3"},
                    {"id": "grok-3-mini"},
                    {"id": "xai-embed-large"},
                ],
            },
        }
        for group, catalog in catalogs.items():
            with self.subTest(group=group), patch.object(
                bridge,
                "_request_json",
                return_value=catalog,
            ):
                result = bridge.run({"list": True, "group": group}, FakeStore({
                    bridge.PROVIDERS[group]["key_names"][0]: "test",
                }))
            self.assertEqual(
                [model["id"] for model in result["models"]],
                [row["id"] for row in catalog["data"][:2]],
            )

    def test_claude_catalog_uses_anthropic_auth_headers(self):
        with patch.object(bridge, "_request_json", return_value={
            "data": [
                {"id": "claude-sonnet-latest", "display_name": "Claude Sonnet"},
                {"id": "claude-opus-latest"},
                {"id": "embedding-model"},
            ],
        }) as request:
            result = bridge.run(
                {"list": True, "group": "ucoreanthropic"},
                FakeStore({"ANTHROPIC_API_KEY": "test"}),
            )
        self.assertEqual(
            [model["id"] for model in result["models"]],
            ["claude-sonnet-latest", "claude-opus-latest"],
        )
        self.assertEqual(request.call_args.args[:3], (
            "GET",
            "https://api.anthropic.com/v1/models?limit=1000",
            "test",
        ))
        self.assertEqual(request.call_args.kwargs["extra_headers"], {
            "x-api-key": "test",
            "anthropic-version": "2023-06-01",
        })

    def test_claude_completion_converts_tools_and_response(self):
        with patch.object(bridge, "_request_json", return_value={
            "content": [
                {"type": "text", "text": "Done."},
                {"type": "tool_use", "id": "call-1", "name": "lookup", "input": {"q": "x"}},
            ],
        }) as request:
            result = bridge.run({
                "group": "ucoreanthropic",
                "model": "claude-sonnet-latest",
                "availableModels": ["claude-sonnet-latest"],
                "messages": [
                    {"role": "system", "content": "Be concise."},
                    {"role": "user", "content": "Find x."},
                    {
                        "role": "assistant",
                        "content": "",
                        "tool_calls": [{
                            "id": "call-0",
                            "function": {
                                "name": "lookup",
                                "arguments": "{\"q\":\"x\"}",
                            },
                        }],
                    },
                    {"role": "tool", "tool_call_id": "call-0", "content": "Found x."},
                ],
                "tools": [{
                    "name": "lookup",
                    "description": "Find a record.",
                    "inputSchema": {"type": "object"},
                }],
                "toolChoice": "required",
            }, FakeStore({"ANTHROPIC_API_KEY": "test"}))
        self.assertEqual(result["content"], "Done.")
        self.assertEqual(result["tool_calls"][0]["function"], {
            "name": "lookup",
            "arguments": "{\"q\": \"x\"}",
        })
        body = request.call_args.args[3]
        self.assertEqual(body["system"], "Be concise.")
        self.assertEqual(body["messages"][1]["content"][0]["type"], "tool_use")
        self.assertEqual(body["messages"][2]["content"][0]["type"], "tool_result")
        self.assertEqual(body["tool_choice"], {"type": "any"})

    def test_completion_rejects_models_outside_the_catalog(self):
        store = FakeStore({"OPENROUTER_API_KEY": "test"})
        with patch.object(bridge, "_request_json") as request, self.assertRaisesRegex(
            ValueError,
            "not available",
        ):
            bridge.run({
                "group": "ucoreopenrouter",
                "model": "vendor/unlisted",
                "availableModels": ["openrouter/free"],
                "messages": [{"role": "user", "content": "hello"}],
            }, store)
        request.assert_not_called()

    def test_completion_uses_the_selected_provider_and_model(self):
        store = FakeStore({"OPENROUTER_API_KEY": "test"})
        with patch.object(bridge, "_request_json", return_value={
            "choices": [{"message": {"content": "ready", "tool_calls": []}}],
        }) as request:
            result = bridge.run({
                "group": "ucoreopenrouter",
                "model": "openrouter/free",
                "availableModels": ["openrouter/free"],
                "messages": [{"role": "user", "content": "hello"}],
                "tools": [],
            }, store)
        self.assertEqual(result["content"], "ready")
        self.assertEqual(request.call_args.args[0:3], (
            "POST",
            "https://openrouter.ai/api/v1/chat/completions",
            "test",
        ))
        self.assertEqual(request.call_args.args[3]["model"], "openrouter/free")


if __name__ == "__main__":
    unittest.main()
