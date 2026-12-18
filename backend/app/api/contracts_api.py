"""Backend contract registry: lean ownership map, no behaviour change.
GET /api/contracts
"""
from aiohttp import web
CONTRACTS=[
 {"id":"dispatch","owner":"Feedmachine","consumer":"MarkSmith","status":"contract-defined, MarkSmith serves until Feedmachine equivalent","endpoints":["POST /api/dispatch/create","GET /api/dispatch/token/{token}","POST /api/dispatch/rsvp/{token}","GET /api/dispatch/feed.xml","GET /api/dispatch/feed.json","GET /api/dispatch/by-binder/{binder_id}"]},
 {"id":"interest","owner":"Feedmachine/Muse Interests","consumer":"MarkSmith","status":"contract-defined, MarkSmith serves until Feedmachine equivalent","endpoints":["GET /api/profile/interests","PUT /api/profile/interests","POST /api/profile/interests/pause","POST /api/profile/interests/run","GET /api/binder/{binder_id}/interests"]},
 {"id":"secret-store","owner":"Snackbar","consumer":"MarkSmith","status":"contract-defined, strip MarkSmith copy after Snackbar wiring verified","endpoints":["GET /api/secrets","GET /api/secrets/audit","GET /api/secrets/{name}","POST /api/secrets/{name}","DELETE /api/secrets/{name}"]},
]
async def handle_contracts(request):
    return web.json_response({"contracts":CONTRACTS})
def register_contract_routes(app):
    app.router.add_get("/api/contracts", handle_contracts)
