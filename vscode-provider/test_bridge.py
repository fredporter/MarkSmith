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
        self.assertIn("Snackbar Secret Store", result["warning"])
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
