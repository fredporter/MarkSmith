"""One catalogue API: single registration covers every former module URL."""
from aiohttp import web

from app.api.catalogue import register_catalogue_routes

EXPECTED = {
    ("GET", "/api/catalogue"), ("GET", "/api/catalogue/{id}"),
    ("POST", "/api/catalogue/{id}/install"), ("POST", "/api/catalogue/{id}/verify"),
    ("POST", "/api/catalogue/{id}/rollback"), ("GET", "/api/catalogue/{id}/preview"),
    ("DELETE", "/api/catalogue/{id}"),
    ("POST", "/api/catalogue/{id}/runs"), ("GET", "/api/catalogue/{id}/runs"),
    ("GET", "/api/catalogue/{id}/runs/{run_id}"),
    ("GET", "/api/catalogue/{id}/runs/{run_id}/logs"),
    ("POST", "/api/catalogue/{id}/runs/{run_id}/cancel"),
    ("POST", "/api/catalogue/{id}/runs/{run_id}/retry"),
    ("POST", "/api/catalogue/{id}/runs/{run_id}/adopt"),
    ("GET", "/api/extensions/status"), ("GET", "/api/capabilities/readiness"),
    ("GET", "/api/capabilities/{capability}/preflight"),
    ("GET", "/api/catalog/entries"), ("GET", "/api/catalog/entries/{uid}"),
    ("GET", "/api/catalog/search"), ("GET", "/api/catalog/relationships/{uid}"),
    ("GET", "/api/catalog/graph/{uid}"), ("POST", "/api/catalog/sync"),
    ("GET", "/api/catalog/stats"), ("GET", "/api/apps"),
}


def test_one_registration_covers_all_catalogue_urls():
    app = web.Application()
    register_catalogue_routes(app)
    got = {(r.method, r.resource.canonical) for r in app.router.routes() if r.method != "HEAD"}
    assert EXPECTED <= got
    assert len(got) == len(EXPECTED)  # no duplicates, nothing extra
