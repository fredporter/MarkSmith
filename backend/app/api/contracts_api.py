"""Backend contract registry: lean ownership map, no behaviour change.
GET /api/contracts
"""
from aiohttp import web

CONTRACTS=[
 {"id":"dispatch","owner":"FeedMaster","consumer":"MarkSmith","status":"not hosted in MarkSmith after the 2027 strip","endpoints":[]},
 {"id":"interest","owner":"FeedMaster/Muse Interests","consumer":"MarkSmith","status":"not hosted in MarkSmith after the 2027 strip","endpoints":[]},
 {"id":"secret-store","owner":"SnackMachine","consumer":"MarkSmith","status":"snackbar-broker, legacy auto-migration, fail-closed writes","endpoints":["GET /api/secrets","GET /api/secrets/audit","GET /api/secrets/{name}","POST /api/secrets/{name}","DELETE /api/secrets/{name}"]},
]
async def handle_contracts(request):
    return web.json_response({"contracts":CONTRACTS})
def register_contract_routes(app):
    app.router.add_get("/api/contracts", handle_contracts)
