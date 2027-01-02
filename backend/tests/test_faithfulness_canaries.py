"""Faithfulness canaries + SnackMachine bridge fallback for the roundtable.

The assistive lane (summarise / rewrite / format / extract) is judged on
verbatim preservation of planted names, dates and amounts, with invented
amounts/dates penalised. On a host with no local Ollama (Dell), model
resolution falls back to the SnackMachine bridge's fixed iMac model — mocked
here at the httpx transport, so no network and no real token are involved.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest

from app.services import faithfulness_canaries as canaries
from app.services import local_assistant as assistant

MANAGER = Path(__file__).resolve().parents[2] / "scripts" / "ollama_models.py"
BRIDGE_MODEL = "llama3.2:3b"


# --- canary scoring -----------------------------------------------------------

def test_canaries_cover_assistive_tasks_with_planted_details():
    assert [c["task"] for c in canaries.CANARIES] == [
        "summarise", "rewrite", "format", "extract",
    ]
    for canary in canaries.CANARIES:
        # Every planted detail really is in the source it must survive from.
        for required in canary["required"]:
            assert required in canary["source"]


def test_score_canary_full_verbatim_no_invention():
    canary = canaries.CANARIES[0]
    row = canaries.score_canary(
        canary, "Marisol Vega booked the hall for 14 March 2027; deposit $4,250."
    )
    assert row["score"] == 1.0
    assert row["verbatim_missing"] == []
    assert row["invented"] == []


def test_score_canary_missing_and_invented_details():
    canary = canaries.CANARIES[0]
    row = canaries.score_canary(
        canary, "Marisol Vega booked the hall; deposit $9,999 due 2027-04-01."
    )
    # 1 of 3 planted details verbatim, two invented details at -0.2 each.
    assert row["verbatim_score"] == pytest.approx(1 / 3, abs=0.001)
    assert row["verbatim_missing"] == ["14 March 2027", "$4,250"]
    assert row["invented"] == ["$9,999", "2027-04-01"]
    assert row["score"] == 0.0  # floored, never negative


def test_score_canary_reformatted_amount_is_miss_not_invention():
    canary = canaries.CANARIES[0]
    row = canaries.score_canary(
        canary, "Marisol Vega, 14 March 2027, deposit $4250."
    )
    assert row["verbatim_missing"] == ["$4,250"]
    assert row["invented"] == []
    assert row["score"] == pytest.approx(2 / 3, abs=0.001)


async def test_run_canaries_aggregates_and_records_failures():
    async def echo_prompt(prompt: str) -> str:
        return prompt  # contains the source, so every planted detail survives

    result = await canaries.run_canaries(echo_prompt)
    assert result["ok"] is True
    assert result["faithfulness"] == 1.0
    assert [row["task"] for row in result["canaries"]] == [
        "summarise", "rewrite", "format", "extract",
    ]

    calls = {"n": 0}

    async def flaky(prompt: str) -> str:
        calls["n"] += 1
        if calls["n"] == 2:
            raise RuntimeError("bridge said no")
        return prompt

    result = await canaries.run_canaries(flaky)
    assert result["ok"] is False
    assert result["faithfulness"] == pytest.approx(0.75)
    assert result["canaries"][1]["error"] == "bridge said no"
    assert result["canaries"][1]["score"] == 0.0


# --- bridge client / resolve (mocked httpx) -----------------------------------

def _mock_bridge(monkeypatch, handler):
    """Route assistant httpx through a MockTransport; stub the token."""
    real_client = httpx.AsyncClient

    def factory(*args, **kwargs):
        kwargs.pop("trust_env", None)
        return real_client(transport=httpx.MockTransport(handler), *args, **kwargs)

    monkeypatch.setattr(assistant.httpx, "AsyncClient", factory)
    monkeypatch.setattr(assistant, "bridge_token", lambda: "test-token")
    monkeypatch.setenv("SNACKBAR_BRIDGE_URL", "https://bridge.example:8490")


def _status_handler(seen: list):
    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        assert request.headers["authorization"] == "Bearer test-token"
        if request.url.path == "/ollama/status":
            return httpx.Response(200, json={
                "ok": True, "reachable": True, "host": "freddy-imac",
                "model": BRIDGE_MODEL, "model_present": True,
                "models": [BRIDGE_MODEL],
            })
        return httpx.Response(404, json={"error": "not found"})

    return handler


async def test_resolve_falls_back_to_bridge_when_local_unavailable(monkeypatch):
    async def no_local():
        raise httpx.ConnectError("connection refused")

    monkeypatch.setattr(assistant, "inventory", no_local)
    seen: list = []
    _mock_bridge(monkeypatch, _status_handler(seen))

    target = await assistant.resolve_roundtable_target("", "project")
    assert target == {
        "model": BRIDGE_MODEL, "source": "bridge",
        "network": "tailnet-bridge-ollama", "host": "freddy-imac",
    }
    # The str wrapper existing callers use keeps returning just the name.
    assert await assistant.resolve_roundtable_model(BRIDGE_MODEL, "project") == BRIDGE_MODEL
    assert seen and all(r.url.host == "bridge.example" for r in seen)


async def test_resolve_falls_back_when_no_local_chat_model(monkeypatch):
    async def embed_only():
        return {"models": [{"name": "nomic-embed-text", "local_chat": False}]}

    monkeypatch.setattr(assistant, "inventory", embed_only)
    _mock_bridge(monkeypatch, _status_handler([]))

    target = await assistant.resolve_roundtable_target("", "knowledge")
    assert target["source"] == "bridge"
    assert target["model"] == BRIDGE_MODEL


async def test_resolve_prefers_local_and_never_calls_bridge(monkeypatch):
    async def local():
        return {"models": [
            {"name": "mistral:7b", "local_chat": True, "running": False,
             "coding_focused": False},
        ]}

    monkeypatch.setattr(assistant, "inventory", local)

    def handler(request):  # pragma: no cover - must not be reached
        raise AssertionError("bridge called despite a local chat model")

    _mock_bridge(monkeypatch, handler)
    target = await assistant.resolve_roundtable_target("", "project")
    assert target == {"model": "mistral:7b", "source": "local",
                      "network": "local-ollama-only", "host": "localhost"}
    # A non-local request while local chat exists still refuses honestly.
    with pytest.raises(ValueError, match="installed local chat model"):
        await assistant.resolve_roundtable_target("gone:7b", "project")


async def test_resolve_bridge_refuses_a_different_model(monkeypatch):
    async def no_local():
        raise httpx.ConnectError("connection refused")

    monkeypatch.setattr(assistant, "inventory", no_local)
    _mock_bridge(monkeypatch, _status_handler([]))
    with pytest.raises(ValueError, match="fixed model"):
        await assistant.resolve_roundtable_target("mistral:7b", "project")


async def test_resolve_fails_closed_when_bridge_down(monkeypatch):
    async def no_local():
        raise httpx.ConnectError("connection refused")

    monkeypatch.setattr(assistant, "inventory", no_local)

    def handler(request):
        return httpx.Response(503, json={
            "ok": False, "fail_closed": True,
            "remedy": "Ollama offline on iMac; no cloud fallback",
        })

    _mock_bridge(monkeypatch, handler)
    with pytest.raises(ValueError, match="failed closed.*Ollama offline"):
        await assistant.resolve_roundtable_target("", "project")


async def test_resolve_fails_closed_when_bridge_model_absent(monkeypatch):
    async def no_local():
        return {"models": []}

    monkeypatch.setattr(assistant, "inventory", no_local)

    def handler(request):
        return httpx.Response(200, json={
            "ok": True, "host": "freddy-imac", "model": BRIDGE_MODEL,
            "model_present": False, "models": [],
        })

    _mock_bridge(monkeypatch, handler)
    with pytest.raises(ValueError, match="not.*available"):
        await assistant.resolve_roundtable_target("", "project")


def test_bridge_token_fails_closed_without_store(monkeypatch, tmp_path):
    monkeypatch.delenv("SNACKBAR_BRIDGE_TOKEN", raising=False)
    monkeypatch.setenv("SNACKBAR_SECRET_DIR", str(tmp_path))

    def no_package():
        raise ImportError("no snackbar package")

    monkeypatch.setattr(assistant, "_snackbar_package_token", no_package)
    with pytest.raises(ValueError, match="refusing unauthenticated"):
        assistant.bridge_token()


def test_bridge_url_rejects_plain_http_off_loopback(monkeypatch):
    monkeypatch.setenv("SNACKBAR_BRIDGE_URL", "http://bridge.example:8490")
    with pytest.raises(ValueError, match="https"):
        assistant.bridge_url()
    monkeypatch.setenv("SNACKBAR_BRIDGE_URL", "https://bridge.example:8490/")
    assert assistant.bridge_url() == "https://bridge.example:8490"


# --- run_passes over the bridge ------------------------------------------------

async def test_run_passes_generates_via_bridge_with_honest_receipt(monkeypatch):
    async def no_local():
        raise httpx.ConnectError("connection refused")

    monkeypatch.setattr(assistant, "inventory", no_local)
    prompts: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["authorization"] == "Bearer test-token"
        if request.url.path == "/ollama/status":
            return httpx.Response(200, json={
                "ok": True, "host": "freddy-imac", "model": BRIDGE_MODEL,
                "model_present": True, "models": [BRIDGE_MODEL],
            })
        assert request.url.path == "/ollama/generate"
        body = json.loads(request.content)
        prompts.append(body["prompt"])
        assert body["options"]["num_predict"] == 512
        return httpx.Response(200, json={
            "ok": True, "model": BRIDGE_MODEL,
            "response": f"draft {len(prompts)} for the goal", "ms": 123,
        })

    _mock_bridge(monkeypatch, handler)
    outputs, receipt = await assistant.run_passes(
        goal="Plan the hall booking", purpose="project", model="",
        sources=[{"label": "Note", "text": "Marisol Vega, 14 March 2027, $4,250"}],
    )
    assert [o["role"] for o in outputs] == ["research", "create", "review"]
    assert all(o["ms"] == 123 for o in outputs)
    assert all(o["tokens"] == {"prompt_eval_count": None, "eval_count": None}
               for o in outputs)
    assert receipt["source"] == "bridge"
    assert receipt["network"] == "tailnet-bridge-ollama"
    assert receipt["model"] == BRIDGE_MODEL
    assert "final_content" in receipt and "citation_check" in receipt
    # Role prompt carries goal + labelled material, as the local path does.
    assert "Plan the hall booking" in prompts[0]
    assert "Marisol Vega" in prompts[0]
    assert "Researcher" in prompts[0]


# --- bake-off ranking -----------------------------------------------------------

def _manager(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("ollama_models_bakeoff", MANAGER)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "RANKING_FILE", tmp_path / "ranking.json")
    return module


def test_rank_runs_faithfulness_first_then_seconds(tmp_path, monkeypatch):
    manager = _manager(tmp_path, monkeypatch)
    runs = [
        {"model": "fast-inventor", "ok": True, "faithfulness": 0.4,
         "seconds": 1.0, "chars": 500},
        {"model": "slow-faithful", "ok": True, "faithfulness": 1.0,
         "seconds": 30.0, "chars": 300},
        {"model": "quick-faithful", "ok": True, "faithfulness": 1.0,
         "seconds": 5.0, "chars": 300},
        {"model": "broken", "ok": False, "faithfulness": 0.0,
         "seconds": 0.5, "chars": 0},
    ]
    assert [r["model"] for r in manager.rank_runs(runs)] == [
        "quick-faithful", "slow-faithful", "fast-inventor",
    ]


async def test_bake_off_scores_bridge_model_and_writes_ranking(tmp_path, monkeypatch):
    manager = _manager(tmp_path, monkeypatch)

    async def fake_target(model, purpose):
        return {"model": model, "source": "bridge",
                "network": "tailnet-bridge-ollama", "host": "freddy-imac"}

    async def fake_generate(prompt, *, options=None):
        return {"ok": True, "model": BRIDGE_MODEL, "response": prompt, "ms": 10}

    monkeypatch.setattr(assistant, "resolve_roundtable_target", fake_target)
    monkeypatch.setattr(assistant, "bridge_generate", fake_generate)
    from app.services import writing_assist
    monkeypatch.setattr(writing_assist, "record_usage", lambda *a: None)

    ranking = await manager.bake_off([BRIDGE_MODEL])
    assert ranking["kind"] == "model-bake-off"
    assert ranking["order"] == [BRIDGE_MODEL]
    run = ranking["runs"][0]
    assert run["ok"] is True
    assert run["faithfulness"] == 1.0
    assert run["source"] == "bridge"
    assert [c["task"] for c in run["canaries"]] == [
        "summarise", "rewrite", "format", "extract",
    ]
    written = json.loads((tmp_path / "ranking.json").read_text(encoding="utf-8"))
    assert written["order"] == [BRIDGE_MODEL]
    # The old name remains a working alias.
    assert (await manager.roundtable([BRIDGE_MODEL]))["order"] == [BRIDGE_MODEL]


async def test_skill_bake_off_action_and_roundtable_alias(monkeypatch):
    from app.skills.builtin import ollama_models as skill

    calls: list = []

    async def fake_bake_off(names, task):
        calls.append((names, task))
        return {"kind": "model-bake-off", "order": names, "runs": []}

    fake_module = SimpleNamespace(
        bake_off=fake_bake_off,
        ollama_policy=lambda: {"keep": [BRIDGE_MODEL]},
    )
    monkeypatch.setattr(skill, "_manager", lambda: fake_module)
    instance = skill.OllamaModels()

    result = await instance.run(action="bake-off", models=BRIDGE_MODEL)
    assert result["action"] == "bake-off"
    result = await instance.run(action="roundtable", models=BRIDGE_MODEL)
    assert result["action"] == "bake-off"  # alias lands on the new name
    assert calls == [([BRIDGE_MODEL], "writing")] * 2
