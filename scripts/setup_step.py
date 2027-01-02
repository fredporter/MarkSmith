#!/usr/bin/env python3
"""Run one outstanding Setup step from this device's Terminal.

Talks only to local MarkSmith on 127.0.0.1:8484 (or UCORE_URL).
Secret values are typed at a hidden prompt and are never printed.
Public keys are not accepted as commands.

Usage:
  python3 "$HOME/Code/MarkSmith/scripts/setup_step.py" STORY_ID STEP_KEY
  python3 "$HOME/Code/MarkSmith/scripts/setup_step.py" STORY_ID STEP_KEY --choice VALUE
"""
from __future__ import annotations

import argparse
import getpass
import json
import os
import sys
import urllib.error
import urllib.request
from typing import Any

DEFAULT_BASE_URL = os.environ.get("UCORE_URL", "http://127.0.0.1:8484")


def request_json(
    method: str,
    path: str,
    payload: dict[str, Any] | None = None,
    timeout: int = 180,
) -> dict[str, Any]:
    url = DEFAULT_BASE_URL.rstrip("/") + path
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {"Accept": "application/json", "X-Actor": "setup-step-cli"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
        try:
            parsed = json.loads(details) if details else {}
            message = parsed.get("error") or details or str(exc)
        except json.JSONDecodeError:
            message = details or str(exc)
        raise RuntimeError(f"HTTP {exc.code}: {message}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Request failed: {exc.reason}") from exc


def _step_key(step: dict[str, Any]) -> str:
    return str(step.get("namespace") or step.get("kind") or "")


def find_step(story_id: str, step_key: str) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    data = request_json("GET", "/api/setup-stories", timeout=20)
    for story in data.get("outstanding") or []:
        if story.get("id") != story_id:
            continue
        for step in story.get("steps") or []:
            if _step_key(step) == step_key or step.get("kind") == step_key:
                return story, step
        return story, None
    return None, None


def _hidden(prompt: str) -> str:
    if not sys.stdin.isatty():
        raise RuntimeError(
            "This step needs a hidden prompt in Terminal. "
            "Run the command on this device; do not pipe a secret in."
        )
    value = getpass.getpass(prompt)
    if not value.strip():
        raise RuntimeError("No value entered.")
    return value.strip()


def _safe_print(payload: dict[str, Any], fallback: str) -> None:
    text = payload.get("detail") or payload.get("stored") or fallback
    print(text)


def run_step(story_id: str, step_key: str, choice: str | None = None) -> int:
    story, step = find_step(story_id, step_key)
    if story is None or step is None:
        print("Already complete on this device.")
        return 0

    kind = str(step.get("kind") or "")
    action = str(step.get("action") or "")

    if action:
        try:
            result = request_json(
                "POST",
                f"/api/setup-stories/{story_id}/action",
                {"action": action},
            )
            _safe_print(result, "Done and verified.")
            return 0
        except RuntimeError:
            if not step.get("secretFallback"):
                raise
            # Local Secret Store could not supply the value. Ask here,
            # hidden, and write it straight into SnackMachine.

    if kind == "migrate-encryption-key":
        result = request_json(
            "POST",
            f"/api/setup-stories/{story_id}/migrate-encryption-key",
            {},
        )
        _safe_print(result, "Encryption key migrated to SnackMachine and verified.")
        return 0

    if kind == "cogsend-api-key":
        value = _hidden("CogSend API key (hidden): ")
        result = request_json(
            "POST",
            f"/api/setup-stories/{story_id}/cogsend-api-key",
            {"value": value},
        )
        _safe_print(result, "CogSend API key saved to SnackMachine.")
        return 0

    if kind.startswith("collections-") and kind != "collections-enable":
        result = request_json(
            "POST",
            "/api/setup-stories/collections-fst/verify",
            {"kind": kind},
        )
        if result.get("verified"):
            _safe_print(result, "Verified.")
            return 0
        print(result.get("detail") or "Not found yet.")
        return 1

    if kind == "collections-enable":
        result = request_json(
            "POST",
            "/api/setup-stories/collections-fst/enable",
            {},
        )
        _safe_print(result, "FST collection enabled and verified.")
        return 0

    choices = step.get("choices") or []
    if choices:
        allowed = {str(item.get("value")) for item in choices}
        if not choice:
            labels = ", ".join(sorted(allowed))
            raise RuntimeError(f"Choose one of: {labels} (pass --choice VALUE)")
        value = choice.strip().upper()
        if value not in allowed:
            raise RuntimeError("choose one of: " + ", ".join(sorted(allowed)))
        result = request_json(
            "POST",
            f"/api/setup-stories/{story_id}/secret",
            {"namespace": step.get("namespace"), "value": value},
        )
        _safe_print(result, "Decision recorded.")
        return 0

    if step.get("doneOnly"):
        result = request_json(
            "POST",
            f"/api/setup-stories/{story_id}/secret",
            {"namespace": step.get("namespace"), "value": "DONE"},
        )
        _safe_print(result, "Marked done.")
        return 0

    value = _hidden(f"{step.get('label') or 'Value'} (hidden): ")
    result = request_json(
        "POST",
        f"/api/setup-stories/{story_id}/secret",
        {"namespace": step.get("namespace"), "value": value},
    )
    _safe_print(result, "Saved to SnackMachine.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run one outstanding Setup step without printing secrets.")
    parser.add_argument("story_id")
    parser.add_argument("step_key")
    parser.add_argument("--choice", default=None)
    args = parser.parse_args(argv)
    try:
        return run_step(args.story_id, args.step_key, args.choice)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
