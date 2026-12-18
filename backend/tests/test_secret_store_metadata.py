import json

from app.services.secret_store_metadata import metadata

SENTINEL = "sentinel-secret-value-never-exposed"


class FakeBroker:
    REGISTRY = [
        ("snackbar/marksmith/github/token", "marksmith"),
        ("snackbar/feedmachine/fredporter/api-token", "feedmachine"),
        ("snackbar/feedmachine/fredporter/auth-secret", "feedmachine"),
    ]

    def exists(self, namespace, client):
        return namespace != "snackbar/feedmachine/fredporter/auth-secret"

    def use(self, namespace, client):  # must never be called
        raise AssertionError("metadata must never read values")


class FakeStore:
    def names(self):
        return ["GITHUB_TOKEN", "OPENAI_API_KEY"]

    def status(self):
        return {"migration_pending": False, "legacy_present": False}

    def get(self, name):  # must never be called
        raise AssertionError("metadata must never read values")


def test_metadata_namespaces_counts_audit_no_values(tmp_path):
    audit = tmp_path / "secret-audit.log"
    audit.write_text("\n".join(json.dumps(e) for e in [
        {"ts": 1, "action": "store", "namespace": "snackbar/marksmith/github/token",
         "client": "marksmith", "value": SENTINEL},
        {"ts": 2, "action": "use", "namespace": "snackbar/feedmachine/fredporter/api-token",
         "client": "feedmachine"},
    ]) + "\nnot-json\n")
    payload = metadata(FakeBroker(), FakeStore(), audit_path=audit, limit=10)

    assert SENTINEL not in json.dumps(payload)
    assert payload["broker"]["status"] == "ok"
    assert payload["broker"]["values_exposed"] is False
    # Registry 3 + index-only env namespace 1 (github token deduped).
    assert payload["counts"] == {"total": 4, "present": 3, "missing": 1,
                                  "unknown": 0, "clients": 2, "products": 2}
    by_product = {p["product"]: p for p in payload["by_product"]}
    assert by_product["feedmachine"]["missing"] == 1
    assert by_product["marksmith"]["total"] == 2
    github = next(r for r in payload["namespaces"]
                  if r["namespace"] == "snackbar/marksmith/github/token")
    assert github["sources"] == ["registry", "marksmith-index"]
    assert github["present"] is True
    # Audit tail newest first, sanitised to metadata fields only.
    assert [e["ts"] for e in payload["audit"]] == [2, 1]
    assert all(set(e) == {"ts", "action", "namespace", "client"}
               for e in payload["audit"])
    assert payload["audit_total"] == 3
    assert payload["audit_last_ts"] == 2


def test_metadata_probe_failure_fails_closed_unknown():
    class BrokenBroker(FakeBroker):
        def exists(self, namespace, client):
            raise RuntimeError(SENTINEL)

    payload = metadata(BrokenBroker(), FakeStore(),
                       audit_path=__import__("pathlib").Path("/nonexistent/audit.log"))
    assert payload["broker"]["status"] == "degraded"
    assert payload["counts"]["unknown"] == payload["counts"]["total"]
    assert SENTINEL not in json.dumps(payload)
    assert payload["audit"] == []
