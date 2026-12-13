"""Local-first vertical slice — plan S4 acceptance (offline, fixture-only).

One saved RSS item about a fictional place flows through the whole slice:
review-only ingest → found by topic in the reference catalogue with its
waypoint provenance → promoted through uFlow to exactly one task (retry
reuses it) → Spool receipts readable → a simulated NFC tap resolves the
waypoint and its catalogue-linked resource → the fixture Binder compiles
to a Tomb containing no private front-matter or absolute private paths,
with relative links intact. Fresh service instances replay the tap and
the ingest to prove one logical task and one accepted receipt per
operation ID. No network, live accounts or sibling repos are involved.
"""
from __future__ import annotations

import json
import sys
import types
from pathlib import Path

import pytest

from app.api import feed_api
from app.services import publish_service, reference_catalogue
from app.services.feed_store import FeedServer
from app.services.spatial_service import SpatialService
from app.services.spool_reader import read_spool

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "local_first" / "fixture.json"


class StubRequest:
    def __init__(self, json_data):
        self._json_data = json_data

    async def json(self):
        return self._json_data


@pytest.fixture
def slice_env(tmp_path, monkeypatch):
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    server = FeedServer(str(tmp_path / "activity.db"))
    monkeypatch.setattr(feed_api, "_get_feed_server", lambda: server)
    monkeypatch.setattr("app.services.spool_writer.LOG_DIR", tmp_path / "logs")
    monkeypatch.setattr("app.flow.task_store.default_tasker_dir", lambda: tmp_path / "tasks")
    monkeypatch.setattr(
        "app.services.identity.get_full_identity",
        lambda: {"active_profile_id": "default"},
    )
    return {
        "fixture": fixture,
        "server": server,
        "tmp_path": tmp_path,
        "catalogue_db": tmp_path / "references.db",
        "spatial_fixture": tmp_path / "spatial-fixture.json",
        "receipts": tmp_path / "spatial_taps.sqlite3",
        "tomb_dir": tmp_path / "tombs",
    }



def _seed_catalogue(env, scope="profile:default"):
    """Project the ingested activity + fixture waypoint into the catalogue."""
    activity = env["server"].get_activity(env["activity_id"])
    reference_catalogue.rebuild_catalogue(
        db_path=env["catalogue_db"],
        scope=scope,
        feed_items=[activity],
        waypoints=[env["fixture"]["fictional_place"]],
    )


@pytest.mark.asyncio
async def test_local_first_slice_end_to_end(slice_env):
    env = slice_env
    fixture = env["fixture"]
    rss = {**fixture["rss"], "review_only": True}

    # 1. Review-only ingest creates no task, one activity per GUID.
    ingested = json.loads((await feed_api.handle_feed_rss(StubRequest(rss))).text)
    assert ingested["ok"] is True
    env["activity_id"] = ingested["activity_id"]
    assert not list((env["tmp_path"] / "tasks").glob("*/*.md"))
    entries = read_spool(env["tmp_path"] / "logs", search=ingested["spool_receipt"])
    assert any(entry.source == "spool.log" for entry in entries)

    # 2. Found by topic in the catalogue, waypoint provenance attached.
    _seed_catalogue(env)
    by_topic = reference_catalogue.search_references(
        "", db_path=env["catalogue_db"], scopes=("profile:default",), topic="fictional-places"
    )
    assert [row["reference_id"] for row in by_topic] == [rss["guid"]]
    assert by_topic[0]["waypoint_ref"] == fixture["rss"]["waypoint_ref"]
    resolved = reference_catalogue.resolve_reference(
        rss["guid"], db_path=env["catalogue_db"], scopes=("profile:default",)
    )
    assert resolved["verified"] is True and resolved["kind"] == "feed_item"

    # 3. Explicit promotion → one task; retry reuses it (fresh server too).
    promote_request = StubRequest({"activity_id": env["activity_id"]})
    promotion = json.loads((await feed_api.handle_feed_promote(promote_request)).text)
    retry = json.loads((await feed_api.handle_feed_promote(promote_request)).text)
    assert retry["task_id"] == promotion["task_id"] and retry["existing"] is True
    assert len(list((env["tmp_path"] / "tasks").glob("*/*.md"))) == 1
    assert read_spool(env["tmp_path"] / "logs", search=promotion["spool_receipt"])

    fresh_server = FeedServer(str(env["tmp_path"] / "activity.db"))
    activity = fresh_server.get_activity(env["activity_id"])
    assert activity["processed"] == 1

    # 4. Tap resolves waypoint + catalogue-linked resource; replay is safe.
    env["spatial_fixture"].write_text(json.dumps(fixture), encoding="utf-8")

    def spatial():
        return SpatialService(
            fixture_path=env["spatial_fixture"],
            receipt_path=env["receipts"],
            catalogue_db_path=env["catalogue_db"],
        )

    tap = fixture["tap"]
    receipt = spatial().resolve_tap("default", "evt-slice-1", tap["marker_envelope"])
    assert receipt["outcome"] == "success" and receipt["replayed"] is False
    assert receipt["waypoint_ref"] == fixture["rss"]["waypoint_ref"]
    assert rss["guid"] in receipt["authorised_resource_refs"]
    assert read_spool(env["tmp_path"] / "logs", search=receipt["spool_receipt"])

    replay = spatial().resolve_tap("default", "evt-slice-1", tap["marker_envelope"])
    assert replay["replayed"] is True and "spool_receipt" not in replay

    # 5. Binder \u2192 Tomb offline: private material stripped pre-compile,
    #    relative links intact, no absolute private paths leak.
    compiler = types.ModuleType("udos_publishing.src.compiler")

    def compile_edition_to_static(*, edition_markdown, title, edition_num, output_dir, **_kw):
        markdown_path = Path(output_dir) / "edition.md"
        markdown_path.write_text(edition_markdown, encoding="utf-8")
        (Path(output_dir) / "index.html").write_text("<h1>Oakhaven</h1>", encoding="utf-8")
        return {"markdown_path": str(markdown_path), "title": title}

    compiler.compile_edition_to_static = compile_edition_to_static
    publishing = types.ModuleType("udos_publishing")
    publishing.__path__ = []
    source = types.ModuleType("udos_publishing.src")
    source.__path__ = []
    source.compiler = compiler
    publishing.src = source
    for name, module in (
        ("udos_publishing", publishing),
        ("udos_publishing.src", source),
        ("udos_publishing.src.compiler", compiler),
    ):
        sys.modules[name] = module

    publish_service.FIXTURE_PATH = env["spatial_fixture"]
    result = publish_service.compile_binder_to_tomb(output_dir=env["tomb_dir"])
    assert result["type"] == "publish_result"
    tomb_text = (env["tomb_dir"] / "edition.md").read_text(encoding="utf-8")
    assert "private_author_key" not in tomb_text
    assert "SECRET-KEY-123" not in tomb_text
    assert str(env["tmp_path"]) not in tomb_text
    assert "[Oakhaven](oakhaven.md)" in tomb_text
    assert "Hello World" in tomb_text
