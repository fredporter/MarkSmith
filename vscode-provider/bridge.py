#!/usr/bin/env python3
"""Copilot model bridge; provider credentials are loaded from SnackMachine only."""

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
    "ucoreopenai": {
        "key_names": ("OPENAI_API_KEY",),
        "base_url": "https://api.openai.com/v1",
        "provider": "openai",
    },
    "ucoreanthropic": {
        "key_names": ("ANTHROPIC_API_KEY",),
        "base_url": "https://api.anthropic.com/v1",
        "provider": "anthropic",
    },
    "ucorexai": {
        "key_names": ("XAI_API_KEY",),
        "base_url": "https://api.x.ai/v1",
        "provider": "xai",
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


def _request_json(
    method: str,
    url: str,
    key: str,
    body: dict | None = None,
    extra_headers: dict[str, str] | None = None,
) -> dict:
    payload = json.dumps(body).encode("utf-8") if body is not None else None
    request = urllib.request.Request(
        url,
        data=payload,
        method=method,
        headers={
            "Accept": "application/json",
            **(
                {}
                if "x-api-key" in (extra_headers or {})
                else {"Authorization": f"Bearer {key}"}
            ),
            **(extra_headers or {}),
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
    if group == "ucoreanthropic":
        data = _request_json(
            "GET",
            f"{config['base_url']}/models?limit=1000",
            key,
            extra_headers={
                "x-api-key": key,
                "anthropic-version": "2023-06-01",
            },
        )
        rows = data.get("data")
        if not isinstance(rows, list):
            raise ProviderError("Anthropic returned an invalid model catalog.")
        return [
            _model(
                row["id"],
                f"Claude · {row.get('display_name') or row['id']}",
                "anthropic",
            )
            for row in rows
            if isinstance(row, dict)
            and isinstance(row.get("id"), str)
            and row["id"].startswith("claude-")
        ]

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
        if group == "ucoreopenai" and not (
            normalized_id.startswith(("gpt-", "o1", "o3", "o4", "chatgpt-"))
            and not any(
                excluded in normalized_id.lower()
                for excluded in ("audio", "transcribe", "tts", "embedding", "realtime")
            )
        ):
            continue
        if group == "ucorexai" and not normalized_id.startswith("grok-"):
            continue
        if group == "ucoregemini" and not normalized_id.startswith("gemini-"):
            continue
        if group == "ucoregemini":
            model_id = normalized_id
        models.append(_model(model_id, f"{config['provider']} · {model_id}", config["provider"]))
    return models


def _anthropic_messages(messages: list[dict]) -> tuple[list[dict], str | None]:
    result: list[dict] = []
    system_parts: list[str] = []
    for message in messages:
        if not isinstance(message, dict):
            raise TypeError("Chat messages must be objects.")
        role = message.get("role")
        if role == "system":
            content = message.get("content")
            if isinstance(content, str) and content:
                system_parts.append(content)
            continue
        if role == "tool":
            call_id = message.get("tool_call_id")
            if not isinstance(call_id, str):
                raise ValueError("Tool results must include a tool call id.")
            result.append({
                "role": "user",
                "content": [{
                    "type": "tool_result",
                    "tool_use_id": call_id,
                    "content": message.get("content", ""),
                }],
            })
            continue
        if role not in ("user", "assistant"):
            raise ValueError("Unsupported Anthropic chat message role.")

        blocks: list[dict] = []
        content = message.get("content")
        if isinstance(content, str) and content:
            blocks.append({"type": "text", "text": content})
        for call in message.get("tool_calls", []):
            if not isinstance(call, dict):
                raise TypeError("Assistant tool calls must be objects.")
            function = call.get("function")
            if not isinstance(function, dict) or not isinstance(function.get("name"), str):
                raise TypeError("Assistant tool calls must include a function name.")
            arguments = function.get("arguments", "{}")
            try:
                tool_input = json.loads(arguments) if isinstance(arguments, str) else arguments
            except json.JSONDecodeError as error:
                raise ValueError(
                    f"Invalid arguments for tool {function['name']}."
                ) from error
            if not isinstance(tool_input, dict):
                raise TypeError(f"Arguments for tool {function['name']} must be an object.")
            call_id = call.get("id")
            if not isinstance(call_id, str):
                raise TypeError("Assistant tool calls must include a call id.")
            blocks.append({
                "type": "tool_use",
                "id": call_id,
                "name": function["name"],
                "input": tool_input,
            })
        if blocks:
            result.append({"role": role, "content": blocks})
    return result, "\n\n".join(system_parts) or None


def _anthropic_completion(request: dict, key: str) -> dict:
    messages, system = _anthropic_messages(request["messages"])
    body: dict[str, Any] = {
        "model": request["model"],
        "messages": messages,
        "max_tokens": request.get("maxOutputTokens") or 8192,
    }
    if system:
        body["system"] = system
    tools = request.get("tools")
    if isinstance(tools, list) and tools:
        body["tools"] = [
            {
                "name": tool["name"],
                "description": tool.get("description", ""),
                "input_schema": tool.get("inputSchema", {"type": "object"}),
            }
            for tool in tools
            if isinstance(tool, dict) and isinstance(tool.get("name"), str)
        ]
        if request.get("toolChoice") == "required":
            body["tool_choice"] = {"type": "any"}
    config = PROVIDERS["ucoreanthropic"]
    data = _request_json(
        "POST",
        f"{config['base_url']}/messages",
        key,
        body,
        extra_headers={
            "x-api-key": key,
            "anthropic-version": "2023-06-01",
        },
    )
    blocks = data.get("content")
    if not isinstance(blocks, list):
        raise ProviderError("Anthropic returned an invalid completion response.")
    content_parts = []
    tool_calls = []
    for block in blocks:
        if not isinstance(block, dict):
            raise ProviderError("Anthropic returned an invalid content block.")
        if block.get("type") == "text" and isinstance(block.get("text"), str):
            content_parts.append(block["text"])
        elif block.get("type") == "tool_use":
            if not isinstance(block.get("id"), str) or not isinstance(block.get("name"), str):
                raise ProviderError("Anthropic returned an invalid tool call.")
            tool_calls.append({
                "id": block["id"],
                "type": "function",
                "function": {
                    "name": block["name"],
                    "arguments": json.dumps(block.get("input", {})),
                },
            })
    return {
        "content": "".join(content_parts) or None,
        "tool_calls": tool_calls,
    }


def _model_catalog(group: str, store: Any) -> tuple[list[dict], str | None]:
    if group not in PROVIDERS:
        raise ValueError("Unknown model provider.")
    key = _read_key(store, group)
    if not key:
        if group == "ucoregemini":
            return [], (
                "Direct Gemini is unavailable: add GEMINI_API_KEY to the MarkSmith "
                "SnackMachine Secret Store, then reload VS Code. Gemini via OpenRouter remains available."
            )
        name = PROVIDERS[group]["key_names"][0]
        raise ProviderError(f"Missing {name} in the MarkSmith SnackMachine Secret Store.")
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
        raise ProviderError(f"Missing {name} in the MarkSmith SnackMachine Secret Store.")
    model_id = request.get("model")
    messages = request.get("messages")
    if not isinstance(model_id, str) or not isinstance(messages, list):
        raise ValueError("A model id and message list are required.")
    available_models = request.get("availableModels")
    if not isinstance(available_models, list) or model_id not in available_models:
        raise ValueError("The selected model is not available in the current provider catalog.")
    if group == "ucoreanthropic":
        return _anthropic_completion(request, key)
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
    except (ProviderError, TypeError, ValueError, KeyError) as error:
        response = {"error": str(error)}
    print(json.dumps(response))


if __name__ == "__main__":
    main()
