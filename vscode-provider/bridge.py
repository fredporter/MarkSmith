#!/usr/bin/env python3
"""Copilot model bridge; provider credentials are loaded from Snackbar only."""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from typing import Any

PROVIDERS = {
    "ucoreopenrouter": {
        "key_names": ("OPENROUTER_API_KEY",),
        "base_url": "https://openrouter.ai/api/v1",
        "provider": "openrouter",
    },
    "ucoreai": {
        "key_names": ("DEEPSEEK_API_KEY",),
        "base_url": "https://api.deepseek.com",
        "provider": "deepseek",
    },
    "ucoregemini": {
        "key_names": ("GEMINI_API_KEY", "GOOGLE_API_KEY"),
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "provider": "gemini",
    },
}


class ProviderError(Exception):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


def _get_store():
    from app.secret.store import get_store

    return get_store()


def _read_key(store: Any, group: str) -> str | None:
    for name in PROVIDERS[group]["key_names"]:
        value = store.get(name)
        if value:
            return value
    return None


def _request_json(method: str, url: str, key: str, body: dict | None = None) -> dict:
    payload = json.dumps(body).encode("utf-8") if body is not None else None
    request = urllib.request.Request(
        url,
        data=payload,
        method=method,
        headers={
            "Authorization": f"Bearer {key}",
            "Accept": "application/json",
            **({"Content-Type": "application/json"} if payload is not None else {}),
        },
    )
    opener = urllib.request.build_opener(NoRedirect())
    with opener.open(request, timeout=60) as response:
        data = json.loads(response.read())
    if not isinstance(data, dict):
        raise ProviderError("Provider returned an invalid catalog or completion response.")
    return data


def _is_free(model: dict) -> bool:
    pricing = model.get("pricing")
    if not isinstance(pricing, dict):
        return str(model.get("id", "")).endswith(":free")
    try:
        return all(
            float(pricing.get(field, 0)) == 0
            for field in ("prompt", "completion", "image")
        )
    except (TypeError, ValueError):
        return False


def _is_chat_model(model: dict) -> bool:
    architecture = model.get("architecture")
    if not isinstance(architecture, dict):
        return True
    modality = architecture.get("modality")
    if not isinstance(modality, str):
        return True
    output = modality.split("->")[-1].lower()
    return "text" in output and "embedding" not in output


def _model(model_id: str, name: str, provider: str) -> dict:
    return {"id": model_id, "name": name, "family": provider}


def _openrouter_models(key: str) -> list[dict]:
    data = _request_json("GET", f"{PROVIDERS['ucoreopenrouter']['base_url']}/models", key)
    rows = data.get("data")
    if not isinstance(rows, list):
        raise ProviderError("OpenRouter returned an invalid model catalog.")
    rows = [row for row in rows if isinstance(row, dict) and isinstance(row.get("id"), str)]
    by_id = {row["id"]: row for row in rows}
    models: list[dict] = []
    free_ids = ["openrouter/free"] if "openrouter/free" in by_id else []
    free_ids.extend(
        row["id"]
        for row in rows
        if row["id"] != "openrouter/free" and _is_free(row) and _is_chat_model(row)
    )
    models.extend(
        _model(model_id, f"{model_id} · Free", "openrouter")
        for model_id in free_ids
    )

    gemini_rows = [
        row
        for row in rows
        if row["id"].startswith("google/gemini-")
        and ":" not in row["id"]
        and "preview" not in row["id"].lower()
        and "exp" not in row["id"].lower()
        and _is_chat_model(row)
    ]
    selected: dict[str, dict] = {}
    for family in ("flash", "pro"):
        candidates = [row for row in gemini_rows if family in row["id"].lower()]
        if candidates:
            selected[family] = max(candidates, key=lambda row: row.get("created", 0))
    for family, row in selected.items():
        if row["id"] not in free_ids:
            cost = "Free" if _is_free(row) else "OpenRouter · Paid"
            models.append(_model(row["id"], f"{row['id']} · {cost}", "openrouter"))
    return models


