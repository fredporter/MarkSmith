import asyncio
import json
import sys
from pathlib import Path

import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.api import binder_uis_api as api  # noqa: E402


def test_scoring_weighted_topsis_sensitivity():
    scores = api.score_decision(api.EXAMPLE_DECISION["criteria"],
                                api.EXAMPLE_DECISION["alternatives"])
    assert scores["winner"] == "Option B"  # 6.6 vs A 4.2, do-nothing 1.2
    assert {r["name"] for r in scores["topsis"]} == {"Option A", "Option B", "Do nothing"}
    assert scores["sensitivity"]["top_criterion"] in ("cost", "quality")
    assert "±20%" in scores["sensitivity"]["note"]


def test_scoring_validation():
    with pytest.raises(ValueError, match="weights sum"):
        api.score_decision([{"name": "cost", "weight": 0.5, "direction": "lower"}],
                           [{"name": "A", "scores": {"cost": 1}}])
    with pytest.raises(ValueError, match="missing"):
        api.score_decision([{"name": "cost", "weight": 1.0, "direction": "lower"}],
                           [{"name": "A", "scores": {}}])


def test_decision_roundtrip_and_seed(tmp_path):
    decisions = api.list_decisions(tmp_path)
    assert len(decisions) == 1 and decisions[0]["scores"]["winner"]
    d = api.parse_decision(api.render_decision(api.EXAMPLE_DECISION), "x")
    assert d["criteria"] == api.EXAMPLE_DECISION["criteria"]
    assert d["alternatives"][0]["scores"]["cost"] == 8


def test_meals_seed_grocery_and_cook_log(tmp_path):
    recipes = api.list_recipes(tmp_path)
    assert len(recipes) == 3
    assert recipes[0]["rating"] == 5  # favourites first
    grocery = api.grocery_list(tmp_path)
    depts = [d["department"] for d in grocery["departments"]]
    assert depts == sorted(depts, key=api.DEPARTMENTS.index)
    produce = next(d for d in grocery["departments"] if d["department"] == "produce")
    lemon = next(i for i in produce["items"] if i["item"] == "lemon")
    assert lemon["qty"] == 2  # merged across two recipes
    cooked = api.log_cook(tmp_path, "slow-beef-ragu", 4, "rich, repeat",
                          cooked_on="2026-12-27")
    assert cooked["rating"] == 4 and cooked["last_cooked"] == "2026-12-27"
    assert any("★★★★☆" in e for e in cooked["cook_log"])
    assert "braise" in cooked["method"]  # method preserved on rewrite


def test_week_write(tmp_path):
    week = api.write_week(tmp_path, ["miso-salmon-and-greens"], "approved")
    assert week["slugs"] == ["miso-salmon-and-greens"]
    assert week["status"] == "approved"


def test_api_endpoints(tmp_path, monkeypatch):
    monkeypatch.setenv("MARKSMITH_DECISIONS_DIR", str(tmp_path / "decisions"))
    monkeypatch.setenv("MARKSMITH_MEALS_DIR", str(tmp_path / "meals"))

    async def run():
        app = web.Application()
        api.register_binder_uis_routes(app)
        client = TestClient(TestServer(app))
        await client.start_server()
        try:
            r = await client.get("/api/decisions")
            assert r.status == 200
            slug = (await r.json())["decisions"][0]["slug"]
            r = await client.post(f"/api/decisions/{slug}/score", json={})
            assert (await r.json())["scores"]["winner"]
            r = await client.post("/api/decisions", json={
                "title": "Test call",
                "criteria": [{"name": "cost", "weight": 1.0, "direction": "lower"}],
                "alternatives": [{"name": "Cheap", "scores": {"cost": 2}},
                                 {"name": "Dear", "scores": {"cost": 9}}]})
            assert r.status == 201
            r = await client.post("/api/decisions/test-call/outcome",
                                  json={"outcome": "Cheap", "rationale": "budget"})
            assert (await r.json())["decision"]["status"] == "decided"
            assert (tmp_path / "decisions" / "test-call.md").exists()
            r = await client.get("/api/meals/grocery")
            assert (await r.json())["departments"]
            r = await client.put("/api/meals/week",
                                 json={"slugs": ["lemon-chicken-traybake"]})
            assert r.status == 200
            r = await client.post("/api/meals/recipes/lemon-chicken-traybake/cook",
                                  json={"rating": 5, "verdict": "great"})
            assert (await r.json())["recipe"]["rating"] == 5
            r = await client.get("/api/decisions/nope")
            assert r.status == 404
        finally:
            await client.close()

    asyncio.run(run())
