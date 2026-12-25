import base64
import json

import pytest

from app.api import markup_api


@pytest.fixture()
def notes(tmp_path, monkeypatch):
    path = tmp_path / "markup-notes.md"
    monkeypatch.setattr(markup_api, "NOTES", path)
    monkeypatch.setattr(markup_api, "SCREENSHOT_DIR", tmp_path / "markup-screenshots")
    return path


def _payload():
    return {
        "schemaVersion": 2,
        "note": "This is a large button, not an icon",
        "path": "/workflow?tab=mission-control",
        "target": "view_list",
        "x": 814,
        "y": 288,
        "diagnostics": {
            "capturedAt": "2026-12-18T02:52:00.000Z",
            "route": "/workflow?tab=mission-control",
            "browser": {"userAgent": "TestBrowser/1.0"},
            "viewport": {"innerWidth": 1512, "innerHeight": 982},
            "element": {"tag": "button", "classes": ["toggle"]},
            "icons": [{"text": "view_list", "rendering": "text-fallback"}],
            "screenshot": {"status": "not-requested", "path": None},
        },
        "screenshot": {"status": "not-requested"},
    }


def test_record_is_structured(notes):
    record = markup_api.build_record(_payload(), {"User-Agent": "HeaderBrowser/2.0"})
    text = markup_api.format_record(record)
    assert "target: 'view_list'" in text
    assert "```json" in text
    structured = json.loads(text.split("```json\n", 1)[1].rsplit("\n  ```", 1)[0].replace("\n  ", "\n"))
    assert structured["route"] == "/workflow?tab=mission-control"
    assert structured["requestUserAgent"] == "HeaderBrowser/2.0"
    assert structured["diagnostics"]["browser"]["userAgent"] == "TestBrowser/1.0"
    assert structured["diagnostics"]["icons"][0]["rendering"] == "text-fallback"
    assert structured["screenshot"]["status"] == "not-requested"


def test_screenshot_is_saved_and_referenced_by_path(notes, tmp_path):
    payload = _payload()
    jpeg = b"\xff\xd8\xff" + b"fake-jpeg-body"
    payload["screenshot"] = {
        "status": "captured",
        "mimeType": "image/jpeg",
        "width": 800,
        "height": 600,
        "dataUrl": "data:image/jpeg;base64," + base64.b64encode(jpeg).decode(),
    }
    record = markup_api.build_record(payload, {})
    screenshot = record["screenshot"]
    assert screenshot["status"] == "saved"
    assert screenshot["path"].endswith(".jpg")
    assert (tmp_path / "markup-screenshots").exists()
    assert open(screenshot["path"], "rb").read() == jpeg
    assert "dataUrl" not in json.dumps(record)


def test_bad_screenshot_is_rejected_without_bytes(notes):
    payload = _payload()
    payload["screenshot"] = {
        "status": "captured",
        "mimeType": "image/jpeg",
        "dataUrl": "data:image/jpeg;base64," + base64.b64encode(b"not-a-jpeg").decode(),
    }
    record = markup_api.build_record(payload, {})
    assert record["screenshot"]["status"] == "error"
    assert record["screenshot"]["path"] is None


def test_click_comes_from_diagnostics_not_popup_position(notes):
    payload = _payload()
    payload["x"], payload["y"] = 8, 8  # clamped popup position (legacy bug)
    payload["diagnostics"]["click"] = {
        "clientX": 360, "clientY": 130, "pageX": 360, "pageY": 130,
        "offsetInElement": {"x": 12, "y": 9, "xPercent": 4.0, "yPercent": 30.0},
    }
    record = markup_api.build_record(payload, {})
    assert record["schemaVersion"] == 3
    assert record["click"]["x"] == 360 and record["click"]["y"] == 130
    assert record["click"]["offsetInElement"]["xPercent"] == 4.0
    assert "@(360,130)" in markup_api.format_record(record)


def test_screenshot_failure_is_visible_in_summary(notes):
    payload = _payload()
    payload["screenshot"] = {
        "status": "error", "method": "snapdom",
        "error": "SecurityError: canvas tainted",
    }
    record = markup_api.build_record(payload, {})
    text = markup_api.format_record(record)
    assert "screenshot: FAILED (SecurityError: canvas tainted)" in text
    assert record["screenshot"]["status"] == "error"


def test_screenshot_summary_references_saved_path(notes, tmp_path):
    payload = _payload()
    jpeg = b"\xff\xd8\xff" + b"annotated"
    payload["screenshot"] = {
        "status": "captured", "method": "snapdom", "annotated": True,
        "mimeType": "image/jpeg", "width": 1512, "height": 982,
        "dataUrl": "data:image/jpeg;base64," + base64.b64encode(jpeg).decode(),
    }
    record = markup_api.build_record(payload, {})
    assert record["screenshot"]["annotated"] is True
    assert f"screenshot: {record['screenshot']['path']}" in markup_api.format_record(record)
    assert "Vault" not in record["screenshot"]["path"]