def _direct_models(group: str, key: str) -> list[dict]:
    config = PROVIDERS[group]
    data = _request_json("GET", f"{config['base_url']}/models", key)
    rows = data.get("data")
    if not isinstance(rows, list):
        raise ProviderError(f"{config['provider']} returned an invalid model catalog.")
    models = []
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("id"), str):
            continue
        model_id = row["id"]
        normalized_id = model_id.removeprefix("models/")
        if group == "ucoreai" and not normalized_id.startswith("deepseek-"):
            continue
        if group == "ucoregemini" and not normalized_id.startswith("gemini-"):
            continue
        if group == "ucoregemini":
            model_id = normalized_id
        models.append(_model(model_id, f"{config['provider']} · {model_id}", config["provider"]))
    return models


def _model_catalog(group: str, store: Any) -> tuple[list[dict], str | None]:
    if group not in PROVIDERS:
        raise ValueError("Unknown model provider.")
    key = _read_key(store, group)
    if not key:
        if group == "ucoregemini":
            return [], (
                "Direct Gemini is unavailable: add GEMINI_API_KEY to the MarkSmith "
                "Snackbar Secret Store, then reload VS Code. Gemini via OpenRouter remains available."
            )
        name = PROVIDERS[group]["key_names"][0]
        raise ProviderError(f"Missing {name} in the MarkSmith Snackbar Secret Store.")
    if group == "ucoreopenrouter":
        return _openrouter_models(key), None
    return _direct_models(group, key), None


def _completion(request: dict, store: Any) -> dict:
    group = request.get("group")
    if group not in PROVIDERS:
        raise ValueError("Unknown model provider.")
    key = _read_key(store, group)
    if not key:
        name = PROVIDERS[group]["key_names"][0]
        raise ProviderError(f"Missing {name} in the MarkSmith Snackbar Secret Store.")
    model_id = request.get("model")
    messages = request.get("messages")
    if not isinstance(model_id, str) or not isinstance(messages, list):
        raise ValueError("A model id and message list are required.")
    available_models = request.get("availableModels")
    if not isinstance(available_models, list) or model_id not in available_models:
        raise ValueError("The selected model is not available in the current provider catalog.")
    body = {
        "model": model_id,
        "messages": messages,
        "stream": False,
        "max_tokens": request.get("maxOutputTokens") or 8192,
    }
    tools = request.get("tools")
    if isinstance(tools, list) and tools:
        body["tools"] = [
            {
                "type": "function",
                "function": {
                    "name": tool["name"],
                    "description": tool.get("description", ""),
                    "parameters": tool.get("inputSchema", {"type": "object"}),
                },
            }
            for tool in tools
            if isinstance(tool, dict) and isinstance(tool.get("name"), str)
        ]
        choice = request.get("toolChoice")
        if choice in ("auto", "required", "none"):
            body["tool_choice"] = choice
    data = _request_json(
        "POST",
        f"{PROVIDERS[group]['base_url']}/chat/completions",
        key,
        body,
    )
    choices = data.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        raise ProviderError("Provider returned no completion choices.")
    message = choices[0].get("message")
    if not isinstance(message, dict):
        raise ProviderError("Provider returned an invalid completion message.")
    content = message.get("content")
    tool_calls = message.get("tool_calls", [])
    if content is not None and not isinstance(content, str):
        raise ProviderError("Provider returned non-text content for a text-only model.")
    if not isinstance(tool_calls, list):
        raise ProviderError("Provider returned invalid tool calls.")
    return {
        "content": content,
        "tool_calls": tool_calls,
    }


def run(request: dict, store: Any = None) -> dict:
    if not isinstance(request, dict):
        raise ValueError("Request must be a JSON object.")
    if store is None:
        store = _get_store()
    if request.get("list") is True:
        models, warning = _model_catalog(request.get("group"), store)
        return {"models": models, **({"warning": warning} if warning else {})}
    return _completion(request, store)


def main() -> None:
    try:
        response = run(json.load(sys.stdin))
    except urllib.error.HTTPError as error:
        response = {"error": f"Provider API returned HTTP {error.code}."}
    except urllib.error.URLError:
        response = {"error": "Could not connect to the provider API."}
    except (ProviderError, ValueError, KeyError) as error:
        response = {"error": str(error)}
    print(json.dumps(response))


if __name__ == "__main__":
    main()
