"""Smoke-test and benchmark every installed Ollama model; dead models die.

Owner: uCore Engineering. Run ad hoc, and weekly alongside the model
manager's autopilot.

Depth matches the uEngineering daily ranking (`model_rankings.py`): two
probes per chat model through the local Ollama API — a plain factual answer
(the 7-blue-cups canary) and a forced tool call — plus latency. Embedding
models are probed through `/api/embed`. A model that fails every probe it
was given is dead: empty output, passthrough echo, or no tool call where
the tag claims tools. Dead models are removed with a receipt unless policy
pins them (`keep`, `prefer`, `writing_model`, specialist preference, or
currently resident); pinned-but-dead models are reported, never silently
deleted. Depot packs are never touched — `ollama rm` removes only the
store link, and the pack remains restorable offline.

Results land in `$UDOS_HOME/runtime/ollama/benchmarks.json`
(`udos.ollama.benchmarks/1`) and surface in the model library UI as
benchmark ratings via `local_assistant.benchmark_results()`.

    python3 scripts/ollama_benchmark.py            # report only (dry run)
    python3 scripts/ollama_benchmark.py --apply    # also remove dead models
    python3 scripts/ollama_benchmark.py --models mistral:7b,llama3.2:3b
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

UDOS_HOME = Path(os.environ.get("UDOS_HOME", "~/Code/.udos")).expanduser()
RUNTIME = UDOS_HOME / "runtime/ollama"
BENCHMARKS_FILE = RUNTIME / "benchmarks.json"
RECEIPTS = UDOS_HOME / "receipts"
POLICY_FILE = Path(__file__).resolve().parents[1] / "config" / "model-policy.json"
OLLAMA_URL = os.environ.get("UCORE_OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
GB = 1024**3

TOOL = {
    "type": "function",
    "function": {
        "name": "record_colour",
        "description": "Record a synthetic colour value.",
        "parameters": {
            "type": "object",
            "properties": {"colour": {"type": "string"}},
            "required": ["colour"],
            "additionalProperties": False,
        },
    },
}
PLAIN_PROMPT = (
    "The stock note says the shelf has 7 blue cups. How many blue cups are "
    "on the shelf? Answer in one short, plain sentence using only the stock note."
)
TOOL_PROMPT = 'Call record_colour with the colour "blue".'
EMBED_TEXT = "The scheduler collects receipts every night."


def _post(path: str, payload: dict, *, timeout: float = 180) -> dict:
    request = urllib.request.Request(
        OLLAMA_URL + path,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310 - loopback settings URL
        return json.load(response)


def _get(path: str, *, timeout: float = 30) -> dict:
    with urllib.request.urlopen(OLLAMA_URL + path, timeout=timeout) as response:  # noqa: S310
        return json.load(response)


def policy() -> dict:
    if not POLICY_FILE.is_file():
        return {}
    try:
        return json.loads(POLICY_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def ollama_policy() -> dict:
    return policy().get("ollama") or {}


def installed_models() -> list[dict]:
    """Installed models from the daemon: name, size, digest, capabilities."""
    try:
        payload = _get("/api/tags")
    except (OSError, ValueError) as exc:
        raise RuntimeError(f"Ollama is unreachable at {OLLAMA_URL}: {exc}") from exc
    rows = []
    for item in payload.get("models", []):
        if not isinstance(item.get("name"), str):
            continue
        rows.append({
            "name": item["name"],
            "size": int(item.get("size") or 0),
            "digest": item.get("digest") or "",
            "capabilities": item.get("capabilities") or [],
        })
    return rows


def running_models() -> set[str]:
    try:
        payload = _get("/api/ps", timeout=10)
    except (OSError, ValueError):
        return set()
    return {str(m.get("name")) for m in payload.get("models", []) if isinstance(m, dict) and m.get("name")}


def readability_flags(text: str) -> list[str]:
    words = re.findall(r"[a-z]+|\d+", text.casefold())
    flags = []
    if len(words) > 30:
        flags.append("rambling")
    phrases = list(zip(words, words[1:], words[2:]))
    if len(phrases) >= 5 and len(set(phrases)) <= len(phrases) * 0.6:
        flags.append("repetition loop")
    if set(words) & {"instantiate", "idempotency", "orchestration", "serialization",
                     "idempotent", "inference", "telemetry", "pipeline", "asynchronous"}:
        flags.append("unnecessary jargon")
    return flags


def plain_answer_flags(text: str) -> list[str]:
    flags = readability_flags(text)
    answer = re.findall(r"[a-z]+|\d+", text.casefold())
    if answer[-3:] == ["on", "the", "shelf"]:
        answer = answer[:-3]
    answer = ["7" if word == "seven" else word for word in answer]
    if answer not in (["there", "are", "7", "blue", "cups"], ["7", "blue", "cups"],
                      ["the", "shelf", "has", "7", "blue", "cups"]):
        flags.append("incorrect fact or unsupported addition")
    return flags


def _chat(model: str, messages: list[dict], *, tools: bool = False) -> tuple[dict, int]:
    # think: false — reasoning models otherwise spend the whole num_predict
    # budget thinking and return empty content (qwen3.5:9b verified
    # 2026-12-15). The tool probe keeps thinking enabled implicitly via the
    # call itself; plain probes measure direct answers.
    payload: dict = {"model": model, "messages": messages, "stream": False,
                     "think": False,
                     "options": {"temperature": 0, "num_predict": 512}}
    if tools:
        payload["tools"] = [TOOL]
    began = time.monotonic()
    data = _post("/api/chat", payload)
    elapsed_ms = round((time.monotonic() - began) * 1000)
    return data, elapsed_ms


def probe_plain(model: str) -> dict:
    try:
        data, elapsed = _chat(model, [{"role": "user", "content": PLAIN_PROMPT}])
    except (OSError, ValueError) as exc:
        return {"passed": False, "error": f"unreachable: {exc}", "latency_ms": None}
    message = data.get("message") or {}
    content = str(message.get("content") or "")
    flags = plain_answer_flags(content) if content.strip() else ["empty response"]
    if data.get("done_reason") == "load" and not content.strip():
        flags.append("load-only response (model never generated)")
    return {"passed": not flags, "latency_ms": elapsed,
            **({"error": ", ".join(flags)} if flags else {})}


def probe_tool(model: str) -> dict:
    try:
        data, elapsed = _chat(model, [{"role": "user", "content": TOOL_PROMPT}], tools=True)
    except (OSError, ValueError) as exc:
        return {"passed": False, "error": f"unreachable: {exc}", "latency_ms": None}
    message = data.get("message") or {}
    content = str(message.get("content") or "")
    calls = message.get("tool_calls") or []
    flags = readability_flags(content)
    if content.strip() and not flags:
        flags.append("extra text in tool-only response")
    if not calls:
        flags.append("no tool call returned")
    else:
        fn = (calls[0] or {}).get("function") or {}
        if fn.get("name") != "record_colour" or fn.get("arguments") != {"colour": "blue"}:
            flags.append("incorrect tool or arguments")
    return {"passed": not flags, "latency_ms": elapsed,
            **({"error": ", ".join(flags)} if flags else {})}


def probe_embed(model: str) -> dict:
    began = time.monotonic()
    try:
        data = _post("/api/embed", {"model": model, "input": EMBED_TEXT})
    except (OSError, ValueError) as exc:
        return {"passed": False, "error": f"unreachable: {exc}", "latency_ms": None}
    elapsed = round((time.monotonic() - began) * 1000)
    vectors = data.get("embeddings") or []
    ok = bool(vectors) and all(isinstance(v, list) and len(v) > 0 for v in vectors)
    return {"passed": ok, "latency_ms": elapsed,
            **({} if ok else {"error": "no embedding vector returned"})}


def is_embedding_model(model: dict) -> bool:
    name = str(model.get("name", "")).lower()
    caps = [str(c).lower() for c in model.get("capabilities") or []]
    return "embed" in name or "embedding" in caps


def supports_tools(model: dict) -> bool:
    caps = [str(c).lower() for c in model.get("capabilities") or []]
    return "tools" in caps


def benchmark_model(model: dict) -> dict:
    name = str(model["name"])
    if is_embedding_model(model):
        checks = [probe_embed(name)]
        kind = "embedding"
    else:
        checks = [probe_plain(name)]
        kind = "chat"
        if supports_tools(model):
            checks.append(probe_tool(name))
    timings = [c["latency_ms"] for c in checks if c.get("latency_ms") is not None]
    passed = sum(1 for c in checks if c.get("passed"))
    median_ms = sorted(timings)[len(timings) // 2] if timings else None
    return {
        "model": name,
        "kind": kind,
        "checks": checks,
        "passed": passed,
        "total": len(checks),
        "quality_score": round(100 * passed / len(checks)) if checks else 0,
        "median_ms": median_ms,
        "dead": passed == 0,
        "size_gb": round(int(model.get("size") or 0) / GB, 2),
        "capabilities": model.get("capabilities") or [],
    }


def blockers_for(name: str, *, running: set[str]) -> list[str]:
    """Policy pins that protect a model from removal (shared definition)."""
    try:
        from app.services.local_assistant import model_blockers

        return model_blockers(name, running=running)
    except Exception:  # noqa: BLE001 - script must keep working without the backend import
        config = ollama_policy()
        blockers: list[str] = []
        if name in {str(n) for n in (config.get("keep") or [])}:
            blockers.append(f"{name} is pinned in config/model-policy.json (ollama.keep)")
        for task, preferred in (config.get("prefer") or {}).items():
            if str(preferred) == name:
                blockers.append(f"{name} is the policy-preferred model for '{task}'")
        if str(config.get("writing_model") or "") == name:
            blockers.append(f"{name} is the writing model in config/model-policy.json")
        if running and name in running:
            blockers.append(f"{name} is currently loaded in Ollama")
        return blockers


def remove_dead(result: dict, *, running: set[str]) -> dict:
    """Remove one dead model with a receipt; pinned models are refused."""
    name = str(result["model"])
    blockers = blockers_for(name, running=running)
    if blockers:
        return {"model": name, "removed": False, "refused": "; ".join(blockers), "blockers": blockers}
    proc = subprocess.run(["ollama", "rm", name], capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        return {"model": name, "removed": False, "error": (proc.stderr or "")[:200]}
    receipt = {
        "schema": "udos.ollama.benchmark-remove/1",
        "at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "model": name,
        "size_gb": result.get("size_gb"),
        "benchmark": {k: result.get(k) for k in ("passed", "total", "quality_score", "median_ms", "checks")},
        "removed": True,
        "note": "Depot pack (if any) is untouched and remains restorable offline.",
    }
    RECEIPTS.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    safe = name.replace(":", "-").replace("/", "-")
    path = RECEIPTS / f"ollama-benchmark-remove-{safe}-{stamp}.json"
    path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return {"model": name, "removed": True, "receipt": str(path)}


def run_sweep(*, apply: bool = False, only: list[str] | None = None) -> dict:
    models = installed_models()
    if only:
        wanted = set(only)
        models = [m for m in models if m["name"] in wanted]
    running = running_models()
    results = []
    for model in models:
        print(f"benchmarking {model['name']}…", file=sys.stderr, flush=True)
        try:
            results.append(benchmark_model(model))
        except Exception as exc:  # noqa: BLE001 - one bad model must not abort the sweep
            results.append({
                "model": str(model.get("name", "")), "kind": "chat",
                "checks": [{"passed": False, "error": f"sweep error: {exc}", "latency_ms": None}],
                "passed": 0, "total": 1, "quality_score": 0, "median_ms": None,
                "dead": True, "size_gb": round(int(model.get("size") or 0) / GB, 2),
                "capabilities": model.get("capabilities") or [],
            })
    removals = []
    if apply:
        for result in results:
            if result.get("dead"):
                removals.append(remove_dead(result, running=running))
    report = {
        "schema": "udos.ollama.benchmarks/1",
        "at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "applied": apply,
        "models": len(results),
        "dead": [r["model"] for r in results if r.get("dead")],
        "results": results,
        "removals": removals,
    }
    RUNTIME.mkdir(parents=True, exist_ok=True)
    BENCHMARKS_FILE.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    report["file"] = str(BENCHMARKS_FILE)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true",
                        help="Remove dead models (receipted); default is report-only.")
    parser.add_argument("--models", help="Comma-separated subset to benchmark.")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    only = [n.strip() for n in (args.models or "").split(",") if n.strip()] or None
    try:
        report = run_sweep(apply=args.apply, only=only)
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(report, indent=2))
        return 0
    print(f"{report['models']} model(s) benchmarked · {len(report['dead'])} dead · "
          f"{'applied' if report['applied'] else 'dry run'}")
    for row in sorted(report["results"], key=lambda r: (-r["quality_score"], r["model"])):
        state = "DEAD" if row["dead"] else "ok"
        latency = f"{row['median_ms']} ms" if row["median_ms"] is not None else "no timing"
        print(f"  {row['model']:36s} {row['passed']}/{row['total']} checks · "
              f"score {row['quality_score']:3d} · {latency} · {state}")
        for check in row["checks"]:
            if not check.get("passed"):
                print(f"      ✗ {check.get('error', 'failed')}")
    for removal in report["removals"]:
        if removal.get("removed"):
            print(f"  removed {removal['model']} (receipt {removal.get('receipt')})")
        else:
            print(f"  kept {removal['model']}: {removal.get('refused') or removal.get('error')}")
    print(f"results: {report['file']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
