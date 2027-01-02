"""Backend contract registry: lean ownership map, no behaviour change.
GET /api/contracts
"""
from aiohttp import web

CONTRACTS=[
 {"id":"dispatch","owner":"FeedMaster","consumer":"MarkSmith","status":"feedmachine-http, frontend canonical /api/feedmachine/dispatch, legacy aliases for stored links","endpoints":["POST /api/feedmachine/dispatch/create","GET /api/feedmachine/dispatch/token/{token}","POST /api/feedmachine/dispatch/rsvp/{token}","GET /api/feedmachine/dispatch/feed.xml","GET /api/feedmachine/dispatch/feed.json","GET /api/feedmachine/dispatch/by-binder/{binder_id}"]},
 {"id":"interest","owner":"FeedMaster/Muse Interests","consumer":"MarkSmith","status":"feedmachine-http, frontend canonical /api/feedmachine/interests, legacy aliases retained","endpoints":["GET /api/feedmachine/interests","PUT /api/feedmachine/interests","POST /api/feedmachine/interests/pause","POST /api/feedmachine/interests/run","GET /api/feedmachine/binder/{binder_id}/interests"]},
 {"id":"secret-store","owner":"SnackMachine","consumer":"MarkSmith","status":"snackbar-broker, legacy auto-migration, fail-closed writes","endpoints":["GET /api/secrets","GET /api/secrets/audit","GET /api/secrets/{name}","POST /api/secrets/{name}","DELETE /api/secrets/{name}"]},
]
async def handle_contracts(request):
    return web.json_response({"contracts":CONTRACTS})
def register_contract_routes(app):
    app.router.add_get("/api/contracts", handle_contracts)
